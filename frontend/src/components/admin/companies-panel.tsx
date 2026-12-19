"use client";
import { useEffect, useState } from "react";
import { Download, Play, Pause, RotateCcw, Upload, XCircle } from "lucide-react";
import { request, uploadFile, type Page } from "@/lib/data";
import { api } from "./catalog";

type ImportJob = {
  id: number;
  filename: string;
  file_format: string;
  file_size_bytes: number;
  status: string;
  total_rows: number;
  processed_rows: number;
  inserted_rows: number;
  duplicate_rows: number;
  error_rows: number;
  cursor_offset: number;
  column_mapping_json?: string | null;
  created_at: string;
};

type PreviewPayload = {
  import_job: ImportJob;
  columns: string[];
  suggested_mapping: Record<string, string>;
  sample_count: number;
  estimated_total_rows: number;
  preview: { row_number: number; valid: boolean; normalized?: Record<string, unknown>; error?: string }[];
};

const TARGET_FIELDS = [
  "name",
  "sector",
  "country",
  "state",
  "district",
  "city",
  "industry",
  "is_mnc",
  "website",
  "description",
  "discovery_source",
];

export function CompaniesToolsPanel({ onChanged }: { onChanged: (msg: string) => void }) {
  const [openTool, setOpenTool] = useState<"none" | "import" | "history" | "discovery">("none");
  const [busy, setBusy] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");
  const [preview, setPreview] = useState<PreviewPayload | null>(null);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [activeJob, setActiveJob] = useState<ImportJob | null>(null);
  const [history, setHistory] = useState<ImportJob[]>([]);
  const [errorItems, setErrorItems] = useState<{ row: number; name?: string; error: string }[] | null>(null);
  const [datasetPath, setDatasetPath] = useState("");

  const [historyVersion, setHistoryVersion] = useState(0);

  function loadHistory() {
    setHistoryVersion((v) => v + 1);
  }

  useEffect(() => {
    if (openTool !== "history" && openTool !== "import") return;
    let active = true;
    request<Page<ImportJob>>(api + "companies/imports?size=10")
      .then((data) => {
        if (active) setHistory(data.items);
      })
      .catch(() => {
        // Ignore on closed panel
      });
    return () => {
      active = false;
    };
  }, [openTool, historyVersion]);

  useEffect(() => {
    if (!activeJob || activeJob.status !== "running") return;
    const timer = setInterval(async () => {
      try {
        const fresh = await request<ImportJob>(api + "companies/imports/" + activeJob.id);
        setActiveJob(fresh);
        if (fresh.status !== "running") {
          clearInterval(timer);
          void loadHistory();
          onChanged(`Import #${fresh.id} ${fresh.status}: ${fresh.inserted_rows} inserted, ${fresh.duplicate_rows} duplicates.`);
        }
      } catch {
        clearInterval(timer);
      }
    }, 800);
    return () => clearInterval(timer);
  }, [activeJob, onChanged]);

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setStatusMsg("Streaming upload & generating preview…");
    setErrorItems(null);
    try {
      const res = await uploadFile<PreviewPayload>(api + "companies/imports/upload", file);
      setPreview(res);
      setMapping(res.suggested_mapping || {});
      setActiveJob(res.import_job);
      setStatusMsg(`Uploaded ${res.import_job.filename} (~${res.estimated_total_rows} rows). Review mapping and start.`);
      void loadHistory();
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setBusy(false);
    }
  }

  async function saveMapping() {
    if (!activeJob) return;
    setBusy(true);
    try {
      await request(api + `companies/imports/${activeJob.id}/mapping`, {
        method: "PUT",
        body: JSON.stringify({ mapping }),
      });
      const updated = await request<Omit<PreviewPayload, "import_job">>(
        api + `companies/imports/${activeJob.id}/preview`,
      );
      setPreview({ import_job: activeJob, ...updated });
      setStatusMsg("Column mapping updated and preview refreshed.");
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Could not update mapping.");
    } finally {
      setBusy(false);
    }
  }

  async function controlImport(jobId: number, action: "start" | "pause" | "cancel" | "resume") {
    setBusy(true);
    try {
      const suffix = action === "start" || action === "resume" ? "?background=true" : "";
      const job = await request<ImportJob>(api + `companies/imports/${jobId}/${action}${suffix}`, {
        method: "POST",
        body: "{}",
      });
      setActiveJob(job);
      setStatusMsg(`Import #${job.id} is ${job.status}.`);
      void loadHistory();
      if (job.status === "completed") {
        onChanged(`Import #${job.id} completed (${job.inserted_rows} added).`);
      }
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Action failed.");
    } finally {
      setBusy(false);
    }
  }

  async function showErrors(jobId: number) {
    try {
      const data = await request<{ errors: { row: number; name?: string; error: string }[] }>(
        api + `companies/imports/${jobId}/errors`,
      );
      setErrorItems(data.errors);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Failed to load errors.");
    }
  }

  async function batchVerifyWebsites() {
    setBusy(true);
    setStatusMsg("Verifying candidate websites via SSRF-pinned transport…");
    try {
      const res = await request<{ checked: number }>(api + "companies/verify-websites", {
        method: "POST",
        body: JSON.stringify({ limit: 15, use_wikidata: false }),
      });
      setStatusMsg(`Checked ${res.checked} company website(s).`);
      onChanged(`Checked ${res.checked} company websites.`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Batch verification failed.");
    } finally {
      setBusy(false);
    }
  }

  async function runEmployerSync() {
    setBusy(true);
    try {
      const res = await request<{ inserted_count: number; updated_count: number }>(
        api + "discovery/employers?country=IN",
        { method: "POST", body: "{}" },
      );
      setStatusMsg(`Employer sync: ${res.inserted_count} discovered, ${res.updated_count} marked actively hiring.`);
      onChanged("Company discovery sync completed.");
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Discovery sync failed.");
    } finally {
      setBusy(false);
    }
  }

  async function runDatasetSync(e: React.FormEvent) {
    e.preventDefault();
    if (!datasetPath.trim()) return;
    setBusy(true);
    try {
      const res = await request<{ inserted_count: number; skipped_count: number }>(
        api + "discovery/dataset",
        {
          method: "POST",
          body: JSON.stringify({ dataset_path: datasetPath.trim(), country: "IN", limit: 1000 }),
        },
      );
      setStatusMsg(`Dataset discovery: ${res.inserted_count} inserted, ${res.skipped_count} skipped.`);
      onChanged("Authorized dataset discovery completed.");
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Dataset discovery failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="panel record mt-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <strong>Bulk Import, Discovery & Export</strong>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            className={"btn " + (openTool === "import" ? "primary" : "")}
            onClick={() => setOpenTool(openTool === "import" ? "none" : "import")}
          >
            <Upload size={15} /> Bulk Import (CSV/XLSX/JSON)
          </button>
          <button
            type="button"
            className={"btn " + (openTool === "history" ? "primary" : "")}
            onClick={() => setOpenTool(openTool === "history" ? "none" : "history")}
          >
            Import History
          </button>
          <button
            type="button"
            className={"btn " + (openTool === "discovery" ? "primary" : "")}
            onClick={() => setOpenTool(openTool === "discovery" ? "none" : "discovery")}
          >
            Discovery Tools
          </button>
          <a className="btn" href={api + "companies/export?fmt=csv"} download>
            <Download size={15} /> Export CSV
          </a>
          <a className="btn" href={api + "companies/export?fmt=xlsx"} download>
            Export XLSX
          </a>
          <a className="btn" href={api + "companies/export?fmt=json"} download>
            Export JSON
          </a>
        </div>
      </div>

      {statusMsg && <p className="notice">{statusMsg}</p>}

      {openTool === "import" && (
        <div className="mt-3 fields">
          <label>
            Select CSV, XLSX, or JSON/JSONL file (streamed to disk, up to 100 MB)
            <input
              type="file"
              accept=".csv,.xlsx,.xlsm,.json,.jsonl,.ndjson"
              disabled={busy}
              onChange={handleUpload}
            />
          </label>

          {preview && activeJob && (
            <div className="fields mt-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <strong>
                  Job #{activeJob.id} · {activeJob.filename} ({activeJob.status})
                </strong>
                <span>
                  Processed {activeJob.processed_rows} / ~{activeJob.total_rows} · Inserted {activeJob.inserted_rows} ·
                  Duplicates {activeJob.duplicate_rows} · Errors {activeJob.error_rows}
                </span>
              </div>

              <div className="table-wrap">
                <table className="mini-table">
                  <thead>
                    <tr>
                      <th>Target Field</th>
                      <th>Source Column</th>
                    </tr>
                  </thead>
                  <tbody>
                    {TARGET_FIELDS.map((field) => (
                      <tr key={field}>
                        <td>{field}</td>
                        <td>
                          <select
                            className="field"
                            value={mapping[field] || ""}
                            onChange={(e) => setMapping({ ...mapping, [field]: e.target.value })}
                          >
                            <option value="">(Unmapped)</option>
                            {preview.columns.map((col) => (
                              <option key={col} value={col}>
                                {col}
                              </option>
                            ))}
                          </select>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="flex flex-wrap gap-2">
                <button type="button" className="btn" disabled={busy} onClick={saveMapping}>
                  Save mapping
                </button>
                {["uploaded", "mapped"].includes(activeJob.status) && (
                  <button
                    type="button"
                    className="btn primary"
                    disabled={busy}
                    onClick={() => controlImport(activeJob.id, "start")}
                  >
                    <Play size={15} /> Start import
                  </button>
                )}
                {activeJob.status === "running" && (
                  <button
                    type="button"
                    className="btn"
                    disabled={busy}
                    onClick={() => controlImport(activeJob.id, "pause")}
                  >
                    <Pause size={15} /> Pause
                  </button>
                )}
                {["paused", "cancelled", "failed"].includes(activeJob.status) && (
                  <button
                    type="button"
                    className="btn primary"
                    disabled={busy}
                    onClick={() => controlImport(activeJob.id, "resume")}
                  >
                    <RotateCcw size={15} /> Resume from row {activeJob.cursor_offset}
                  </button>
                )}
                {activeJob.status !== "completed" && activeJob.status !== "cancelled" && (
                  <button
                    type="button"
                    className="btn"
                    disabled={busy}
                    onClick={() => controlImport(activeJob.id, "cancel")}
                  >
                    <XCircle size={15} /> Cancel
                  </button>
                )}
                {activeJob.error_rows > 0 && (
                  <button type="button" className="btn" onClick={() => showErrors(activeJob.id)}>
                    View errors ({activeJob.error_rows})
                  </button>
                )}
              </div>

              <details open>
                <summary>Preview first {preview.preview.length} rows</summary>
                <div className="table-wrap mt-2">
                  <table className="mini-table">
                    <thead>
                      <tr>
                        <th>Row</th>
                        <th>Status</th>
                        <th>Company</th>
                        <th>Country / State / City</th>
                        <th>Industry</th>
                        <th>Candidate Website</th>
                      </tr>
                    </thead>
                    <tbody>
                      {preview.preview.map((r) => (
                        <tr key={r.row_number}>
                          <td>{r.row_number}</td>
                          <td>{r.valid ? "Valid" : r.error}</td>
                          <td>{String(r.normalized?.name || "—")}</td>
                          <td>
                            {[r.normalized?.country, r.normalized?.state, r.normalized?.city]
                              .filter(Boolean)
                              .join(" · ") || "—"}
                          </td>
                          <td>{String(r.normalized?.industry || "—")}</td>
                          <td>{String(r.normalized?.website || "—")}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            </div>
          )}
        </div>
      )}

      {openTool === "history" && (
        <div className="table-wrap mt-3">
          <table className="mini-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>File</th>
                <th>Status</th>
                <th>Processed</th>
                <th>Inserted</th>
                <th>Dupes</th>
                <th>Errors</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {history.map((h) => (
                <tr key={h.id}>
                  <td>#{h.id}</td>
                  <td>{h.filename}</td>
                  <td>{h.status}</td>
                  <td>{h.processed_rows}</td>
                  <td>{h.inserted_rows}</td>
                  <td>{h.duplicate_rows}</td>
                  <td>{h.error_rows}</td>
                  <td className="flex flex-wrap gap-1">
                    {["paused", "cancelled", "failed", "uploaded", "mapped"].includes(h.status) && (
                      <button
                        type="button"
                        className="btn"
                        onClick={() => controlImport(h.id, h.cursor_offset > 0 ? "resume" : "start")}
                      >
                        {h.cursor_offset > 0 ? "Resume" : "Start"}
                      </button>
                    )}
                    {h.error_rows > 0 && (
                      <button type="button" className="btn" onClick={() => showErrors(h.id)}>
                        Errors
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {!history.length && (
                <tr>
                  <td colSpan={8}>No import history yet.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {openTool === "discovery" && (
        <div className="fields mt-3">
          <div className="flex flex-wrap gap-2">
            <button type="button" className="btn primary" disabled={busy} onClick={batchVerifyWebsites}>
              Batch verify candidate websites
            </button>
            <button type="button" className="btn" disabled={busy} onClick={runEmployerSync}>
              Sync employers from extracted jobs
            </button>
          </div>
          <form className="control-bar" onSubmit={runDatasetSync}>
            <input
              className="field"
              placeholder="Authorized local dataset path inside data/ (e.g. data/india_companies.csv)"
              value={datasetPath}
              onChange={(e) => setDatasetPath(e.target.value)}
            />
            <button className="btn" disabled={busy}>
              Run dataset discovery
            </button>
          </form>
        </div>
      )}

      {errorItems && (
        <div className="mt-3">
          <strong>Error report ({errorItems.length} shown)</strong>
          <div className="table-wrap mt-2">
            <table className="mini-table">
              <thead>
                <tr>
                  <th>Row</th>
                  <th>Name</th>
                  <th>Reason</th>
                </tr>
              </thead>
              <tbody>
                {errorItems.map((err, idx) => (
                  <tr key={idx}>
                    <td>{err.row}</td>
                    <td>{err.name || "—"}</td>
                    <td>{err.error}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
