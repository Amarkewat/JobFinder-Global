"use client";
import { useEffect, useState } from "react";
import {
  ArrowUpRight,
  CheckCircle2,
  Database,
  Download,
  FileText,
  Mail,
  RefreshCw,
  RotateCcw,
  ShieldAlert,
  Upload,
} from "lucide-react";
import { request, title, uploadFile, type Page } from "@/lib/data";
import { api } from "./catalog";

type DatasetItem = {
  id: number;
  name: string;
  official_url: string;
  download_url?: string | null;
  dataset_format: string;
  country: string;
  geographic_coverage: string;
  industry_coverage: string;
  estimated_record_count?: number | null;
  includes_websites: boolean;
  dataset_role: string;
  license_name: string;
  commercial_reuse_conditions: string;
  attribution_requirements?: string | null;
  access_restrictions?: string | null;
  last_updated_source?: string | null;
  verification_status: string;
  import_eligibility: string;
  evidence_url?: string | null;
  manual_instructions?: string | null;
  notes?: string | null;
};

type AtsPlatform = {
  key: string;
  label: string;
  notes: string;
  platform_detected: boolean;
  board_id_verified: boolean;
  adapter_implemented: boolean;
  fixture_tests_passed: boolean;
  live_endpoint_validated: number;
  collection_authorized: number;
  publication_authorized: number;
};

type AcquisitionOverview = {
  datasets_total: number;
  datasets_with_websites: number;
  datasets_eligibility: Record<string, number>;
  metrics: {
    website_seeds_imported: number;
    companies_matched: number;
    newly_verified_websites: number;
    verified_career_pages: number;
    detected_ats_providers: string[];
    authorized_endpoints: number;
    pending_permission_requests: number;
    genuine_vacancies_collected: number;
    publication_eligible: number;
    rejected_records: number;
    external_requests: number;
    request_limit: number;
  };
  queue_counts: Record<string, number>;
  seed_jobs_total: number;
  pending_seed_matches: number;
  permission_requests_total: number;
  ats_catalog: AtsPlatform[];
  seed_target_fields: string[];
};

type SeedImportJob = {
  id: number;
  filename: string;
  file_format: string;
  status: string;
  dry_run: boolean;
  license_verified: boolean;
  total_rows: number;
  processed_rows: number;
  inserted_rows: number;
  matched_rows: number;
  possible_rows: number;
  conflicting_rows: number;
  error_rows: number;
  column_mapping_json?: string | null;
  created_at: string;
};

type SeedPreview = {
  columns: string[];
  suggested_mapping: Record<string, string>;
  sample_count: number;
  estimated_total_rows: number;
  missing_field_counts: Record<string, number>;
  match_summary: Record<string, number>;
  preview: {
    row_number: number;
    valid: boolean;
    normalized?: Record<string, unknown>;
    match?: { match_category: string; match_score: number; matched_company_id?: number | null; match_reason: string } | null;
    error?: string | null;
  }[];
};

type SeedMatchRow = {
  id: number;
  import_job_id: number;
  row_number: number;
  raw_company_name: string;
  raw_website?: string | null;
  raw_country: string;
  raw_state?: string | null;
  raw_city?: string | null;
  dataset_source_name?: string | null;
  license_name?: string | null;
  match_category: string;
  match_score: number;
  matched_company_id?: number | null;
  match_reason?: string | null;
  applied_action: string;
  review_status: string;
};

type QueueCompany = {
  id: number;
  name: string;
  state?: string | null;
  city?: string | null;
  industry: string;
  priority_score: number;
  priority_tier: string;
  website?: string | null;
  official_domain?: string | null;
  website_status: string;
};

type QueueResponse = Page<QueueCompany> & {
  bucket: string;
  counts: Record<string, number>;
};

type OnboardingSourceReport = {
  source_id: number;
  source_name: string;
  host: string;
  company_id?: number | null;
  company_name?: string | null;
  ats_provider?: string | null;
  eligible_for_collection: boolean;
  eligible_for_publication: boolean;
  passed_count: number;
  total_checks: number;
  checklist: { key: string; label: string; passed: boolean }[];
  missing_requirements: string[];
};

type PermissionTemplate = {
  key: "direct_employer_careers" | "ats_board_owner" | "open_dataset_clarification";
  label: string;
  subject: string;
  body: string;
};

type PermissionRequestRow = {
  id: number;
  company_id: number;
  source_id?: number | null;
  recipient_label: string;
  recipient_contact?: string | null;
  channel: string;
  template_key: string;
  subject: string;
  body_text: string;
  proposed_attribution: string;
  proposed_rpm: number;
  status: string;
  response_notes?: string | null;
  evidence_url?: string | null;
  created_at: string;
};

const QUEUE_BUCKETS: [string, string][] = [
  ["missing_website_seed", "Missing seed"],
  ["ready_for_verification", "Ready to verify"],
  ["awaiting_identity_review", "Identity review"],
  ["awaiting_permission_review", "Permission review"],
  ["website_verified", "Verified"],
  ["website_inactive", "Inactive"],
  ["website_rejected", "Rejected"],
  ["temporarily_unavailable", "Unavailable"],
];

export function AcquisitionPanel() {
  const [tab, setTab] = useState<"datasets" | "seeds" | "queues" | "matches" | "ats" | "requests">("datasets");
  const [overview, setOverview] = useState<AcquisitionOverview | null>(null);
  const [datasets, setDatasets] = useState<DatasetItem[]>([]);
  const [dsEligFilter, setDsEligFilter] = useState("");
  const [seedJobs, setSeedJobs] = useState<SeedImportJob[]>([]);
  const [activeSeedJob, setActiveSeedJob] = useState<SeedImportJob | null>(null);
  const [seedPreview, setSeedPreview] = useState<SeedPreview | null>(null);
  const [seedMapping, setSeedMapping] = useState<Record<string, string>>({});
  const [seedLicense, setSeedLicense] = useState("");
  const [seedLicenseVerified, setSeedLicenseVerified] = useState(false);
  const [seedDatasetId, setSeedDatasetId] = useState<string>("");
  const [queueBucket, setQueueBucket] = useState("missing_website_seed");
  const [queueData, setQueueData] = useState<QueueResponse | null>(null);
  const [seedFormCompanyId, setSeedFormCompanyId] = useState<number | null>(null);
  const [seedFormUrl, setSeedFormUrl] = useState("");
  const [seedFormEvidence, setSeedFormEvidence] = useState("");
  const [matches, setMatches] = useState<SeedMatchRow[]>([]);
  const [matchCatFilter, setMatchCatFilter] = useState("possible_match");
  const [onboardingRows, setOnboardingRows] = useState<OnboardingSourceReport[]>([]);
  const [templates, setTemplates] = useState<PermissionTemplate[]>([]);
  const [requests, setRequests] = useState<PermissionRequestRow[]>([]);
  const [reqCompanyId, setReqCompanyId] = useState("");
  const [reqTemplate, setReqTemplate] = useState<"direct_employer_careers" | "ats_board_owner" | "open_dataset_clarification">("direct_employer_careers");
  const [reqRecipient, setReqRecipient] = useState("Talent & Legal Team");
  const [reqContact, setReqContact] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [tick, setTick] = useState(0);

  function reloadAll(notice = "") {
    if (notice) setMsg(notice);
    setTick((t) => t + 1);
  }

  useEffect(() => {
    let active = true;
    Promise.all([
      request<AcquisitionOverview>(api + "acquisition/overview"),
      request<Page<DatasetItem>>(
        api + "acquisition/datasets?size=30" + (dsEligFilter ? "&eligibility=" + encodeURIComponent(dsEligFilter) : ""),
      ),
      request<Page<SeedImportJob>>(api + "acquisition/seeds/jobs?size=15"),
      request<QueueResponse>(api + "acquisition/queue?bucket=" + encodeURIComponent(queueBucket) + "&size=12"),
      request<Page<SeedMatchRow>>(
        api + "acquisition/seed-matches?size=20" + (matchCatFilter ? "&match_category=" + encodeURIComponent(matchCatFilter) : ""),
      ),
      request<Page<OnboardingSourceReport>>(api + "acquisition/onboarding/sources?size=100"),
      request<{ templates: PermissionTemplate[] }>(api + "acquisition/permission-requests/templates"),
      request<Page<PermissionRequestRow>>(api + "acquisition/permission-requests?size=50"),
    ])
      .then(([ov, ds, sj, qd, mt, ob, tp, pr]) => {
        if (!active) return;
        setOverview(ov);
        setDatasets(ds.items);
        setSeedJobs(sj.items);
        setQueueData(qd);
        setMatches(mt.items);
        setOnboardingRows(ob.items);
        setTemplates(tp.templates);
        setRequests(pr.items);
      })
      .catch((err) => {
        if (active) setMsg(err instanceof Error ? err.message : "Failed to load Data Acquisition data.");
      });
    return () => {
      active = false;
    };
  }, [tick, dsEligFilter, queueBucket, matchCatFilter]);

  async function refreshRegistry() {
    setBusy(true);
    try {
      const res = await request<{ total_seeded: number }>(api + "acquisition/datasets/seed-registry", {
        method: "POST",
        body: "{}",
      });
      reloadAll(`Refreshed ${res.total_seeded} registered dataset entries.`);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Registry refresh failed.");
    } finally {
      setBusy(false);
    }
  }

  async function probeDataset(id: number) {
    setBusy(true);
    try {
      const res = await request<DatasetItem>(api + `acquisition/datasets/${id}/probe`, { method: "POST", body: "{}" });
      reloadAll(`Probed dataset '${res.name}': ${res.verification_status}.`);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Probe failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSeedUpload(file: File | undefined) {
    if (!file) return;
    setBusy(true);
    setSeedLicenseVerified(false);
    setSeedLicense("");
    setSeedDatasetId("");
    setActiveSeedJob(null);
    setMsg("Streaming seed file & computing 100-row match preview…");
    try {
      const res = await uploadFile<{ job: SeedImportJob; preview: SeedPreview }>(api + "acquisition/seeds/upload", file);
      setActiveSeedJob(res.job);
      setSeedPreview(res.preview);
      setSeedMapping(res.preview.suggested_mapping || {});
      reloadAll(`Uploaded '${res.job.filename}' (${res.job.total_rows} rows estimated).`);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Seed upload failed.");
    } finally {
      setBusy(false);
    }
  }

  async function runSeedJob(dryRun: boolean) {
    if (!activeSeedJob) return;
    if (activeSeedJob.dry_run && activeSeedJob.status === "completed") {
      setMsg("This preview is complete. Upload the reviewed file again to start a live import.");
      return;
    }
    setBusy(true);
    try {
      await request(api + `acquisition/seeds/jobs/${activeSeedJob.id}/mapping`, {
        method: "PUT",
        body: JSON.stringify({ mapping: seedMapping }),
      });
      const updated = await request<SeedImportJob>(api + `acquisition/seeds/jobs/${activeSeedJob.id}/execute`, {
        method: "POST",
        body: JSON.stringify({
          dataset_source_id: seedDatasetId ? Number(seedDatasetId) : null,
          license_name: seedLicense.trim() || null,
          license_verified: seedLicenseVerified,
          dry_run: dryRun,
          max_rows: 500,
        }),
      });
      setActiveSeedJob(updated);
      reloadAll(`Seed batch #${updated.id} (${dryRun ? "dry run" : "live"}) completed: ${updated.processed_rows} processed.`);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Seed execution blocked or failed.");
    } finally {
      setBusy(false);
    }
  }

  async function rollbackSeedBatch(jobId: number) {
    setBusy(true);
    try {
      const res = await request<{ companies_reverted: number; candidates_removed: number }>(
        api + `acquisition/seeds/jobs/${jobId}/rollback`,
        { method: "POST", body: "{}" },
      );
      reloadAll(`Rolled back batch #${jobId}: ${res.candidates_removed} candidates, ${res.companies_reverted} new companies reverted.`);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Rollback failed.");
    } finally {
      setBusy(false);
    }
  }

  async function submitManualSeed(companyId: number) {
    if (!seedFormUrl.trim() || seedFormEvidence.trim().length < 4) {
      setMsg("Provide valid HTTPS candidate URL and evidence note (>= 4 chars).");
      return;
    }
    setBusy(true);
    try {
      const res = await request<{ candidate_url: string }>(api + `acquisition/companies/${companyId}/manual-seed`, {
        method: "POST",
        body: JSON.stringify({ candidate_url: seedFormUrl.trim(), evidence_source: seedFormEvidence.trim() }),
      });
      setSeedFormCompanyId(null);
      setSeedFormUrl("");
      setSeedFormEvidence("");
      reloadAll(`Attached manual candidate ${res.candidate_url} to company #${companyId}.`);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Manual seed attachment failed.");
    } finally {
      setBusy(false);
    }
  }

  async function launchCandidateVerificationBatch() {
    setBusy(true);
    try {
      const b = await request<{ id: number; status: string }>(api + "discovery/batches", {
        method: "POST",
        body: JSON.stringify({
          name: "Phase 3.1D Candidate Verification Batch",
          batch_size: 50,
          max_requests: 200,
          max_duration_seconds: 1800,
          use_wikidata: false,
          require_candidate: true,
          discover_careers: true,
          discover_permissions: true,
          run_immediately: false,
        }),
      });
      reloadAll(`Queued candidate-only verification batch #${b.id} (${b.status}). Review or start in Admin → Companies.`);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Could not queue verification batch.");
    } finally {
      setBusy(false);
    }
  }

  async function resolveMatch(matchId: number, action: "approve" | "reject") {
    setBusy(true);
    try {
      await request(api + `acquisition/seed-matches/${matchId}/decision`, {
        method: "POST",
        body: JSON.stringify({ action }),
      });
      reloadAll(`Seed match #${matchId} marked ${action}d.`);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Match action failed.");
    } finally {
      setBusy(false);
    }
  }

  async function createOutreachDraft() {
    const cid = Number(reqCompanyId);
    if (!cid || cid <= 0) {
      setMsg("Enter a positive numeric Company ID.");
      return;
    }
    setBusy(true);
    try {
      const created = await request<PermissionRequestRow>(api + "acquisition/permission-requests", {
        method: "POST",
        body: JSON.stringify({
          company_id: cid,
          template_key: reqTemplate,
          recipient_label: reqRecipient.trim() || "Recruitment Team",
          recipient_contact: reqContact.trim() || null,
          channel: "email",
          proposed_rpm: 10,
        }),
      });
      reloadAll(`Saved draft permission request #${created.id} locally (no automatic email sent).`);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Failed to save draft.");
    } finally {
      setBusy(false);
    }
  }

  async function updateOutreachStatus(reqId: number, status: string) {
    setBusy(true);
    try {
      const evidence = status === "granted" ? window.prompt("Enter the HTTPS reference for the written grant.") : null;
      if (status === "granted" && !evidence) return;
      await request(api + `acquisition/permission-requests/${reqId}/status`, {
        method: "POST",
        body: JSON.stringify({ status, evidence_url: evidence }),
      });
      reloadAll(`Permission request #${reqId} updated -> ${status}.`);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Status update failed.");
    } finally {
      setBusy(false);
    }
  }

  const metrics = overview?.metrics;
  return (
    <div className="fields mt-4">
      {msg && (
        <p className="notice" role="status">
          {msg}
        </p>
      )}

      {overview && (
        <div className="panel record">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <strong>Data Acquisition Metrics &amp; Seed Pipeline</strong>
            <div className="flex flex-wrap gap-2">
              <button type="button" className="btn" disabled={busy} onClick={() => reloadAll()}>
                <RefreshCw size={15} /> Refresh
              </button>
              <button type="button" className="btn" disabled={busy} onClick={refreshRegistry}>
                <Database size={15} /> Sync datasets
              </button>
            </div>
          </div>
          <div className="flex flex-wrap gap-2 mt-3">
            <span className="tag">Datasets: {overview.datasets_total}</span>
            <span className="tag">With websites: {overview.datasets_with_websites}</span>
            <span className="tag">Missing seed: {overview.queue_counts.missing_website_seed ?? 0}</span>
            <span className="tag">Identity review: {overview.queue_counts.awaiting_identity_review ?? 0}</span>
            <span className="tag">Ready to verify: {overview.queue_counts.ready_for_verification ?? 0}</span>
            <span className="tag">Verified web: {overview.queue_counts.website_verified ?? 0}</span>
            <span className="tag">Pending matches: {overview.pending_seed_matches}</span>
          </div>
          {metrics && (
            <section className="mt-3" aria-label="Acquisition results">
              <div className="flex flex-wrap gap-2">
                <span className="tag">Website seeds imported {metrics.website_seeds_imported}</span>
                <span className="tag">Companies matched {metrics.companies_matched}</span>
                <span className="tag">Newly verified websites {metrics.newly_verified_websites}</span>
                <span className="tag">Verified career pages {metrics.verified_career_pages}</span>
                <span className="tag">ATS providers detected {metrics.detected_ats_providers.length}</span>
                <span className="tag">Authorized endpoints {metrics.authorized_endpoints}</span>
                <span className="tag">Pending permission requests {metrics.pending_permission_requests}</span>
                <span className="tag">Vacancies collected from seeded employers {metrics.genuine_vacancies_collected}</span>
                <span className="tag">Eligible to publish {metrics.publication_eligible}</span>
                <span className="tag">Rejected vacancies {metrics.rejected_records}</span>
                {metrics.request_limit > 0 && (
                  <span className="tag">Latest batch requests {metrics.external_requests} / {metrics.request_limit}</span>
                )}
              </div>
              {metrics.detected_ats_providers.length > 0 && (
                <p className="muted mt-2">
                  Detected {metrics.detected_ats_providers.map((key) => key === "sap_successfactors" ? "SAP SuccessFactors" : title(key)).join(", ")}. Each endpoint requires separate permission.
                </p>
              )}
            </section>
          )}
        </div>
      )}

      <div className="control-bar" role="tablist" aria-label="Data acquisition sections">
        {(
          [
            ["datasets", "Dataset Registry"],
            ["seeds", "Website Seed Import"],
            ["queues", "Input Queues & Missing"],
            ["matches", "Seed Matching Review"],
            ["ats", "ATS Matrix & Onboarding"],
            ["requests", "Permission Templates"],
          ] as const
        ).map(([k, lbl]) => (
          <button
            key={k}
            type="button"
            className={"btn " + (tab === k ? "primary" : "")}
            onClick={() => setTab(k)}
          >
            {lbl}
          </button>
        ))}
      </div>

      {tab === "datasets" && (
        <div className="panel record">
          <div className="control-bar">
            <strong>Researched Company Dataset Sources &amp; Licenses</strong>
            <select
              className="field"
              aria-label="Filter dataset eligibility"
              value={dsEligFilter}
              onChange={(e) => setDsEligFilter(e.target.value)}
            >
              <option value="">All eligibility</option>
              <option value="eligible">Eligible</option>
              <option value="manual_download">Manual download</option>
              <option value="enrichment_only">Enrichment only</option>
              <option value="ineligible">Ineligible</option>
            </select>
          </div>
          <div className="table-wrap mt-3">
            <table className="mini-table">
              <thead>
                <tr>
                  <th>Dataset</th>
                  <th>Websites?</th>
                  <th>Role</th>
                  <th>License</th>
                  <th>Status</th>
                  <th>Eligibility</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {datasets.map((d) => (
                  <tr key={d.id}>
                    <td>
                      <a className="action" href={d.official_url} rel="noreferrer" target="_blank">
                        {d.name} <ArrowUpRight size={13} />
                      </a>
                      {d.access_restrictions && <div className="muted">{d.access_restrictions}</div>}
                      {d.manual_instructions && <div className="muted">Guide: {d.manual_instructions}</div>}
                    </td>
                    <td>{d.includes_websites ? "Yes" : "No"}</td>
                    <td>{title(d.dataset_role)}</td>
                    <td>{d.license_name}</td>
                    <td>{title(d.verification_status)}</td>
                    <td>{title(d.import_eligibility)}</td>
                    <td>
                      <button type="button" className="btn" disabled={busy} onClick={() => probeDataset(d.id)}>
                        Probe check
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "seeds" && (
        <div className="panel record min-w-0" style={{ gridTemplateColumns: "minmax(0, 1fr)" }}>
          <strong>Company website seed import</strong>
          <p className="muted">Import only permitted employer facts. Website links start as unverified candidates.</p>
          <div className="control-bar mt-3">
            <label className="btn relative overflow-hidden">
              <Upload size={15} /> Upload CSV, XLSX or JSON
              <input
                type="file"
                accept=".csv,.xlsx,.xlsm,.json,.jsonl"
                className="sr-only"
                onChange={(e) => void handleSeedUpload(e.target.files?.[0])}
              />
            </label>
            <input
              className="field"
              aria-label="License name for batch"
              placeholder="License (e.g. CC0 1.0 or GODL-India)"
              value={seedLicense}
              onChange={(e) => setSeedLicense(e.target.value)}
            />
            <select
              className="field"
              aria-label="Linked dataset source"
              value={seedDatasetId}
              onChange={(e) => setSeedDatasetId(e.target.value)}
            >
              <option value="">Operator custom seed file</option>
              {datasets.map((d) => (
                <option key={d.id} value={String(d.id)}>
                  #{d.id} {d.name}
                </option>
              ))}
            </select>
            <label className="check">
              <input
                type="checkbox"
                checked={seedLicenseVerified}
                onChange={(e) => setSeedLicenseVerified(e.target.checked)}
              />
              License &amp; terms confirmed
            </label>
          </div>

          {activeSeedJob && seedPreview && (
            <div className="mt-4">
              <p>
                <strong>Seed Batch #{activeSeedJob.id}</strong> ({activeSeedJob.filename}, {seedPreview.estimated_total_rows} rows) ·
                Matches previewed: Exact {seedPreview.match_summary.exact_match}, Strong {seedPreview.match_summary.strong_match},
                Possible {seedPreview.match_summary.possible_match}, Conflicting {seedPreview.match_summary.conflicting_match},
                New {seedPreview.match_summary.new_company}, Invalid {seedPreview.match_summary.rejected}
              </p>
              <div className="control-bar mt-2">
                {(overview?.seed_target_fields || Object.keys(seedMapping)).slice(0, 8).map((target) => (
                  <label key={target} className="muted">
                    {target}
                    <select
                      className="field"
                      value={seedMapping[target] || ""}
                      onChange={(e) => setSeedMapping((prev) => ({ ...prev, [target]: e.target.value }))}
                    >
                      <option value="">(unmapped)</option>
                      {seedPreview.columns.map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                  </label>
                ))}
              </div>
              <div className="flex flex-wrap gap-2 mt-3">
                <button type="button" className="btn" disabled={busy} onClick={() => void runSeedJob(true)}>
                  Dry run validation
                </button>
                <button type="button" className="btn primary" disabled={busy} onClick={() => void runSeedJob(false)}>
                  Execute seed import (max 500)
                </button>
              </div>
            </div>
          )}

          <div className="table-wrap mt-4">
            <table className="mini-table">
              <thead>
                <tr>
                  <th>Batch</th>
                  <th>Status</th>
                  <th>Rows</th>
                  <th>Matched / Inserted</th>
                  <th>Ambiguous</th>
                  <th>Reports &amp; Rollback</th>
                </tr>
              </thead>
              <tbody>
                {seedJobs.map((j) => (
                  <tr key={j.id}>
                    <td>#{j.id} {j.filename}</td>
                    <td>{title(j.status)}{j.dry_run ? " (dry)" : ""}</td>
                    <td>{j.processed_rows}/{j.total_rows}</td>
                    <td>{j.matched_rows} matched · {j.inserted_rows} new · {j.error_rows} err</td>
                    <td>{j.possible_rows} possible · {j.conflicting_rows} conflict</td>
                    <td>
                      <div className="flex flex-wrap gap-2">
                        <a className="btn" href={api + `acquisition/seeds/jobs/${j.id}/export?fmt=csv`} download>
                          <Download size={14} /> CSV
                        </a>
                        <a className="btn" href={api + `acquisition/seeds/jobs/${j.id}/export?fmt=json`} download>
                          JSON
                        </a>
                        {j.status !== "rolled_back" && !j.dry_run && (
                          <button type="button" className="btn" disabled={busy} onClick={() => void rollbackSeedBatch(j.id)}>
                            <RotateCcw size={14} /> Rollback
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "queues" && queueData && (
        <div className="panel record">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <strong>Website Discovery Input Queues</strong>
            <button type="button" className="btn primary" disabled={busy} onClick={launchCandidateVerificationBatch}>
              Queue Candidate Verification (&le;50 / 200 reqs)
            </button>
          </div>
          <div className="control-bar mt-3">
            {QUEUE_BUCKETS.map(([k, lbl]) => (
              <button
                key={k}
                type="button"
                className={"btn " + (queueBucket === k ? "primary" : "")}
                onClick={() => setQueueBucket(k)}
              >
                {lbl} ({queueData.counts[k] ?? 0})
              </button>
            ))}
          </div>
          <div className="table-wrap mt-3">
            <table className="mini-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Company</th>
                  <th>Tier / Score</th>
                  <th>Location</th>
                  <th>Website</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {queueData.items.map((c) => (
                  <tr key={c.id}>
                    <td>#{c.id}</td>
                    <td>{c.name}</td>
                    <td>{c.priority_tier} · {c.priority_score}</td>
                    <td>{[c.city, c.state].filter(Boolean).join(", ") || "—"}</td>
                    <td>{c.website || c.website_status}</td>
                    <td>
                      <button
                        type="button"
                        className="btn"
                        onClick={() => {
                          setSeedFormCompanyId(seedFormCompanyId === c.id ? null : c.id);
                          setSeedFormUrl(c.website || "https://");
                          setSeedFormEvidence("Official corporate portal submission");
                        }}
                      >
                        Attach website seed
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {seedFormCompanyId !== null && (
            <div className="control-bar mt-3">
              <span>Attach manual seed for Company #{seedFormCompanyId}:</span>
              <input
                className="field"
                aria-label="Manual candidate HTTPS URL"
                placeholder="https://example.com/"
                value={seedFormUrl}
                onChange={(e) => setSeedFormUrl(e.target.value)}
              />
              <input
                className="field"
                aria-label="Manual seed evidence"
                placeholder="Evidence (e.g., official RoC filing or corporate site)"
                value={seedFormEvidence}
                onChange={(e) => setSeedFormEvidence(e.target.value)}
              />
              <button type="button" className="btn primary" disabled={busy} onClick={() => void submitManualSeed(seedFormCompanyId)}>
                Save candidate
              </button>
            </div>
          )}
        </div>
      )}

      {tab === "matches" && (
        <div className="panel record">
          <div className="control-bar">
            <strong>Intelligent Seed Match &amp; Ambiguous Identity Review</strong>
            <select
              className="field"
              aria-label="Filter match category"
              value={matchCatFilter}
              onChange={(e) => setMatchCatFilter(e.target.value)}
            >
              <option value="possible_match">Possible match</option>
              <option value="conflicting_match">Conflicting match</option>
              <option value="exact_match">Exact match</option>
              <option value="strong_match">Strong match</option>
              <option value="new_company">New company</option>
              <option value="rejected">Rejected</option>
              <option value="">All rows</option>
            </select>
          </div>
          <div className="table-wrap mt-3">
            <table className="mini-table">
              <thead>
                <tr>
                  <th>Seed Company</th>
                  <th>Candidate URL</th>
                  <th>Category</th>
                  <th>Matched ID</th>
                  <th>Status</th>
                  <th>Review</th>
                </tr>
              </thead>
              <tbody>
                {matches.map((m) => (
                  <tr key={m.id}>
                    <td>{m.raw_company_name}</td>
                    <td>{m.raw_website || "—"}</td>
                    <td>{title(m.match_category)} ({m.match_score})</td>
                    <td>{m.matched_company_id ? `#${m.matched_company_id}` : "New"}</td>
                    <td>
                      {title(m.review_status)}
                      {m.match_reason && <div className="muted">{m.match_reason}</div>}
                    </td>
                    <td>
                      {m.review_status === "pending" && m.matched_company_id && (
                        <div className="flex flex-wrap gap-2">
                          <button type="button" className="btn primary" disabled={busy} onClick={() => void resolveMatch(m.id, "approve")}>
                            Approve match
                          </button>
                          <button type="button" className="btn" disabled={busy} onClick={() => void resolveMatch(m.id, "reject")}>
                            Reject
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "ats" && overview && (
        <div className="fields">
          <div className="panel record">
            <strong>21-Platform ATS Integration &amp; Authorization Matrix</strong>
            <div className="table-wrap mt-3">
              <table className="mini-table">
                <thead>
                  <tr>
                    <th>Platform</th>
                    <th>Detection supported</th>
                    <th>Board ID parsing</th>
                    <th>Adapter</th>
                    <th>Fixtures</th>
                    <th>Verified endpoints</th>
                    <th>Collect Auth</th>
                    <th>Publish Auth</th>
                    <th>Notes</th>
                  </tr>
                </thead>
                <tbody>
                  {overview.ats_catalog.map((p) => (
                    <tr key={p.key}>
                      <td>{p.label}</td>
                      <td>{p.platform_detected ? "Yes" : "No"}</td>
                      <td>{p.board_id_verified ? "Yes" : "No"}</td>
                      <td>{p.adapter_implemented ? "Yes" : "No"}</td>
                      <td>{p.fixture_tests_passed ? "Passed" : "N/A"}</td>
                      <td>{p.live_endpoint_validated}</td>
                      <td>{p.collection_authorized}</td>
                      <td>{p.publication_authorized}</td>
                      <td className="muted">{p.notes}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="panel record">
            <strong>14-Point Fail-Closed Source Onboarding Checklist</strong>
            <div className="table-wrap mt-3">
              <table className="mini-table">
                <thead>
                  <tr>
                    <th>Source</th>
                    <th>Employer</th>
                    <th>Checks</th>
                    <th>Collection</th>
                    <th>Publication</th>
                    <th>Missing Gates</th>
                  </tr>
                </thead>
                <tbody>
                  {onboardingRows.map((o) => (
                    <tr key={o.source_id}>
                      <td>#{o.source_id} {o.source_name}</td>
                      <td>{o.company_name || "Unmatched"}</td>
                      <td>{o.passed_count}/{o.total_checks}</td>
                      <td>
                        <span className="tag">
                          {o.eligible_for_collection ? <CheckCircle2 size={13} /> : <ShieldAlert size={13} />}
                          {o.eligible_for_collection ? "Ready" : "Blocked"}
                        </span>
                      </td>
                      <td>{o.eligible_for_publication ? "Ready" : "Blocked"}</td>
                      <td className="muted">{o.missing_requirements.slice(0, 4).join(", ") || "All clear"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === "requests" && (
        <div className="panel record">
          <strong>Reusable Employer Permission Request Templates (Manual Outreach Only — Zero Auto-Send)</strong>
          <div className="control-bar mt-3">
            <input
              className="field"
              aria-label="Target company ID"
              placeholder="Company ID"
              value={reqCompanyId}
              onChange={(e) => setReqCompanyId(e.target.value)}
            />
            <select
              className="field"
              aria-label="Permission template"
              value={reqTemplate}
              onChange={(e) =>
                setReqTemplate(
                  e.target.value as "direct_employer_careers" | "ats_board_owner" | "open_dataset_clarification",
                )
              }
            >
              {templates.map((t) => (
                <option key={t.key} value={t.key}>
                  {t.label}
                </option>
              ))}
            </select>
            <input
              className="field"
              aria-label="Recipient label"
              placeholder="Recipient team"
              value={reqRecipient}
              onChange={(e) => setReqRecipient(e.target.value)}
            />
            <input
              className="field"
              aria-label="Recipient contact"
              placeholder="Contact email/URL (optional)"
              value={reqContact}
              onChange={(e) => setReqContact(e.target.value)}
            />
            <button type="button" className="btn primary" disabled={busy} onClick={() => void createOutreachDraft()}>
              <Mail size={15} /> Save Draft
            </button>
          </div>
          {requests.map((r) => (
            <article key={r.id} className="panel record mt-3">
              <div className="flex flex-wrap justify-between gap-2">
                <strong>
                  #{r.id} Co #{r.company_id} · {r.subject}
                </strong>
                <span className="tag">{title(r.status)}</span>
              </div>
              <pre className="muted mt-2 whitespace-pre-wrap break-words text-xs">{r.body_text}</pre>
              <div className="flex flex-wrap gap-2 mt-2">
                <button type="button" className="btn" disabled={busy} onClick={() => void updateOutreachStatus(r.id, "ready_for_operator_send")}>
                  <FileText size={14} /> Mark ready to send
                </button>
                <button type="button" className="btn" disabled={busy} onClick={() => void updateOutreachStatus(r.id, "sent_manually")}>
                  Log sent manually
                </button>
                <button type="button" className="btn primary" disabled={busy} onClick={() => void updateOutreachStatus(r.id, "granted")}>
                  Log written grant
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
