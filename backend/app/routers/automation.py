"""Local automation scheduler, task control, retry queue, execution logs and emergency stop APIs."""
from __future__ import annotations

import json
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import select

from ..automation.feeds import FLOORS, earliest, require_feed
from ..automation.scheduler import automation_manager
from ..common import DB, Pages, paginate, require
from ..database import now
from ..models import AppSettings, LocalSchedule, ScheduledTask, Source, TaskExecution
from ..schemas import AutomationToggleIn, Input, RecordId, ScheduledTaskIn

router = APIRouter(prefix="/api/v1/admin/automation", tags=["Local automation"])


@router.get("/status")
def automation_status(db: DB):
    return automation_manager.status_snapshot(db)


@router.post("/toggle")
def toggle_automation(data: AutomationToggleIn, db: DB):
    settings = require(db, AppSettings, 1)
    settings.automation_enabled = data.automation_enabled
    if data.automation_enabled:
        settings.emergency_stop = False
    settings.http_worker_limit = data.http_worker_limit
    settings.browser_worker_limit = data.browser_worker_limit
    db.commit()
    return automation_manager.status_snapshot(db)


@router.post("/emergency-stop")
async def trigger_emergency_stop(db: DB, _: Input | None = None):
    return await automation_manager.emergency_stop(db)


@router.post("/recover")
def run_crash_recovery(_: Input | None = None):
    if automation_manager._active_tasks or (automation_manager._feed_task and not automation_manager._feed_task.done()):
        raise HTTPException(409, "Wait for active workers to finish")
    return automation_manager.recover_crashed_tasks()


@router.get("/tasks")
def list_tasks(db: DB, pages: Pages):
    query = select(ScheduledTask).order_by(ScheduledTask.id.desc())
    return paginate(db, query, pages)


@router.post("/tasks", status_code=201)
def create_task(data: ScheduledTaskIn, db: DB):
    if data.source_id is not None:
        require(db, Source, data.source_id)
    task = ScheduledTask(
        name=data.name,
        task_type=data.task_type,
        source_id=data.source_id,
        payload_json=json.dumps(data.payload) if data.payload else None,
        interval_minutes=data.interval_minutes,
        enabled=data.enabled,
        status="idle" if data.enabled else "paused",
        max_retries=data.max_retries,
        backoff_seconds=data.backoff_seconds,
    )
    db.add(task)
    db.commit()
    return task


@router.put("/tasks/{key}")
def update_task(key: RecordId, data: ScheduledTaskIn, db: DB):
    task = require(db, ScheduledTask, key)
    if data.source_id is not None:
        require(db, Source, data.source_id)
    task.name = data.name
    task.task_type = data.task_type
    task.source_id = data.source_id
    task.payload_json = json.dumps(data.payload) if data.payload else None
    task.interval_minutes = data.interval_minutes
    task.enabled = data.enabled
    task.max_retries = data.max_retries
    task.backoff_seconds = data.backoff_seconds
    task.status = "idle" if data.enabled else "paused"
    task.updated_at = now()
    db.commit()
    return task


@router.delete("/tasks/{key}", status_code=204)
def delete_task(key: RecordId, db: DB):
    task = require(db, ScheduledTask, key)
    db.delete(task)
    db.commit()


@router.post("/tasks/{key}/pause")
def pause_task(key: RecordId, db: DB, _: Input | None = None):
    task = require(db, ScheduledTask, key)
    task.enabled = False
    task.status = "paused"
    task.updated_at = now()
    db.commit()
    return task


@router.post("/tasks/{key}/resume")
def resume_task(key: RecordId, db: DB, _: Input | None = None):
    task = require(db, ScheduledTask, key)
    if task.status in ("cancelled", "failed"):
        task.retry_count = 0
    task.enabled = True
    task.status = "idle"
    task.next_run_at = now()
    task.updated_at = now()
    db.commit()
    return task


@router.post("/tasks/{key}/cancel")
def cancel_task(key: RecordId, db: DB, _: Input | None = None):
    task = require(db, ScheduledTask, key)
    task.enabled = False
    task.status = "cancelled"
    task.updated_at = now()
    db.commit()
    return task


@router.post("/tasks/{key}/run-now")
async def run_task_now(key: RecordId, db: DB, _: Input | None = None):
    task = require(db, ScheduledTask, key)
    settings = require(db, AppSettings, 1)
    if not settings.automation_enabled or settings.emergency_stop or task.status in ("queued", "running"):
        raise HTTPException(409, "Enable automation and wait for active work to finish")
    if task.status == "cancelled":
        raise HTTPException(409, "Resume cancelled task before running")
    if not task.enabled or task.status == "paused":
        raise HTTPException(409, "Resume this task before running it")
    db.commit()
    try:
        return await automation_manager.run_now(key)
    except (PermissionError, ValueError) as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/executions")
def list_executions(db: DB, pages: Pages, status: str | None = None):
    query = select(TaskExecution).order_by(TaskExecution.id.desc())
    if status:
        query = query.where(TaskExecution.status == status)
    return paginate(db, query, pages)


class FeedInterval(Input):
    minutes: int = Field(ge=5, le=43200)


@router.put("/local/interval/{key}")
def set_interval(key: RecordId, data: FeedInterval, db: DB):
    item = require(db, LocalSchedule, key)
    if item.endpoint not in FLOORS or data.minutes < FLOORS[item.endpoint]:
        raise HTTPException(422, "Interval below the private feed minimum")
    src = require(db, Source, key)
    item.interval_minutes = data.minutes
    base = src.last_scanned_at or item.last_attempt_at
    if base:
        item.next_run_at = max(earliest(item, src), base + timedelta(minutes=data.minutes))
    db.commit()
    return automation_manager.status_snapshot(db)


@router.post("/local/{action}")
async def control_feeds(action: Literal["start", "stop", "pause", "resume", "scan", "reset"], db: DB,
                        _: Input | None = None):
    cfg = require(db, AppSettings, 1)
    if action == "reset":
        cfg.emergency_stop = False
    elif action in ("pause", "stop"):
        if action == "pause" and cfg.local_automation != "running":
            raise HTTPException(409, "Start private automation first")
        cfg.local_automation = "paused" if action == "pause" else "stopped"
    else:
        if cfg.emergency_stop:
            raise HTTPException(409, "Clear the emergency stop first")
        if action == "resume" and cfg.local_automation != "paused":
            raise HTTPException(409, "Private scans are not paused")
        if action == "scan" and cfg.local_automation != "running":
            raise HTTPException(409, "Start private scanning first")
        eligible = 0
        for item in db.scalars(select(LocalSchedule)):
            try:
                src = require_feed(db, item)
            except PermissionError:
                continue
            eligible += 1
            if action == "scan":
                item.next_run_at = max(now(), earliest(item, src))
        if not eligible:
            raise HTTPException(409, "No reviewed private schedules available")
        cfg.local_automation = "running"
    db.commit()
    if action in ("pause", "stop"):
        await automation_manager.cancel_feed()
    return automation_manager.status_snapshot(db)
