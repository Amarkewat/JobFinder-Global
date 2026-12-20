"use client";
import { useEffect, useState } from "react";
import { CheckSquare, Pause, Play, RefreshCw, Search, Upload, XCircle } from "lucide-react";
import { request, uploadFile, type Page } from "@/lib/data";
import { api } from "./catalog";

type ScanJob = {
  id: number;
  mode: string;
  status: string;
  total_urls: number;
  processed_urls: number;
  career_pages_found: number;
  jobs_extracted: number;
  jobs_duplicates: number;
  jobs_saved: number;
  jobs_rejected?: number;
  rejection_diagnostics_json?: string | null;
  error_count: number;
  cursor_index: number;
  notes?: string | null;
  created_at: string;
};

type ExtractedItem = {
  id: number;
  title: string;
  company_name: string;
  location: string;
  country: string;
  work_mode: string;
  employment_type: string;
  salary_text?: string | null;
  experience_text?: string | null;
  skills_json?: string | null;
  apply_url: string;
  source_url: string;
  page_type: string;
  ats_provider?: string | null;
  generated_summary?: string | null;
  duplicate_of_job_id?: number | null;
  review_status: string;
  rejection_code?: string | null;
  rejection_reason?: string | null;
};

export function SmartScannerPanel({ onSaved }: { onSaved: (msg: string) => void }) {
  const [urlsText, setUrlsText] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [usePlaywright, setUsePlaywright] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [scanJob, setScanJob] = useState<ScanJob | null>(null);
  const [recentScans, setRecentScans] = useState<ScanJob[]>([]);
  const [extracted, setExtracted] = useState<ExtractedItem[]>([]);
  const [selected, setSelected] = useState<Record<number, boolean>>({});

  const [recentVersion, setRecentVersion] = useState(0);
  const [extractedVersion, setExtractedVersion] = useState(0);

  function loadRecent() {
    setRecentVersion((v) => v + 1);
  }

  function loadExtracted() {
    setExtractedVersion((v) => v + 1);
  }

  useEffect(() => {
    let active = true;
    request<Page<ScanJob>>(api + "scanner/jobs?size=5")
      .then((data) => {
        if (!active) return;
        setRecentScans(data.items);
        setScanJob((prev) => prev || data.items[0] || null);
      })
      .catch(() => {
        // Ignore
      });
    return () => {
      active = false;
    };
  }, [recentVersion]);

  useEffect(() => {
    if (!scanJob) return;
    let active = true;
    request<Page<ExtractedItem>>(api + `scanner/jobs/${scanJob.id}/extracted?size=50`)
      .then((data) => {
        if (!active) return;
        setExtracted(data.items);
        const nextSel: Record<number, boolean> = {};
        for (const item of data.items) {
          if (item.review_status === "preview") nextSel[item.id] = true;
        }
        setSelected(nextSel);
      })
      .catch(() => {
        if (active) setExtracted([]);
      });
    return () => {
      active = false;
    };
  }, [scanJob, extractedVersion]);

  useEffect(() => {
    if (!scanJob || !["queued", "running"].includes(scanJob.status)) return;
    const timer = setInterval(async () => {
      try {
        const fresh = await request<ScanJob>(api + `scanner/jobs/${scanJob.id}`);
        setScanJob(fresh);
        if (!["queued", "running"].includes(fresh.status)) {
          clearInterval(timer);
          loadExtracted();
          loadRecent();
        }
      } catch {
        clearInterval(timer);
      }
    }, 900);
    return () => clearInterval(timer);
  }, [scanJob]);

  async function handleBulkFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    try {
      const res = await uploadFile<{ valid_urls: string[]; total_valid: number; invalid_entries: string[] }>(
        api + "scanner/bulk-upload",
        file,
      );
      setUrlsText(res.valid_urls.join("\n"));
      setNotice(`Loaded ${res.total_valid} valid HTTPS URL(s) (${res.invalid_entries.length} invalid skipped).`);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Could not parse URL list.");
    } finally {
      setBusy(false);
    }
  }

  async function startScan(e: React.FormEvent) {
    e.preventDefault();
    const urls = urlsText
      .split(/\s+/)
      .map((u) => u.trim())
      .filter(Boolean);
    if (!urls.length) {
      setNotice("Paste at least one HTTPS company or career URL.");
      return;
    }
    setBusy(true);
    setNotice("Running SSRF-hardened scan…");
    try {
      const mode = urls.length === 1 ? "single" : urls.length <= 10 ? "multi" : "bulk";
      const res = await request<ScanJob>(api + "scanner/scan", {
        method: "POST",
        body: JSON.stringify({
          urls,
          mode,
          operator_confirmed_permission: confirmed,
          use_playwright: usePlaywright,
          run_immediately: urls.length <= 3,
        }),
      });
      setScanJob(res);
      setNotice(
        `Scan #${res.id} ${res.status}: ${res.career_pages_found} career pages, ${res.jobs_extracted} extracted.`,
      );
      void loadRecent();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Scan failed.");
    } finally {
      setBusy(false);
    }
  }

  async function controlScan(action: "pause" | "resume" | "cancel" | "rescan") {
    if (!scanJob) return;
    setBusy(true);
    try {
      const res = await request<ScanJob>(api + `scanner/jobs/${scanJob.id}/${action}`, {
        method: "POST",
        body: "{}",
      });
      setScanJob(res);
      setNotice(`Scan #${res.id}: ${res.status}`);
      void loadRecent();
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Scan action failed.");
    } finally {
      setBusy(false);
    }
  }

  async function saveSelected() {
    if (!scanJob) return;
    const ids = Object.entries(selected)
      .filter(([, checked]) => checked)
      .map(([id]) => Number(id));
    if (!ids.length) {
      setNotice("Select at least one preview item to approve and save.");
      return;
    }
    setBusy(true);
    try {
      const res = await request<{ saved: number; duplicates: number }>(api + `scanner/jobs/${scanJob.id}/save`, {
        method: "POST",
        body: JSON.stringify({ extracted_ids: ids }),
      });
      setNotice(`Saved ${res.saved} pending draft(s) to Verification queue (${res.duplicates} duplicates linked).`);
      loadExtracted();
      onSaved(`Saved ${res.saved} extracted job(s) to Verification queue.`);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Failed saving jobs.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="panel record mt-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <strong>Smart Website Scanner (HTTPX + BeautifulSoup first)</strong>
        <label className="btn">
          <Upload size={15} /> Import URL list (.txt/.csv/.json)
          <input type="file" accept=".txt,.csv,.json" hidden onChange={handleBulkFile} />
        </label>
      </div>

      <form className="fields mt-2" onSubmit={startScan}>
        <label>
          Company, Career, ATS, RSS, or Job URL(s) — one per line
          <textarea
            rows={3}
            placeholder="https://example.com/careers"
            value={urlsText}
            onChange={(e) => setUrlsText(e.target.value)}
          />
        </label>
        <div className="flex flex-wrap gap-4">
          <label className="check">
            <input
              type="checkbox"
              checked={confirmed}
              onChange={(e) => setConfirmed(e.target.checked)}
            />
            I have reviewed the registered endpoint and its documented permissions
          </label>
          <label className="check">
            <input
              type="checkbox"
              checked={usePlaywright}
              onChange={(e) => setUsePlaywright(e.target.checked)}
            />
            Allow Playwright fallback if needed (max 1 browser worker)
          </label>
        </div>
        <div className="flex flex-wrap gap-2">
          <button className="btn primary" disabled={busy}>
            <Search size={15} /> Start URL scan
          </button>
          {scanJob && ["running", "queued"].includes(scanJob.status) && (
            <button type="button" className="btn" onClick={() => controlScan("pause")}>
              <Pause size={15} /> Pause scan
            </button>
          )}
          {scanJob && ["paused", "failed"].includes(scanJob.status) && (
            <button type="button" className="btn" onClick={() => controlScan("resume")}>
              <Play size={15} /> Resume scan
            </button>
          )}
          {scanJob && !["completed", "cancelled"].includes(scanJob.status) && (
            <button type="button" className="btn" onClick={() => controlScan("cancel")}>
              <XCircle size={15} /> Cancel scan
            </button>
          )}
          {scanJob && (
            <button type="button" className="btn" onClick={() => controlScan("rescan")}>
              <RefreshCw size={15} /> Rescan
            </button>
          )}
        </div>
      </form>

      {notice && <p className="notice">{notice}</p>}

      {scanJob && (
        <div className="mt-2">
          <p>
            <strong>Scan #{scanJob.id}</strong> ({scanJob.status}) · URLs {scanJob.processed_urls}/{scanJob.total_urls} ·
            Career pages {scanJob.career_pages_found} · Extracted {scanJob.jobs_extracted} · Rejected non-vacancies{" "}
            {scanJob.jobs_rejected ?? 0} · Duplicates {scanJob.jobs_duplicates} · Saved {scanJob.jobs_saved}
          </p>
          {scanJob.rejection_diagnostics_json && scanJob.rejection_diagnostics_json !== "[]" && (
            <details className="mt-1">
              <summary>Rejected non-vacancy diagnostics</summary>
              <pre className="whitespace-pre-wrap text-sm mt-1">{scanJob.rejection_diagnostics_json}</pre>
            </details>
          )}
          {scanJob.notes && (
            <details className="mt-1">
              <summary>Scan trace</summary>
              <pre className="whitespace-pre-wrap text-sm mt-1">{scanJob.notes}</pre>
            </details>
          )}
        </div>
      )}

      {extracted.length > 0 && (
        <div className="mt-3 fields">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <strong>Extracted Job Preview ({extracted.length})</strong>
            <button type="button" className="btn primary" disabled={busy} onClick={saveSelected}>
              <CheckSquare size={15} /> Approve & Save Selected to Drafts
            </button>
          </div>
          {extracted.map((item) => (
            <div key={item.id} className="panel record">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <label className="check">
                  <input
                    type="checkbox"
                    disabled={item.review_status !== "preview"}
                    checked={Boolean(selected[item.id])}
                    onChange={(e) => setSelected({ ...selected, [item.id]: e.target.checked })}
                  />
                  <strong>{item.title}</strong> — {item.company_name}
                </label>
                <div className="flex gap-2">
                  {item.ats_provider && <span className="tag">{item.ats_provider}</span>}
                  <span className="tag">
                    {item.duplicate_of_job_id ? `Duplicate of #${item.duplicate_of_job_id}` : item.review_status}
                  </span>
                </div>
              </div>
              <p>
                {item.location} ({item.country}) · {item.work_mode} · {item.employment_type}
                {item.salary_text ? ` · ${item.salary_text}` : ""}
                {item.experience_text ? ` · ${item.experience_text}` : ""}
              </p>
              {item.rejection_reason && (
                <p className="notice">
                  Rejected ({item.rejection_code || "REJECTED"}): {item.rejection_reason}
                </p>
              )}
              {item.generated_summary && (
                <details>
                  <summary>Standardized summary & official link</summary>
                  <p className="whitespace-pre-wrap mt-2">{item.generated_summary}</p>
                </details>
              )}
            </div>
          ))}
        </div>
      )}

      {recentScans.length > 0 && (
        <details className="mt-2">
          <summary>Recent scan jobs ({recentScans.length})</summary>
          <div className="flex flex-wrap gap-2 mt-2">
            {recentScans.map((sj) => (
              <button
                key={sj.id}
                type="button"
                className={"btn " + (scanJob?.id === sj.id ? "primary" : "")}
                onClick={() => setScanJob(sj)}
              >
                Scan #{sj.id} ({sj.status}, {sj.jobs_extracted} found)
              </button>
            ))}
          </div>
        </details>
      )}
    </div>
  );
}
