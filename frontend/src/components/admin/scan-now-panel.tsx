"use client";
import { useEffect, useState } from "react";
import { AlertOctagon, Pause, Play, RefreshCw, ShieldAlert, XCircle } from "lucide-react";
import { request, title } from "@/lib/data";
import { api } from "./catalog";

type SourceSummaryItem = {
  id: number;
  name: string;
  kind: string;
  url: string;
  host: string;
  enabled: boolean;
  status: string;
  permitted_method: string;
  availability_status: string;
  last_scanned_at?: string | null;
  collection_allowed: boolean;
  storage_allowed: boolean;
  local_display_allowed: boolean;
  republication_allowed: boolean;
  commercial_reuse_allowed: boolean;
  evidence_quality: string;
  can_scan_locally: boolean;
  last_scan_result?: string | null;
  last_scan_found: number;
  last_scan_error?: string | null;
};

type ActiveScanJob = {
  id: number;
  source_id?: number | null;
  status: string;
  total_urls: number;
  processed_urls: number;
  jobs_extracted: number;
  jobs_duplicates: number;
  jobs_saved: number;
  jobs_rejected?: number;
  error_count: number;
  notes?: string | null;
  created_at: string;
  updated_at?: string | null;
};

type ScanSummaryPayload = {
  sources: SourceSummaryItem[];
  failed_sources: SourceSummaryItem[];
  active_scans: ActiveScanJob[];
};

export function ScanNowPanel({ onChanged }: { onChanged: (msg: string) => void }) {
  const [summary, setSummary] = useState<ScanSummaryPayload | null>(null);
  const [selectedId, setSelectedId] = useState<number | "">("");
  const [autoActivateLocal, setAutoActivateLocal] = useState(true);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [activeJob, setActiveJob] = useState<ActiveScanJob | null>(null);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let alive = true;
    request<ScanSummaryPayload>(api + "sources/scan-summary")
      .then((res) => {
        if (!alive) return;
        setSummary(res);
        if (!selectedId) {
          const firstReady = res.sources.find((s) => s.can_scan_locally) || res.sources[0];
          if (firstReady) setSelectedId(firstReady.id);
        }
        if (res.active_scans.length) setActiveJob(res.active_scans[0]);
      })
      .catch(() => {
        // Ignore transient offline UI load
      });
    return () => {
      alive = false;
    };
  }, [tick, selectedId]);

  useEffect(() => {
    if (!activeJob || !["queued", "running"].includes(activeJob.status)) return;
    const timer = setInterval(async () => {
      try {
        const fresh = await request<ActiveScanJob>(api + `scanner/jobs/${activeJob.id}`);
        setActiveJob(fresh);
        if (!["queued", "running"].includes(fresh.status)) {
          clearInterval(timer);
          setTick((x) => x + 1);
          onChanged(`Scan #${fresh.id} ${fresh.status}: ${fresh.jobs_extracted} extracted, ${fresh.jobs_saved} saved, ${fresh.jobs_duplicates} duplicates.`);
        }
      } catch {
        clearInterval(timer);
      }
    }, 900);
    return () => clearInterval(timer);
  }, [activeJob, onChanged]);

  const selectedSource = summary?.sources.find((s) => s.id === Number(selectedId));

  async function triggerScanNow() {
    if (!selectedId) return;
    setBusy(true);
    setMsg(`Starting authorized collection for ${selectedSource?.name || "selected source"}…`);
    try {
      const sj = await request<ActiveScanJob>(
        api + `sources/${selectedId}/scan-now?background=true&auto_activate_local=${autoActivateLocal ? "true" : "false"}`,
        { method: "POST", body: "{}" },
      );
      setActiveJob(sj);
      setMsg(`Scan #${sj.id} started (${sj.status}).`);
      setTick((x) => x + 1);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Scan could not start due to source policy.");
    } finally {
      setBusy(false);
    }
  }

  async function scanControl(action: "pause" | "cancel") {
    if (!activeJob) return;
    setBusy(true);
    try {
      const res = await request<ActiveScanJob>(api + `scanner/jobs/${activeJob.id}/${action}`, {
        method: "POST",
        body: "{}",
      });
      setActiveJob(res);
      setMsg(`Scan #${res.id}: ${res.status}`);
      setTick((x) => x + 1);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : `Failed to ${action} scan.`);
    } finally {
      setBusy(false);
    }
  }

  async function emergencyStop() {
    if (!confirm("Activate Emergency Stop? This disables automation and stops active scans immediately.")) return;
    setBusy(true);
    try {
      await request(api + "automation/emergency-stop", { method: "POST", body: "{}" });
      setMsg("Emergency Stop activated.");
      setTick((x) => x + 1);
      onChanged("Emergency Stop activated.");
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Emergency Stop failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel record mt-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <strong>Scan Now — Authorized Collection &amp; Progress</strong>
        <button type="button" className="btn" onClick={() => setTick((x) => x + 1)}>
          <RefreshCw size={14} /> Refresh
        </button>
      </div>

      <div className="fields mt-3">
        <div className="flex flex-wrap items-end gap-3">
          <label className="grow">
            Select registered source
            <select
              className="field"
              aria-label="Select source for Scan Now"
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value ? Number(e.target.value) : "")}
            >
              {(summary?.sources || []).map((s) => (
                <option key={s.id} value={s.id}>
                  #{s.id} · {s.name} ({s.can_scan_locally ? "Local Authorized" : s.enabled ? "Enabled" : "Disabled / Prohibited"})
                </option>
              ))}
            </select>
          </label>
          <button type="button" className="btn primary" disabled={busy || !selectedId} onClick={triggerScanNow}>
            <Play size={15} /> Scan Now
          </button>
          {activeJob && ["queued", "running"].includes(activeJob.status) && (
            <>
              <button type="button" className="btn" disabled={busy} onClick={() => scanControl("pause")}>
                <Pause size={15} /> Pause
              </button>
              <button type="button" className="btn" disabled={busy} onClick={() => scanControl("cancel")}>
                <XCircle size={15} /> Cancel
              </button>
            </>
          )}
          <button type="button" className="btn" disabled={busy} onClick={emergencyStop}>
            <AlertOctagon size={15} /> Emergency Stop
          </button>
        </div>

        <label className="check">
          <input
            type="checkbox"
            checked={autoActivateLocal}
            onChange={(e) => setAutoActivateLocal(e.target.checked)}
          />
          Stage &amp; activate eligible vacancies in local localhost search only (strictly excludes public/commercial export unless licensed)
        </label>

        {selectedSource && (
          <div className="flex flex-wrap gap-1 text-sm">
            <span className="tag">Status: {title(selectedSource.status)}</span>
            <span className="tag">Method: {title(selectedSource.permitted_method)}</span>
            <span className="tag">Evidence: {title(selectedSource.evidence_quality)}</span>
            <span className="tag">Collect: {selectedSource.collection_allowed ? "Yes" : "No"}</span>
            <span className="tag">Store: {selectedSource.storage_allowed ? "Yes" : "No"}</span>
            <span className="tag">Local Display: {selectedSource.local_display_allowed ? "Yes" : "No"}</span>
            <span className="tag">Public Republish: {selectedSource.republication_allowed ? "Yes" : "No"}</span>
            <span className="tag">Commercial: {selectedSource.commercial_reuse_allowed ? "Yes" : "No"}</span>
            <span className="tag">
              Last scan: {selectedSource.last_scanned_at ? selectedSource.last_scanned_at.slice(0, 16).replace("T", " ") + " UTC" : "Never"}
            </span>
          </div>
        )}

        {activeJob && (
          <div className="panel record text-sm">
            <strong>Latest Scan #{activeJob.id}</strong> · {title(activeJob.status)} · URLs {activeJob.processed_urls}/{activeJob.total_urls} ·
            Extracted {activeJob.jobs_extracted} · Newly saved {activeJob.jobs_saved} · Duplicates {activeJob.jobs_duplicates} ·
            Rejected {activeJob.jobs_rejected ?? 0} · Errors {activeJob.error_count}
          </div>
        )}

        {summary && summary.failed_sources.length > 0 && (
          <details>
            <summary>
              <ShieldAlert size={14} className="inline mr-1" /> Failed or unreachable sources ({summary.failed_sources.length})
            </summary>
            <div className="mt-2 fields">
              {summary.failed_sources.slice(0, 10).map((f) => (
                <p key={f.id} className="text-sm">
                  #{f.id} <strong>{f.name}</strong> ({f.availability_status}) — {f.last_scan_error || "Unavailable / restricted"}
                </p>
              ))}
            </div>
          </details>
        )}

        {msg && <p className="notice">{msg}</p>}
      </div>
    </section>
  );
}
