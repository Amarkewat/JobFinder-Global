"use client";
import { useEffect, useState } from "react";
import { AlertOctagon, Pause, Play, Plus, RefreshCw, RotateCcw, Trash2, XCircle } from "lucide-react";
import { request, type Page } from "@/lib/data";
import { PrivateScans, type PrivateStatus } from "./local-scans";
import { api } from "./catalog";

type AutomationStatus = {
  local: PrivateStatus;
  feed_worker_busy: boolean;
  automation_enabled: boolean;
  emergency_stop: boolean;
  http_worker_limit: number;
  browser_worker_limit: number;
  active_http_workers: number;
  active_browser_workers: number;
  active_task_ids: number[];
  scheduler_running: boolean;
  memory_mb: number;
  memory_soft_limit_mb: number;
  pid: number;
};

type ScheduledTask = {
  id: number;
  name: string;
  task_type: string;
  source_id: number | null;
  interval_minutes: number;
  enabled: boolean;
  status: string;
  cursor: string | null;
  next_run_at: string;
  last_run_at: string | null;
  retry_count: number;
  max_retries: number;
  last_error: string | null;
};

type ExecutionLog = {
  id: number;
  task_id: number | null;
  task_type: string;
  status: string;
  worker_kind: string;
  attempt: number;
  items_processed: number;
  items_succeeded: number;
  items_failed: number;
  memory_mb: number | null;
  error_message: string | null;
  log_text: string | null;
  created_at: string;
};

export function AutomationPanel() {
  const [status, setStatus] = useState<AutomationStatus | null>(null);
  const [tasks, setTasks] = useState<ScheduledTask[]>([]);
  const [logs, setLogs] = useState<ExecutionLog[]>([]);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const [name, setName] = useState("");
  const [taskType, setTaskType] = useState("company_discovery");
  const [sourceId, setSourceId] = useState("");
  const [intervalMinutes, setIntervalMinutes] = useState("1440");

  const [version, setVersion] = useState(0);

  function refresh() {
    setVersion((v) => v + 1);
  }

  useEffect(() => {
    let active = true;
    Promise.all([
      request<AutomationStatus>(api + "automation/status"),
      request<Page<ScheduledTask>>(api + "automation/tasks?size=25"),
      request<Page<ExecutionLog>>(api + "automation/executions?size=20"),
    ])
      .then(([s, t, l]) => {
        if (active) {
          setStatus(s);
          setTasks(t.items);
          setLogs(l.items);
        }
      })
      .catch((err) => {
        if (active) setNotice(err instanceof Error ? err.message : "Could not load automation status.");
      });
    return () => {
      active = false;
    };
  }, [version]);

  useEffect(() => {
    const timer = window.setInterval(() => {
      if (!document.hidden) setVersion((v) => v + 1);
    }, 5000);
    return () => window.clearInterval(timer);
  }, []);

  async function toggleGlobal(enable: boolean) {
    setBusy(true);
    try {
      const s = await request<AutomationStatus>(api + "automation/toggle", {
        method: "POST",
        body: JSON.stringify({
          automation_enabled: enable,
          http_worker_limit: status?.http_worker_limit || 4,
          browser_worker_limit: status?.browser_worker_limit ?? 1,
        }),
      });
      setStatus(s);
      setNotice(enable ? "General tasks enabled." : "General tasks disabled.");
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Toggle failed.");
    } finally {
      setBusy(false);
    }
  }

  async function emergencyStop() {
    if (!confirm("Activate Emergency Stop and cancel all running automation tasks?")) return;
    setBusy(true);
    try {
      await request(api + "automation/emergency-stop", { method: "POST", body: "{}" });
      setNotice("Emergency Stop activated. Automation disabled.");
      void refresh();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Emergency Stop failed.");
    } finally {
      setBusy(false);
    }
  }

  async function recoverCrashed() {
    setBusy(true);
    try {
      const res = await request<{ recovered_tasks: number; recovered_executions: number; recovered_scans: number }>(
        api + "automation/recover",
        { method: "POST", body: "{}" },
      );
      setNotice(
        `Recovery complete: ${res.recovered_tasks} tasks, ${res.recovered_executions} executions, ${res.recovered_scans} scans.`,
      );
      void refresh();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Recovery failed.");
    } finally {
      setBusy(false);
    }
  }

  async function createTask(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      await request(api + "automation/tasks", {
        method: "POST",
        body: JSON.stringify({
          name: name.trim(),
          task_type: taskType,
          source_id: sourceId.trim() ? Number(sourceId) : null,
          interval_minutes: Number(intervalMinutes) || 1440,
          enabled: false,
        }),
      });
      setName("");
      setSourceId("");
      setNotice("Scheduled task created (paused until enabled).");
      void refresh();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Could not create task.");
    } finally {
      setBusy(false);
    }
  }

  async function taskAction(id: number, action: "pause" | "resume" | "cancel" | "run-now" | "delete") {
    if (action === "delete" && !confirm("Delete this scheduled task?")) return;
    setBusy(true);
    try {
      if (action === "delete") {
        await request(api + `automation/tasks/${id}`, { method: "DELETE" });
      } else {
        await request(api + `automation/tasks/${id}/${action}`, { method: "POST", body: "{}" });
      }
      setNotice(`Task #${id}: ${action} completed.`);
      void refresh();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : `Task ${action} failed.`);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fields mt-4">
      {notice && <p className="notice">{notice}</p>}

      {status && <PrivateScans data={status.local} running={status.scheduler_running}
        busy={status.feed_worker_busy} emergency={status.emergency_stop} refresh={refresh} />}
      {status && (
        <div className="panel record">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3>
                General tasks · Scheduler: {status.automation_enabled ? "Enabled" : "Disabled (Default)"}
                {status.emergency_stop ? " · EMERGENCY STOP ACTIVE" : ""}
              </h3>
              <p className="mt-1">
                Workers: {status.active_http_workers}/{status.http_worker_limit} HTTP · {status.active_browser_workers}/
                {status.browser_worker_limit} Browser · Process RAM: {status.memory_mb} MB /{" "}
                {status.memory_soft_limit_mb} MB (PID {status.pid})
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                className={"btn " + (status.automation_enabled ? "" : "primary")}
                disabled={busy}
                onClick={() => toggleGlobal(!status.automation_enabled)}
              >
                {status.automation_enabled ? "Disable general tasks" : "Enable general tasks"}
              </button>
              <button type="button" className="btn" disabled={busy} onClick={recoverCrashed}>
                <RotateCcw size={15} /> Crash recovery
              </button>
              <button type="button" className="btn" disabled={busy} onClick={emergencyStop}>
                <AlertOctagon size={15} /> Emergency Stop
              </button>
              <button type="button" className="btn" onClick={() => void refresh()}>
                <RefreshCw size={15} /> Refresh
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="panel record">
        <h3>Create Scheduled Task</h3>
        <form className="control-bar" onSubmit={createTask}>
          <input
            className="field"
            placeholder="Task name (e.g. Daily India Company Discovery)"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
          <select className="field" value={taskType} onChange={(e) => setTaskType(e.target.value)}>
            <option value="company_discovery">Company discovery</option>
            <option value="source_scan">Source scan</option>
            <option value="incremental_refresh">Incremental refresh</option>
            <option value="website_verify">Website verification</option>
            <option value="source_validate">Source health</option>
            <option value="career_discovery">Career discovery</option>
            <option value="job_verify">Job verification</option>
            <option value="publish">Publish approved jobs</option>
            <option value="expiry_check">Monitor expired jobs</option>
            <option value="backup">Database backup</option>
          </select>
          <input
            className="field"
            type="number"
            min={1}
            placeholder="Source ID (optional)"
            value={sourceId}
            onChange={(e) => setSourceId(e.target.value)}
          />
          <input
            className="field"
            type="number"
            min={5}
            placeholder="Interval (min)"
            value={intervalMinutes}
            onChange={(e) => setIntervalMinutes(e.target.value)}
            required
          />
          <button className="btn primary" disabled={busy}>
            <Plus size={15} /> Create task
          </button>
        </form>
      </div>

      <div className="panel record">
        <h3>Scheduled Tasks ({tasks.length})</h3>
        <div className="table-wrap">
          <table className="mini-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Type</th>
                <th>Status</th>
                <th>Interval</th>
                <th>Retries</th>
                <th>Last error</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {tasks.map((t) => (
                <tr key={t.id}>
                  <td>#{t.id}</td>
                  <td>{t.name}</td>
                  <td>{t.task_type}</td>
                  <td>{t.status}</td>
                  <td>{t.interval_minutes}m</td>
                  <td>
                    {t.retry_count}/{t.max_retries}
                  </td>
                  <td>{t.last_error || "—"}</td>
                  <td className="flex flex-wrap gap-1">
                    <button type="button" className="btn" disabled={busy} onClick={() => taskAction(t.id, "run-now")}>
                      <Play size={14} /> Run now
                    </button>
                    {t.enabled ? (
                      <button type="button" className="btn" disabled={busy} onClick={() => taskAction(t.id, "pause")}>
                        <Pause size={14} /> Pause
                      </button>
                    ) : (
                      <button type="button" className="btn" disabled={busy} onClick={() => taskAction(t.id, "resume")}>
                        <RotateCcw size={14} /> Resume
                      </button>
                    )}
                    <button type="button" className="btn" disabled={busy} onClick={() => taskAction(t.id, "cancel")}>
                      <XCircle size={14} /> Cancel
                    </button>
                    <button type="button" className="btn" disabled={busy} onClick={() => taskAction(t.id, "delete")}>
                      <Trash2 size={14} /> Delete
                    </button>
                  </td>
                </tr>
              ))}
              {!tasks.length && (
                <tr>
                  <td colSpan={8}>No scheduled tasks configured yet.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="panel record">
        <h3>Execution Logs & Retry Queue ({logs.length})</h3>
        <div className="table-wrap">
          <table className="mini-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Task</th>
                <th>Status</th>
                <th>Worker</th>
                <th>Attempt</th>
                <th>Processed / Saved / Failed</th>
                <th>RAM (MB)</th>
                <th>Notes / Error</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id}>
                  <td>#{l.id}</td>
                  <td>
                    #{l.task_id ?? "—"} ({l.task_type})
                  </td>
                  <td>{l.status}</td>
                  <td>{l.worker_kind}</td>
                  <td>{l.attempt}</td>
                  <td>
                    {l.items_processed} / {l.items_succeeded} / {l.items_failed}
                  </td>
                  <td>{l.memory_mb ?? "—"}</td>
                  <td>{l.error_message || l.log_text || "—"}</td>
                </tr>
              ))}
              {!logs.length && (
                <tr>
                  <td colSpan={8}>No task execution logs recorded yet.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
