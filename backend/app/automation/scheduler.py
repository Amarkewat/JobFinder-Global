"""Persistent scheduler with bounded HTTP/browser workers, retries, crash recovery and emergency stop."""
from __future__ import annotations

import asyncio
import fcntl
import logging
import time

from . import local
from ..government import inbox, intake
from datetime import timedelta
import json
import os
from pathlib import Path
import resource
import sys

from sqlalchemy import select

from ..data.candidate_sources import validate_candidate_source
from ..database import now, open_session, ROOT
from ..discovery.career_finder import discover_career_pages
from ..review import review, auto_publish, log
from ...backup import create_backup
from ..discovery.engine import run_authorized_dataset_discovery, run_job_employer_discovery
from ..discovery.website_finder import verify_company_website
from ..models import AppSettings, Company, Job, ScanJob, ScheduledTask, Source, TaskExecution
from ..net import HTTP_CAPACITY, SafeHttpClient
from ..safety import can_automate_source
from ..scanner.service import BROWSER_SEMAPHORE, collection_target, run_scan_job

MAX_HTTP_WORKERS = 4
MAX_BROWSER_WORKERS = 1
MEMORY_SOFT_LIMIT_MB = 1500.0  # Guard on 8GB MacBook Air M2


def current_process_memory_mb() -> float:
    """Return current process RSS memory in MB (macOS ru_maxrss is bytes; Linux is KB)."""
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        return round(rss / (1024 * 1024), 2)
    return round(rss / 1024, 2)


class AutomationManager:
    """Coordinates persistent scheduled tasks, bounded worker execution and crash recovery."""

    def __init__(self) -> None:
        self._owner = None
        self._feed_task = None
        self._expire_after = 0
        self._feed_robots = {}
        self._loop_task: asyncio.Task | None = None
        self._active_tasks: dict[int, asyncio.Task] = {}
        self._stop_event = asyncio.Event()
        self._active_http = 0
        self._active_browser = 0

    def status_snapshot(self, db) -> dict:
        settings = db.get(AppSettings, 1)
        return {
            "automation_enabled": bool(settings.automation_enabled) if settings else False,
            "emergency_stop": bool(settings.emergency_stop) if settings else False,
            "http_worker_limit": settings.http_worker_limit if settings else MAX_HTTP_WORKERS,
            "browser_worker_limit": settings.browser_worker_limit if settings else MAX_BROWSER_WORKERS,
            "active_http_workers": MAX_HTTP_WORKERS - HTTP_CAPACITY._value,
            "active_browser_workers": int(BROWSER_SEMAPHORE.locked()),
            "active_task_ids": sorted(self._active_tasks.keys()),
            "scheduler_running": self._loop_task is not None and not self._loop_task.done(),
            "memory_mb": current_process_memory_mb(),
            "memory_soft_limit_mb": MEMORY_SOFT_LIMIT_MB,
            "pid": os.getpid(),
            "local": local.status(db),
            "feed_worker_busy": bool(self._feed_task and not self._feed_task.done()),
        }

    def recover_crashed_tasks(self) -> dict[str, int]:
        """Recover any tasks/scans/executions left in running state after an unclean exit."""
        recovered_tasks = 0
        recovered_execs = 0
        recovered_scans = 0
        with open_session() as db:
            local.recover(db)
            for exec_row in db.scalars(select(TaskExecution).where(TaskExecution.status == "running")):
                exec_row.status = "interrupted"
                exec_row.finished_at = now()
                exec_row.error_message = "Recovered from unclean shutdown"
                recovered_execs += 1

            for task in db.scalars(select(ScheduledTask).where(ScheduledTask.status == "running")):
                task.status = "idle" if task.enabled else "paused"
                task.last_error = "Recovered from unclean shutdown"
                task.updated_at = now()
                recovered_tasks += 1

            for sj in db.scalars(select(ScanJob).where(ScanJob.status == "running")):
                sj.status = "paused"
                sj.notes = (sj.notes or "") + "\nPaused after unclean shutdown; ready to resume."
                sj.updated_at = now()
                recovered_scans += 1

            db.commit()
        return {
            "recovered_tasks": recovered_tasks,
            "recovered_executions": recovered_execs,
            "recovered_scans": recovered_scans,
        }

    async def start_background_loop(self) -> None:
        if self._loop_task and not self._loop_task.done():
            return
        from ..database import engine
        # One owner per SQLite file, including launches outside the service scripts.
        lock = Path(str(engine.url.database) + ".scheduler.lock").open("a")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.recover_crashed_tasks()
        except BaseException:
            lock.close()
            raise
        self._owner = lock
        self._stop_event = asyncio.Event()
        self._loop_task = asyncio.create_task(self._scheduler_loop(), name="jobfinder-scheduler")

    async def cancel_feed(self):
        if self._feed_task:
            task = self._feed_task
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            if self._feed_task is task:
                self._feed_task = None
            # A task cancelled before its first await may never enter its handler.
            with open_session() as db:
                local.recover(db)
                db.commit()

    def dispatch_feed(self):
        if self._feed_task:
            if not self._feed_task.done():
                return
            task, self._feed_task = self._feed_task, None
            if not task.cancelled():
                task.result()
        with open_session() as db:
            cfg = db.get(AppSettings, 1)
            if cfg.local_automation != "running" or cfg.emergency_stop:
                return
            if time.monotonic() >= self._expire_after:
                local.expire(db)
                db.commit()
                self._expire_after = time.monotonic() + 60
            if len(self._active_tasks) >= cfg.http_worker_limit or current_process_memory_mb() > MEMORY_SOFT_LIMIT_MB:
                return
            from ..government.engine import drain
            drain(db)
            db.commit()
            if intake.ready():
                self._feed_task = asyncio.create_task(intake.scan(), name="government-intake")
                return
            if inbox.ready():
                self._feed_task = asyncio.create_task(inbox.scan(), name="government-pdf-inbox")
                return
            claim = local.claim(db)
            if claim:
                self._feed_task = asyncio.create_task(local.run(*claim, robots_cache=self._feed_robots), name="private-feed")

    async def stop_background_loop(self) -> None:
        self._stop_event.set()
        await self.cancel_feed()
        for t in list(self._active_tasks.values()):
            t.cancel()
        if self._active_tasks:
            await asyncio.gather(*self._active_tasks.values(), return_exceptions=True)
        self._active_tasks.clear()
        if self._loop_task is not None:
            self._loop_task.cancel()
            try:
                await self._loop_task
            except asyncio.CancelledError:
                pass
            self._loop_task = None
        if self._owner:
            self._owner.close()
            self._owner = None

    async def run_now(self, task_id):
        if task_id in self._active_tasks:
            raise ValueError("Task already running")
        with open_session() as db:
            if len(self._active_tasks) + int(bool(self._feed_task)) >= db.get(AppSettings, 1).http_worker_limit:
                raise ValueError("All worker slots are busy")
        handle = asyncio.create_task(self.execute_task(task_id))
        self._active_tasks[task_id] = handle
        try:
            return await handle
        finally:
            self._active_tasks.pop(task_id, None)

    async def _scheduler_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.dispatch_feed()
                await self.dispatch_due_tasks()
            except asyncio.CancelledError:
                break
            except Exception:
                logging.exception("Scheduler dispatch failed")
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=5.0)
            except asyncio.TimeoutError:
                continue

    async def dispatch_due_tasks(self) -> list[int]:
        """Find due, enabled scheduled tasks when automation is enabled and dispatch bounded workers."""
        if current_process_memory_mb() > MEMORY_SOFT_LIMIT_MB:
            return []
        dispatched: list[int] = []
        with open_session() as db:
            settings = db.get(AppSettings, 1)
            if settings is None or not settings.automation_enabled or settings.emergency_stop:
                return []
            capacity = settings.http_worker_limit - int(bool(self._feed_task))
            if len(self._active_tasks) >= capacity:
                return []
            due = db.scalars(
                select(ScheduledTask)
                .where(
                    ScheduledTask.enabled,
                    ScheduledTask.status.in_(("idle", "queued")),
                    ScheduledTask.next_run_at <= now(),
                )
                .order_by(ScheduledTask.next_run_at)
                .limit(capacity - len(self._active_tasks))
            ).all()
            for task in due:
                if task.id in self._active_tasks:
                    continue
                task.status = "queued"
                task.updated_at = now()
                db.commit()
                bg = asyncio.create_task(self.execute_task(task.id), name=f"scheduled-task-{task.id}")
                self._active_tasks[task.id] = bg
                bg.add_done_callback(lambda _fut, tid=task.id: self._active_tasks.pop(tid, None))
                dispatched.append(task.id)
        return dispatched

    async def execute_task(self, task_id: int, *, client_factory=None) -> TaskExecution:
        """Execute one scheduled task with retry backoff, execution logging and cursor persistence."""
        with open_session() as db:
            task = db.get(ScheduledTask, task_id)
            if task is None:
                raise ValueError(f"Scheduled task {task_id} not found")
            settings = db.get(AppSettings, 1)
            if settings.emergency_stop or task.status in ("paused", "cancelled", "running"):
                raise PermissionError(f"Task {task.name} is {task.status}")

            task.status = "running"
            task.last_run_at = now()
            task.updated_at = now()
            exec_row = TaskExecution(
                task_id=task.id,
                task_type=task.task_type,
                status="running",
                worker_kind="http" if task.task_type != "company_discovery" else "local",
                started_at=now(),
                attempt=task.retry_count + 1,
                cursor_before=task.cursor,
                memory_mb=current_process_memory_mb(),
            )
            db.add(exec_row)
            db.commit()
            exec_id = exec_row.id
            task_type = task.task_type
            source_id = task.source_id
            payload = json.loads(task.payload_json) if task.payload_json else {}
            cursor_before = task.cursor

        processed = 0
        succeeded = 0
        failed = 0
        cursor_after = cursor_before
        logs: list[str] = []
        scan_job_id: int | None = None

        try:
            if not settings.automation_enabled or not task.enabled:
                raise PermissionError("Task or scheduler is disabled")
            limit = max(1, min(int(payload.get("limit", 10)), 100))
            if task_type == "backup":
                from ..database import db_path
                path = await asyncio.to_thread(create_backup, db_path)
                with open_session() as db:
                    log(db, "backup", 1, "backup", None, "verified", file=path.name)
                    db.commit()
                processed = succeeded = 1
                logs.append("Online backup passed SQLite integrity check")
            elif task_type in ("career_discovery", "job_verify", "expiry_check", "publish"):
                with open_session() as db:
                    if task_type == "career_discovery":
                        query = select(Company.id).where(Company.website_status == "verified", Company.website.is_not(None))
                        model = Company
                    else:
                        model = Job
                        states = {"job_verify": ["pending"], "publish": ["verified","queued"],
                                  "expiry_check": ["verified","queued","published"]}[task_type]
                        query = select(Job.id).where(Job.state.in_(states),
                            ~Job.ingestion_method.in_(("government_manual", "government_rss")))
                        if source_id:
                            query = query.where(Job.source_id == source_id)
                    ids = db.scalars(query.where(model.id > int(cursor_before or 0)).order_by(model.id).limit(limit)).all()
                    if not ids and cursor_before:
                        ids = db.scalars(query.order_by(model.id).limit(limit)).all()
                for key in ids:
                    with open_session() as db:
                        flags = db.get(AppSettings, 1)
                        if not flags.automation_enabled or flags.emergency_stop or not db.get(ScheduledTask, task_id).enabled:
                            raise PermissionError("Automation is paused")
                        record = db.get(model, key)
                        if record is None:
                            continue
                        client = client_factory() if client_factory else SafeHttpClient(db=db)
                        if task_type == "publish":
                            succeeded += int(auto_publish(db, record))
                        elif task_type == "career_discovery":
                            pages = await discover_career_pages(db, record.website, client, company=record,
                                                                save=True, max_candidates=5)
                            succeeded += int(bool(pages))
                        else:
                            result = await review(db, record, client, monitor=task_type == "expiry_check")
                            if result["probe"] in ("temporary_or_restricted", "temporary_error"):
                                raise RuntimeError("Inconclusive link check, retry later")
                            succeeded += int(result["state"] in ("expired", "verified", "published", "queued"))
                        processed += 1
                        cursor_after = str(key)
                logs.append(f"{task_type} processed {processed} records")
            elif task_type == "company_discovery":
                dataset = payload.get("dataset_path")
                with open_session() as db:
                    if dataset:
                        dataset = (ROOT / dataset).resolve()
                        if not dataset.is_relative_to((ROOT / "data").resolve()):
                            raise PermissionError("Choose an authorized dataset under data/")
                        run = run_authorized_dataset_discovery(
                            db,
                            dataset_path=Path(dataset),
                            adapter_name=payload.get("adapter_name", "scheduled_dataset"),
                            country=payload.get("country", "IN"),
                            state_filter=payload.get("state_filter"),
                            industry_filter=payload.get("industry_filter"),
                            cursor=cursor_before,
                            limit=int(payload.get("limit", 500)),
                        )
                    else:
                        run = run_job_employer_discovery(db, country=payload.get("country", "IN"))
                    processed = run.discovered_count
                    succeeded = run.inserted_count + run.updated_count
                    cursor_after = run.cursor
                    logs.append(run.notes or "Company discovery completed")

            elif task_type in ("source_scan", "incremental_refresh"):
                with open_session() as db:
                    if source_id is None:
                        raise ValueError("source_id is required for source_scan/incremental_refresh")
                    source = can_automate_source(db, source_id)
                    if source.status != "approved" or source.permitted_method in ("manual_only", "external_search_link"):
                        raise PermissionError("An approved collection method is required")
                    sj = ScanJob(
                        source_id=source.id,
                        mode="source",
                        target_urls_json=json.dumps([collection_target(source)]),
                        status="queued",
                        total_urls=1,
                        operator_confirmed_permission=True,
                        notes=f"Scheduled {task_type} (cursor={cursor_before})",
                    )
                    db.add(sj)
                    db.commit()
                    scan_job_id = sj.id

                self._active_http += 1
                try:
                    done_sj = await run_scan_job(
                        scan_job_id,
                        client_factory=client_factory,
                        auto_stage_drafts=True,
                    )
                finally:
                    self._active_http = max(0, self._active_http - 1)

                processed = done_sj.jobs_extracted
                succeeded = done_sj.jobs_saved
                failed = done_sj.error_count
                cursor_after = now().isoformat()
                logs.append(done_sj.notes or f"ScanJob #{done_sj.id} status={done_sj.status}")
                if done_sj.status == "failed" and done_sj.jobs_extracted == 0:
                    raise RuntimeError(done_sj.notes or "Source scan failed")

            elif task_type == "source_validate":
                self._active_http += 1
                try:
                    with open_session() as db:
                        targets = (
                            [db.get(Source, source_id)]
                            if source_id
                            else db.scalars(select(Source).order_by(Source.last_validated_at.asc()).limit(10)).all()
                        )
                        client = client_factory() if client_factory else SafeHttpClient(db=db)
                        for src in targets:
                            if src is None:
                                continue
                            processed += 1
                            result = await validate_candidate_source(db, src, client)
                            if result["availability_status"] in ("error","unreachable"):
                                failed += 1
                            else:
                                succeeded += 1
                finally:
                    self._active_http = max(0, self._active_http - 1)
                logs.append(f"Validated {succeeded} source(s)")

            elif task_type == "website_verify":
                self._active_http += 1
                try:
                    with open_session() as db:
                        comps = db.scalars(
                            select(Company)
                            .where(Company.website.is_not(None), Company.website_status.in_(("candidate", "unreachable")))
                            .order_by(Company.last_verified_at, Company.id)
                            .limit(limit)
                        ).all()
                        client = client_factory() if client_factory else SafeHttpClient(db=db)
                        for comp in comps:
                            processed += 1
                            res = await verify_company_website(db, comp, client)
                            if res["website_status"] == "unreachable":
                                failed += 1
                            if res["website_status"] == "verified":
                                succeeded += 1
                finally:
                    self._active_http = max(0, self._active_http - 1)
                logs.append(f"Checked {processed} websites, verified {succeeded}")

            if failed and task_type in ("source_validate", "website_verify"):
                raise RuntimeError(f"{failed} validation attempts unsuccessful")
            with open_session() as db:
                t = db.get(ScheduledTask, task_id)
                ex = db.get(TaskExecution, exec_id)
                if t is not None:
                    t.retry_count = 0
                    t.last_error = None
                    t.last_success_at = now()
                    t.cursor = cursor_after
                    t.next_run_at = now() + timedelta(minutes=t.interval_minutes)
                    if t.status not in ("paused", "cancelled"):
                        t.status = "idle"
                    t.updated_at = now()
                if ex is not None:
                    ex.scan_job_id = scan_job_id
                    ex.status = "completed"
                    ex.finished_at = now()
                    ex.items_processed = processed
                    ex.items_succeeded = succeeded
                    ex.items_failed = failed
                    ex.cursor_after = cursor_after
                    ex.log_text = "\n".join(logs)[:4000]
                    ex.memory_mb = current_process_memory_mb()
                db.commit()
                return ex

        except asyncio.CancelledError:
            with open_session() as db:
                t = db.get(ScheduledTask, task_id)
                ex = db.get(TaskExecution, exec_id)
                if t and t.status not in ("paused", "cancelled"):
                    t.status = "cancelled"
                    t.updated_at = now()
                if ex:
                    ex.status = "cancelled"
                    ex.finished_at = now()
                    ex.error_message = "Task cancelled"
                db.commit()
            raise

        except Exception as exc:
            with open_session() as db:
                t = db.get(ScheduledTask, task_id)
                ex = db.get(TaskExecution, exec_id)
                if t is not None and t.status not in ("paused", "cancelled"):
                    t.retry_count += 1
                    t.last_error = str(exc)[:2000]
                    t.updated_at = now()
                    if t.retry_count <= t.max_retries:
                        delay = min(3600, t.backoff_seconds * (2 ** (t.retry_count - 1)))
                        t.next_run_at = now() + timedelta(seconds=delay)
                        t.status = "idle"
                        exec_status = "retrying"
                    else:
                        t.status = "failed"
                        exec_status = "failed"
                else:
                    exec_status = "failed"

                if ex is not None:
                    ex.scan_job_id = scan_job_id
                    ex.status = exec_status
                    ex.finished_at = now()
                    ex.items_processed = processed
                    ex.items_succeeded = succeeded
                    ex.items_failed = max(1, failed)
                    ex.error_message = str(exc)[:2000]
                    ex.log_text = "\n".join(logs)[:4000]
                    ex.memory_mb = current_process_memory_mb()
                db.commit()
                return ex

    async def emergency_stop(self, db) -> dict:
        """Immediately halt automation, cancel active tasks/scans, and disable scheduler dispatch."""
        settings = db.get(AppSettings, 1)
        if settings is not None:
            settings.automation_enabled = False
            settings.auto_publish = False
            settings.emergency_stop = True
            settings.local_automation = "stopped"

        cancelled_tasks = 0
        for tid, task_handle in list(self._active_tasks.items()):
            task_handle.cancel()
            cancelled_tasks += 1

        for sj in db.scalars(select(ScanJob).where(ScanJob.status.in_(("queued", "running")))):
            sj.status = "cancelled"
            sj.notes = (sj.notes or "") + "\nCancelled by Emergency Stop."
            sj.updated_at = now()

        for st in db.scalars(select(ScheduledTask).where(ScheduledTask.status.in_(("queued", "running")))):
            st.status = "paused"
            st.enabled = False
            st.updated_at = now()

        for ex in db.scalars(select(TaskExecution).where(TaskExecution.status.in_(("queued", "running")))):
            ex.status = "cancelled"
            ex.finished_at = now()
            ex.error_message = "Stopped by Emergency Stop"

        db.commit()
        await self.cancel_feed()
        return {
            "emergency_stop": True,
            "automation_enabled": False,
            "cancelled_background_tasks": cancelled_tasks,
        }


automation_manager = AutomationManager()
