"use client";
import { useEffect, useState } from "react";
import { Download, Play, Pause, RotateCcw, Sparkles, Upload, XCircle } from "lucide-react";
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

type DiscoveryOverview = {
  total_companies: number;
  verified_websites: number;
  candidate_websites: number;
  under_review_websites: number;
  unknown_websites: number;
  rejected_websites: number;
  unreachable_websites: number;
  verified_career_pages: number;
  total_career_pages: number;
  detected_ats_counts: Record<string, number>;
  ats_platform_catalog: { key: string; label: string; collection_adapter: boolean }[];
  tier_distribution: Record<string, number>;
  missing_indian_states: number;
  failed_discovery_count: number;
  permission_review_queue_count: number;
  permission_review_queue: {
    source_id: number;
    name: string;
    host: string;
    status: string;
    enabled: boolean;
    evidence_quality: string;
    robots_status: string;
    discovered_policy_url?: string | null;
    terms_summary?: string | null;
    revoked: boolean;
  }[];
};

type BatchRow = {
  id: number;
  name: string;
  status: string;
  batch_size: number;
  max_requests: number;
  requests_made: number;
  processed_count: number;
  verified_count: number;
  candidate_count: number;
  rejected_count: number;
  failed_count: number;
  skipped_count: number;
  stop_reason?: string | null;
  created_at: string;
};

type BatchDetail = {
  batch: BatchRow;
  items: {
    id: number;
    company_id: number;
    company_name: string;
    state?: string | null;
    city?: string | null;
    industry: string;
    priority_score: number;
    priority_tier: string;
    sequence_no: number;
    status: string;
    attempt_count: number;
    requests_used: number;
    website_result?: string | null;
    career_pages_found: number;
    ats_detected?: string | null;
    permission_status?: string | null;
    reviewed: boolean;
    error_message?: string | null;
  }[];
};

type DuplicateGroup = {
  reason: string;
  match_key: string;
  companies: {
    id: number;
    name: string;
    country: string;
    state?: string | null;
    city?: string | null;
    website_status: string;
    official_domain?: string | null;
    registration_id?: string | null;
    priority_score: number;
  }[];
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
  const [openTool, setOpenTool] = useState<
    "none" | "import" | "history" | "discovery" | "batches" | "duplicates" | "permissions"
  >("none");
  const [busy, setBusy] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");
  const [preview, setPreview] = useState<PreviewPayload | null>(null);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [activeJob, setActiveJob] = useState<ImportJob | null>(null);
  const [history, setHistory] = useState<ImportJob[]>([]);
  const [errorItems, setErrorItems] = useState<{ row: number; name?: string; error: string }[] | null>(null);
  const [datasetPath, setDatasetPath] = useState("");
  const [overview, setOverview] = useState<DiscoveryOverview | null>(null);
  const [batches, setBatches] = useState<BatchRow[]>([]);
  const [selectedBatch, setSelectedBatch] = useState<BatchDetail | null>(null);
  const [batchSize, setBatchSize] = useState(25);
  const [batchMaxReqs, setBatchMaxReqs] = useState(100);
  const [useWikidata, setUseWikidata] = useState(true);
  const [dupGroups, setDupGroups] = useState<DuplicateGroup[]>([]);

  const [panelVersion, setPanelVersion] = useState(0);

  function bumpVersion() {
    setPanelVersion((v) => v + 1);
  }

  useEffect(() => {
    let active = true;
    request<DiscoveryOverview>(api + "discovery/overview")
      .then((d) => {
        if (active) setOverview(d);
      })
      .catch(() => {
        // Ignore initial load error if backend restarting
      });
    return () => {
      active = false;
    };
  }, [panelVersion]);

  useEffect(() => {
    if (openTool !== "history" && openTool !== "import") return;
    let active = true;
    request<Page<ImportJob>>(api + "companies/imports?size=10")
      .then((data) => {
        if (active) setHistory(data.items);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [openTool, panelVersion]);

  useEffect(() => {
    if (openTool !== "batches") return;
    let active = true;
    request<Page<BatchRow>>(api + "discovery/batches?size=10")
      .then((data) => {
        if (active) setBatches(data.items);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [openTool, panelVersion]);

  useEffect(() => {
    if (openTool !== "duplicates") return;
    let active = true;
    request<{ groups: DuplicateGroup[] }>(api + "companies/duplicates?limit=25")
      .then((data) => {
        if (active) setDupGroups(data.groups);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [openTool, panelVersion]);

  useEffect(() => {
    if (!activeJob || activeJob.status !== "running") return;
    const timer = setInterval(async () => {
      try {
        const fresh = await request<ImportJob>(api + "companies/imports/" + activeJob.id);
        setActiveJob(fresh);
        if (fresh.status !== "running") {
          clearInterval(timer);
          bumpVersion();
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
      bumpVersion();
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
      bumpVersion();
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

  async function runOfflineEnrich() {
    setBusy(true);
    setStatusMsg("Enriching geography, legal IDs, industries, and recomputing 0-100 priority scores locally…");
    try {
      const res = await request<{ states_filled: number; industries_enriched: number; registration_ids_extracted: number }>(
        api + "companies/enrich-offline",
        { method: "POST", body: "{}" },
      );
      setStatusMsg(
        `Offline enrichment complete: ${res.states_filled} states filled, ${res.industries_enriched} industries mapped, ${res.registration_ids_extracted} IDs indexed.`,
      );
      bumpVersion();
      onChanged("Offline company enrichment & priority scoring completed.");
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Offline enrichment failed.");
    } finally {
      setBusy(false);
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
      bumpVersion();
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
      setStatusMsg(`Employer sync: ${res.inserted_count} discovered, ${res.updated_count} updated.`);
      bumpVersion();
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
      bumpVersion();
      onChanged("Authorized dataset discovery completed.");
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Dataset discovery failed.");
    } finally {
      setBusy(false);
    }
  }

  async function createBatch(runNow: boolean) {
    setBusy(true);
    setStatusMsg(runNow ? "Creating and running controlled discovery batch…" : "Creating queued discovery batch…");
    try {
      const res = await request<BatchRow>(api + "discovery/batches", {
        method: "POST",
        body: JSON.stringify({
          name: `Priority batch (${batchSize})`,
          batch_size: batchSize,
          max_requests: batchMaxReqs,
          max_duration_seconds: 1200,
          use_wikidata: useWikidata,
          discover_careers: true,
          discover_permissions: true,
          run_immediately: runNow,
        }),
      });
      setStatusMsg(`Batch #${res.id}: ${res.status} (${res.requests_made}/${res.max_requests} reqs).`);
      bumpVersion();
      await loadBatchDetail(res.id);
      onChanged(`Discovery batch #${res.id} ${res.status}.`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Could not create discovery batch.");
    } finally {
      setBusy(false);
    }
  }

  async function loadBatchDetail(id: number) {
    try {
      setSelectedBatch(await request<BatchDetail>(api + `discovery/batches/${id}`));
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Failed to load batch details.");
    }
  }

  async function controlBatch(id: number, action: "start" | "resume" | "pause" | "cancel" | "retry-failed") {
    setBusy(true);
    try {
      const b = await request<BatchRow>(api + `discovery/batches/${id}/${action}`, { method: "POST", body: "{}" });
      setStatusMsg(`Batch #${b.id} -> ${b.status}${b.stop_reason ? ` (${b.stop_reason})` : ""}.`);
      bumpVersion();
      await loadBatchDetail(b.id);
      onChanged(`Batch #${b.id} ${b.status}.`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Batch control failed.");
    } finally {
      setBusy(false);
    }
  }

  async function actBatchItem(batchId: number, itemId: number, action: "skip" | "review") {
    setBusy(true);
    try {
      await request(api + `discovery/batches/${batchId}/items/${itemId}/${action}`, {
        method: "POST",
        body: action === "review" ? JSON.stringify({ reviewed: true }) : "{}",
      });
      await loadBatchDetail(batchId);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Batch item action failed.");
    } finally {
      setBusy(false);
    }
  }

  async function mergeDuplicate(dupId: number, canonId: number) {
    const reason = prompt(`Mark company #${dupId} as duplicate of #${canonId}? Enter reason:`, "Duplicate corporate identity");
    if (!reason || reason.trim().length < 3) return;
    setBusy(true);
    try {
      await request(api + `companies/${dupId}/merge`, {
        method: "POST",
        body: JSON.stringify({ canonical_company_id: canonId, reason: reason.trim() }),
      });
      setStatusMsg(`Merged duplicate #${dupId} into #${canonId}.`);
      bumpVersion();
      onChanged(`Merged duplicate company #${dupId}.`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Merge failed.");
    } finally {
      setBusy(false);
    }
  }

  async function discoverPermForSource(sourceId: number) {
    setBusy(true);
    try {
      const res = await request<{ robots_status: string; evidence_quality: string }>(
        api + `sources/${sourceId}/discover-permission`,
        { method: "POST", body: "{}" },
      );
      setStatusMsg(`Source #${sourceId}: robots=${res.robots_status}, quality=${res.evidence_quality}.`);
      bumpVersion();
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Permission discovery failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="panel record mt-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <strong>Company Discovery, Priority & Verification Engine</strong>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn primary" disabled={busy} onClick={runOfflineEnrich}>
            <Sparkles size={15} /> Enrich offline &amp; score
          </button>
          <button
            type="button"
            className={"btn " + (openTool === "batches" ? "primary" : "")}
            onClick={() => setOpenTool(openTool === "batches" ? "none" : "batches")}
          >
            Discovery Batches
          </button>
          <button
            type="button"
            className={"btn " + (openTool === "import" ? "primary" : "")}
            onClick={() => setOpenTool(openTool === "import" ? "none" : "import")}
          >
            <Upload size={15} /> Bulk Import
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
            Tools
          </button>
          <button
            type="button"
            className={"btn " + (openTool === "duplicates" ? "primary" : "")}
            onClick={() => setOpenTool(openTool === "duplicates" ? "none" : "duplicates")}
          >
            Duplicates
          </button>
          <button
            type="button"
            className={"btn " + (openTool === "permissions" ? "primary" : "")}
            onClick={() => setOpenTool(openTool === "permissions" ? "none" : "permissions")}
          >
            Permissions Queue{overview ? ` (${overview.permission_review_queue_count})` : ""}
          </button>
          <a className="btn" href={api + "companies/export?fmt=csv"} download>
            <Download size={15} /> CSV
          </a>
          <a className="btn" href={api + "companies/export?fmt=json"} download>
            JSON
          </a>
        </div>
      </div>

      {overview && (
        <div className="mt-3 fields">
          <div className="flex flex-wrap gap-1">
            <span className="tag">Total: {overview.total_companies}</span>
            <span className="tag">Verified Web: {overview.verified_websites}</span>
            <span className="tag">Candidate: {overview.candidate_websites}</span>
            <span className="tag">Under Review: {overview.under_review_websites}</span>
            <span className="tag">Unknown: {overview.unknown_websites}</span>
            <span className="tag">Rejected/Invalid: {overview.rejected_websites}</span>
            <span className="tag">Verified Careers: {overview.verified_career_pages}</span>
            <span className="tag">Failed Discovery: {overview.failed_discovery_count}</span>
            <span className="tag">Missing IN States: {overview.missing_indian_states}</span>
          </div>
          <div className="flex flex-wrap gap-1">
            {Object.entries(overview.tier_distribution).map(([t, cnt]) => (
              <span key={t} className="tag">
                {t}: {cnt}
              </span>
            ))}
            {Object.entries(overview.detected_ats_counts).map(([ats, cnt]) => (
              <span key={ats} className="tag">
                ATS {ats}: {cnt}
              </span>
            ))}
          </div>
        </div>
      )}

      {statusMsg && <p className="notice">{statusMsg}</p>}

      {openTool === "batches" && (
        <div className="fields mt-3">
          <div className="control-bar">
            <label>
              Batch size{" "}
              <select
                className="field"
                value={batchSize}
                onChange={(e) => setBatchSize(Number(e.target.value))}
              >
                <option value={10}>10</option>
                <option value={25}>25 (Default)</option>
                <option value={50}>50</option>
                <option value={100}>100</option>
              </select>
            </label>
            <label>
              Max HTTP requests{" "}
              <input
                type="number"
                min={1}
                max={500}
                className="field"
                value={batchMaxReqs}
                onChange={(e) => setBatchMaxReqs(Number(e.target.value))}
              />
            </label>
            <label className="check">
              <input
                type="checkbox"
                checked={useWikidata}
                onChange={(e) => setUseWikidata(e.target.checked)}
              />
              Use Wikidata P856
            </label>
            <button type="button" className="btn" disabled={busy} onClick={() => createBatch(false)}>
              Queue batch
            </button>
            <button type="button" className="btn primary" disabled={busy} onClick={() => createBatch(true)}>
              <Play size={15} /> Create &amp; run batch
            </button>
          </div>

          <div className="table-wrap">
            <table className="mini-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Status</th>
                  <th>Processed</th>
                  <th>Requests</th>
                  <th>Verified / Cand / Reject / Fail</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {batches.map((b) => (
                  <tr key={b.id}>
                    <td>#{b.id}</td>
                    <td>{b.name}</td>
                    <td>{b.status}</td>
                    <td>{b.processed_count}/{b.batch_size}</td>
                    <td>{b.requests_made}/{b.max_requests}</td>
                    <td>
                      {b.verified_count} / {b.candidate_count} / {b.rejected_count} / {b.failed_count}
                    </td>
                    <td className="flex flex-wrap gap-1">
                      <button type="button" className="btn" onClick={() => loadBatchDetail(b.id)}>
                        Inspect
                      </button>
                      {["queued", "paused", "stopped_budget"].includes(b.status) && (
                        <button type="button" className="btn primary" disabled={busy} onClick={() => controlBatch(b.id, "start")}>
                          {b.status === "queued" ? "Start" : "Resume"}
                        </button>
                      )}
                      {b.status === "running" && (
                        <button type="button" className="btn" disabled={busy} onClick={() => controlBatch(b.id, "pause")}>
                          Pause
                        </button>
                      )}
                      {b.failed_count > 0 && (
                        <button type="button" className="btn" disabled={busy} onClick={() => controlBatch(b.id, "retry-failed")}>
                          Retry failed
                        </button>
                      )}
                      {b.status !== "completed" && b.status !== "cancelled" && (
                        <button type="button" className="btn" disabled={busy} onClick={() => controlBatch(b.id, "cancel")}>
                          Cancel
                        </button>
                      )}
                      <a className="btn" href={api + `discovery/batches/${b.id}/export?fmt=csv`} download>
                        CSV
                      </a>
                      <a className="btn" href={api + `discovery/batches/${b.id}/export?fmt=json`} download>
                        JSON
                      </a>
                    </td>
                  </tr>
                ))}
                {!batches.length && (
                  <tr>
                    <td colSpan={7}>No discovery batches yet.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          {selectedBatch && (
            <div className="fields mt-2">
              <strong>
                Batch #{selectedBatch.batch.id} Items ({selectedBatch.items.length})
                {selectedBatch.batch.stop_reason ? ` — ${selectedBatch.batch.stop_reason}` : ""}
              </strong>
              <div className="table-wrap">
                <table className="mini-table">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Company</th>
                      <th>Priority</th>
                      <th>Item Status</th>
                      <th>Web</th>
                      <th>Careers / ATS</th>
                      <th>Permissions</th>
                      <th>Reqs</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {selectedBatch.items.map((it) => (
                      <tr key={it.id}>
                        <td>{it.sequence_no}</td>
                        <td>
                          {it.company_name} (#{it.company_id})
                          {it.error_message && <div className="muted">{it.error_message}</div>}
                        </td>
                        <td>
                          {it.priority_tier} ({it.priority_score})
                        </td>
                        <td>{it.status}</td>
                        <td>{it.website_result || "—"}</td>
                        <td>
                          {it.career_pages_found} {it.ats_detected ? `(${it.ats_detected})` : ""}
                        </td>
                        <td>{it.permission_status || "—"}</td>
                        <td>{it.requests_used}</td>
                        <td className="flex flex-wrap gap-1">
                          {it.status === "pending" && (
                            <button
                              type="button"
                              className="btn"
                              disabled={busy}
                              onClick={() => actBatchItem(selectedBatch.batch.id, it.id, "skip")}
                            >
                              Skip
                            </button>
                          )}
                          {!it.reviewed && it.status !== "pending" && (
                            <button
                              type="button"
                              className="btn"
                              disabled={busy}
                              onClick={() => actBatchItem(selectedBatch.batch.id, it.id, "review")}
                            >
                              Mark reviewed
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {openTool === "duplicates" && (
        <div className="fields mt-3">
          <strong>Detected potential duplicate companies ({dupGroups.length})</strong>
          {dupGroups.map((g, idx) => (
            <div key={idx} className="panel record">
              <p>
                <strong>{g.reason}</strong> · {g.match_key}
              </p>
              <div className="flex flex-wrap gap-2 mt-1">
                {g.companies.map((c) => (
                  <span key={c.id} className="tag">
                    #{c.id} {c.name} ({c.website_status}, {c.priority_score})
                  </span>
                ))}
                {g.companies.length >= 2 && (
                  <button
                    type="button"
                    className="btn"
                    disabled={busy}
                    onClick={() => mergeDuplicate(g.companies[1].id, g.companies[0].id)}
                  >
                    Merge #{g.companies[1].id} into #{g.companies[0].id}
                  </button>
                )}
              </div>
            </div>
          ))}
          {!dupGroups.length && <p className="muted">No unresolved duplicate company groups detected.</p>}
        </div>
      )}

      {openTool === "permissions" && overview && (
        <div className="fields mt-3">
          <strong>
            Permission Review Queue ({overview.permission_review_queue_count} awaiting review)
          </strong>
          <p className="muted">
            robots.txt alone never grants reuse or commercial rights. Review discovered terms and licenses before enabling any source.
          </p>
          <div className="table-wrap">
            <table className="mini-table">
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Status</th>
                  <th>Robots</th>
                  <th>Evidence Quality</th>
                  <th>Policy URL / Warning</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {overview.permission_review_queue.map((q) => (
                  <tr key={q.source_id}>
                    <td>
                      #{q.source_id} {q.name} ({q.host})
                    </td>
                    <td>
                      {q.status} {q.revoked ? "(Revoked)" : ""}
                    </td>
                    <td>{q.robots_status}</td>
                    <td>{q.evidence_quality}</td>
                    <td>
                      {q.discovered_policy_url || "None"}
                      {q.terms_summary && <div className="muted">{q.terms_summary.slice(0, 140)}</div>}
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn"
                        disabled={busy}
                        onClick={() => discoverPermForSource(q.source_id)}
                      >
                        Discover terms
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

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
            <a className="btn" href={api + "companies/export?fmt=xlsx"} download>
              <Download size={15} /> Export XLSX
            </a>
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
