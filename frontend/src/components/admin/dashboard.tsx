"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowUpRight, Bot, Building2, CopyCheck, Download, Globe2, Plus, RefreshCw, ScanLine } from "lucide-react";
import { request, title, type Page } from "@/lib/data";
import { ControlCenter, ReviewTools } from "./control-center";
import { AutomationPanel } from "./automation-panel";
import { actions, api, modules, states, type Module, type QualitySummary, type Row, type Value } from "./catalog";
import { CompaniesToolsPanel } from "./companies-panel";
import { DuplicatesPanel } from "./duplicates-panel";
import { Editor } from "./editor";
import { SmartScannerPanel } from "./scanner-panel";
import { SourcesToolbar } from "./sources-controls";

function display(value: Value): string {
  if (value && typeof value === "object") return JSON.stringify(value);
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}T\d\d:/.test(value))
    return value.slice(0, 16).replace("T", " ") + " UTC";
  return value == null ? "—" : String(value);
}

function Properties({ row }: { row: Row }) {
  return (
    <dl className="properties">
      {Object.entries(row)
        .filter(([, value]) => value === null || typeof value !== "object")
        .map(([key, value]) => (
          <div key={key}>
            <dt>{title(key)}</dt>
            <dd>
              {typeof value === "string" &&
              /^https:\/\//.test(value) &&
              ["url", "apply_url", "website", "evidence_url", "source_url"].includes(key) ? (
                <a className="action" href={value} rel="noreferrer" target="_blank">
                  {value} <ArrowUpRight size={15} />
                </a>
              ) : (
                display(value)
              )}
            </dd>
          </div>
        ))}
    </dl>
  );
}

function Overview({ data }: { data: Row }) {
  const extraMetrics = [
    { slug: "jobs", name: "Live openings", icon: Globe2, stat: "published" },
    { slug: "verification", name: "Quarantined jobs", icon: Building2, stat: "quarantined" },
    { slug: "verification", name: "Rejected jobs", icon: Building2, stat: "rejected" },
    { slug: "companies", name: "Discovered companies", icon: Building2, stat: "discovered_companies" },
    { slug: "companies", name: "Verified companies", icon: Building2, stat: "verified_companies" },
    { slug: "companies", name: "Quarantined companies", icon: Building2, stat: "quarantined_companies" },
    { slug: "career-sites", name: "Scan jobs", icon: ScanLine, stat: "scan_jobs" },
    { slug: "career-sites", name: "Extracted preview", icon: ScanLine, stat: "extracted_jobs" },
    { slug: "duplicates", name: "Duplicate groups", icon: CopyCheck, stat: "duplicates_tracked" },
    { slug: "automation", name: "Automation", icon: Bot, stat: "automation_enabled" },
  ];
  return (
    <div className="metrics">
      {[...modules.filter((m) => m.stat && m.stat !== "duplicates_tracked"), ...extraMetrics].map((m) => (
        <Link className="panel metric" key={m.stat + m.name} href={"/admin" + (m.slug ? "/" + m.slug : "")}>
          <m.icon size={22} />
          <strong>{display(data[m.stat!])}</strong>
          <span>{m.stat === "career_sites" ? "Career sites" : m.name}</span>
        </Link>
      ))}
    </div>
  );
}

type Entry = Row | { job: Row; queued_at: string };
type Change = (url: string, method: "POST" | "DELETE", question?: string, body?: unknown) => void;

function RecordView({
  mod,
  entry,
  edit,
  change,
  saving,
  onActionResult,
}: {
  mod: Module;
  entry: Entry;
  edit: (row: Row) => void;
  change: Change;
  saving: boolean;
  onActionResult: (msg: string) => void;
}) {
  const [policy, setPolicy] = useState<Row>();
  const [actionInfo, setActionInfo] = useState<string>("");
  const row = ("job" in entry ? entry.job : entry) as Row;
  const rawQuality = (row as Record<string, unknown>).quality;
  const quality = rawQuality && typeof rawQuality === "object" ? (rawQuality as QualitySummary) : undefined;
  const slug = mod.slug;
  const isJob = ["jobs", "verification", "publishing-queue"].includes(slug);
  const deletable = (mod.add && !mod.immutable && slug !== "jobs") || slug === "messages";
  const heading = String(
    row.name ||
      row.title ||
      row.host ||
      row.email ||
      row.url ||
      (row.source_id ? "Source #" + row.source_id : "Record"),
  );
  const label = String(
    (isJob && row.state) ||
      row.result ||
      (row.status ? String(row.status) : "") ||
      (row.enabled !== undefined ? (row.enabled ? "Enabled" : "Disabled") : ""),
  );
  const path = api + slug + "/" + row.id;

  async function check() {
    try {
      setPolicy(await request<Row>(path + "/policy"));
    } catch {
      setPolicy({ status: "Could not load policy" });
    }
  }

  async function verifyWebsite() {
    setActionInfo("Verifying official website…");
    try {
      const res = await request<{ website_status: string; confidence: number; evidence: string }>(
        api + `companies/${row.id}/verify-website`,
        { method: "POST", body: JSON.stringify({ use_wikidata: !row.website }) },
      );
      setActionInfo(`Website: ${res.website_status} (${res.confidence}) — ${res.evidence}`);
      onActionResult(`Checked company #${row.id}: ${res.website_status}`);
    } catch (err) {
      setActionInfo(err instanceof Error ? err.message : "Verification failed.");
    }
  }

  async function discoverCareers() {
    setActionInfo("Discovering and verifying career pages…");
    try {
      const res = await request<{ discovered: number }>(
        api + `companies/${row.id}/discover-careers`,
        { method: "POST", body: JSON.stringify({ save: true, max_candidates: 10 }) },
      );
      setActionInfo(`Discovered and saved ${res.discovered} career page(s).`);
      onActionResult(`Discovered ${res.discovered} career page(s) for company #${row.id}.`);
    } catch (err) {
      setActionInfo(err instanceof Error ? err.message : "Career discovery failed.");
    }
  }

  async function validateSource() {
    setActionInfo("Validating source domain, robots.txt & availability…");
    try {
      const res = await request<{ availability_status: string; notes: string }>(
        api + `sources/${row.id}/validate`,
        { method: "POST", body: "{}" },
      );
      setActionInfo(`Validation: ${res.availability_status} — ${res.notes}`);
      onActionResult(`Validated source #${row.id}: ${res.availability_status}`);
    } catch (err) {
      setActionInfo(err instanceof Error ? err.message : "Validation failed.");
    }
  }

  async function blockSourceHost() {
    const reason = prompt(`Block domain ${row.host} and all subdomains? Enter reason:`, "Operator blocked from sources");
    if (!reason || reason.trim().length < 3) return;
    change(api + "blocks", "POST", undefined, { host: row.host, reason: reason.trim() });
  }

  return (
    <article className="panel record">
      <div className="flex flex-wrap justify-between gap-2 items-start">
        <h3>
          {heading} <small className="muted">#{row.id}</small>
        </h3>
        <div className="flex flex-wrap gap-1">
          {row.company_status && <span className="tag">{title(String(row.company_status))}</span>}
          {row.website_status && row.website_status !== "unknown" && (
            <span className="tag">Web: {title(String(row.website_status))}</span>
          )}
          {row.category_group && <span className="tag">{title(String(row.category_group))}</span>}
          {label && <span className="tag">{title(String(label))}</span>}
        </div>
      </div>

      {entry.queued_at && <p>Queued {display(entry.queued_at)}</p>}
      {slug === "companies" && (
        <>
          <p>
            {title(String(row.sector))} · {display(row.country)}
            {row.state ? ` · ${row.state}` : ""}
            {row.city ? ` · ${row.city}` : ""} · {title(String(row.industry || "other"))}
            {row.official_domain ? ` · ${row.official_domain}` : ""}
          </p>
          {row.quarantine_reason && <p className="notice">Quarantined: {display(row.quarantine_reason)}</p>}
        </>
      )}
      {slug === "sources" && (
        <>
          <p>
            {title(String(row.kind))} · {display(row.host)} · Method: {title(String(row.permitted_method || "manual_only"))} ·
            Availability: {title(String(row.availability_status || "unchecked"))} · Priority {display(row.priority ?? 50)}
          </p>
          {(row.status === "restricted" || row.status === "blocked" || !row.enabled) && (
            <p className="muted">
              Permission warning: {row.status === "restricted" || row.status === "blocked"
                ? `Source is ${String(row.status)} (automation forbidden).`
                : "Source is disabled; confirm non-robots permission before enabling."}
            </p>
          )}
        </>
      )}
      {isJob && row.state && (
        <>
          <p>
            {quality?.company_name ? `${quality.company_name} (#${row.company_id})` : `Company #${row.company_id}`} ·{" "}
            {quality?.source_name ? `${quality.source_name} (#${row.source_id})` : `Source #${row.source_id}`} ·{" "}
            {display(row.location)} · {display(row.country)}
            {row.remote_scope ? ` · Remote: ${title(String(row.remote_scope))}` : ""}
            {row.eligibility_countries ? ` · Eligible: ${row.eligibility_countries}` : ""}
            {row.requisition_id ? ` · Req ${row.requisition_id}` : ""}
          </p>
          {quality && (
            <div className="flex flex-wrap gap-1">
              <span className="tag">
                {quality.publication_eligible
                  ? "Automated checks clear"
                  : `Automated blockers: ${quality.blockers?.length ?? 0}`}
              </span>
              {quality.missing_employer_evidence && <span className="tag">Missing employer evidence</span>}
              {quality.missing_permission && <span className="tag">Missing permission</span>}
              {quality.unknown_location && <span className="tag">Unknown location</span>}
              {quality.invalid_qualification && <span className="tag">Invalid qualification</span>}
              {quality.source_evidence_quality && (
                <span className="tag">Evidence: {title(quality.source_evidence_quality)}</span>
              )}
            </div>
          )}
          {quality?.source_permission_warning && (
            <p className="notice">Source permission warning: {quality.source_permission_warning}</p>
          )}
          {row.quarantine_reason && <p className="notice">Quarantine reason: {display(row.quarantine_reason)}</p>}
          {(row.rejection_code || row.rejection_reason) && (
            <p className="notice">
              Rejection ({display(row.rejection_code || "REJECTED")}): {display(row.rejection_reason || "Rejected")}
            </p>
          )}
        </>
      )}
      {slug === "permissions" && (
        <>
          <p>
            Quality: {title(String(row.evidence_quality || "unverified"))} · Collection{" "}
            {display(row.collection_allowed)} · Storage {display(row.storage_allowed)} · Reuse{" "}
            {display(row.reuse_allowed)} · Republication {display(row.republication_allowed)} · Commercial{" "}
            {display(row.commercial_reuse_allowed)} · Robots {String(row.robots_status || "unchecked")} · Expires{" "}
            {display(row.expires_on)}
          </p>
          {(row.revoked_at || row.evidence_quality === "robots_only" || !row.commercial_reuse_allowed) && (
            <p className="notice">
              {row.revoked_at
                ? `Permission revoked (${display(row.revoked_at)}): ${display(row.revocation_reason)}`
                : row.evidence_quality === "robots_only"
                  ? "Warning: robots.txt alone does not authorize republication or commercial reuse."
                  : "Note: Commercial reuse is not authorized under this grant."}
            </p>
          )}
        </>
      )}
      {slug === "blocks" && <p>{display(row.reason)}</p>}
      {slug === "scans" && (
        <p>
          {display(row.found)} found · Extracted {display(row.extracted_count ?? 0)} · Dupes{" "}
          {display(row.duplicates_count ?? 0)} · Saved {display(row.saved_count ?? 0)} · {display(row.created_at)}
        </p>
      )}
      {actionInfo && <p className="notice">{actionInfo}</p>}

      <details>
        <summary>View details</summary>
        <Properties row={row} />
      </details>
      {policy && <Properties row={policy} />}
      {(isJob || slug === "companies" || slug === "website-review") && (
        <ReviewTools row={row} company={slug === "companies" || slug === "website-review"}
          queue={slug === "website-review"} onChange={onActionResult} />
      )}

      <div className="flex items-center gap-2 flex-wrap">
        {isJob && row.state &&
          actions[String(row.state)]?.map((action, i) => (
            <button
              key={action}
              disabled={saving}
              className={"btn " + (i === 0 ? "primary" : "")}
              onClick={() => {
                if (action === "quarantine" || action === "reject") {
                  const reason = prompt(`Enter reason to ${action} this vacancy:`, `Operator ${action}`);
                  if (reason === null) return;
                  change(api + "jobs/" + row.id + "/" + action, "POST", undefined, reason.trim() ? { reason: reason.trim() } : {});
                  return;
                }
                change(
                  api + "jobs/" + row.id + "/" + action,
                  "POST",
                  action === "enqueue"
                    ? undefined
                    : action === "verify"
                      ? "Have you verified this role, the application URL and permission to publish?"
                      : title(action) + " this vacancy?",
                );
              }}
            >
              {action === "enqueue" ? "Add to queue" : title(action)}
            </button>
          ))}
        {slug === "companies" && (
          <>
            <button type="button" className="btn" disabled={saving} onClick={verifyWebsite}>
              Verify website
            </button>
            <button type="button" className="btn" disabled={saving} onClick={discoverCareers}>
              Discover careers
            </button>
            {row.company_status !== "quarantined" ? (
              <button
                type="button"
                className="btn"
                disabled={saving}
                onClick={() => {
                  const reason = prompt("Reason to quarantine this company?", "Unverified or synthetic company record");
                  if (reason && reason.trim().length >= 3) {
                    change(api + `companies/${row.id}/quarantine`, "POST", undefined, { reason: reason.trim() });
                  }
                }}
              >
                Quarantine company
              </button>
            ) : (
              <button
                type="button"
                className="btn"
                disabled={saving}
                onClick={() => {
                  const reason = prompt("Reason to restore this company?", "Identity confirmed by operator");
                  if (reason && reason.trim().length >= 3) {
                    change(api + `companies/${row.id}/restore`, "POST", undefined, { reason: reason.trim() });
                  }
                }}
              >
                Restore company
              </button>
            )}
          </>
        )}
        {slug === "permissions" && (
          <>
            {!row.revoked_at ? (
              <button
                type="button"
                className="btn"
                disabled={saving}
                onClick={() => {
                  const reason = prompt("Reason to revoke this source permission?", "Insufficient licensing evidence");
                  if (reason && reason.trim().length >= 3) {
                    change(api + `permissions/${row.id}/revoke`, "POST", undefined, { reason: reason.trim() });
                  }
                }}
              >
                Revoke grant
              </button>
            ) : (
              <button
                type="button"
                className="btn"
                disabled={saving}
                onClick={() => change(api + `permissions/${row.id}/restore`, "POST", "Restore this permission?", {})}
              >
                Restore grant
              </button>
            )}
          </>
        )}
        {slug === "sources" && (
          <>
            <button
              type="button"
              className="btn"
              disabled={saving}
              onClick={() => change(path + "/toggle", "POST", undefined, { enabled: !row.enabled })}
            >
              {row.enabled ? "Disable" : "Enable"}
            </button>
            <button
              type="button"
              className="btn"
              disabled={saving}
              onClick={() => change(path + "/quarantine", "POST", "Pause this source and revoke collection rights?", { reason: "Quarantined by operator" })}
            >
              Quarantine
            </button>
            <button type="button" className="btn" disabled={saving} onClick={validateSource}>
              Validate
            </button>
            {row.enabled && (
              <button
                type="button"
                className="btn primary"
                disabled={saving}
                onClick={() => change(path + "/scan-now", "POST")}
              >
                Scan now
              </button>
            )}
            <button type="button" className="btn" disabled={saving} onClick={blockSourceHost}>
              Block domain
            </button>
            <button type="button" className="btn" onClick={check}>
              Check policy
            </button>
          </>
        )}
        {slug === "scans" && (row.result === "failed" || row.result === "skipped") && (
          <button type="button" className="btn" disabled={saving} onClick={() => change(path + "/retry", "POST")}>
            Retry scan
          </button>
        )}
        {mod.add && !mod.immutable && (
          <button type="button" className="btn" onClick={() => edit(row)}>
            Edit
          </button>
        )}
        {deletable && (
          <button
            type="button"
            disabled={saving}
            className="btn"
            onClick={() =>
              change(
                path,
                "DELETE",
                slug === "blocks"
                  ? "Unblock this domain and its subdomains? Eligible listings will become visible again."
                  : "Permanently delete this record?",
              )
            }
          >
            {slug === "blocks" ? "Unblock" : "Delete"}
          </button>
        )}
      </div>
    </article>
  );
}

export function Dashboard({ slug }: { slug: string }) {
  const mod = modules.find((m) => m.slug === slug)!;
  const [version, setVersion] = useState(0);
  const [page, setPage] = useState(1);
  const [state, setState] = useState(slug === "verification" ? "pending" : "");
  const [categoryGroup, setCategoryGroup] = useState("");
  const [scanResult, setScanResult] = useState("");
  const [companyStatus, setCompanyStatus] = useState("");
  const [missingEmployer, setMissingEmployer] = useState(false);
  const [missingPermission, setMissingPermission] = useState(false);
  const [unknownLocation, setUnknownLocation] = useState(false);
  const [invalidQualification, setInvalidQualification] = useState(false);
  const [search, setSearch] = useState("");
  const [edit, setEdit] = useState<Row | null>(null);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState("");
  const [loaded, setLoaded] = useState<{ key: string; data?: Row | Page<Entry>; error?: string }>();
  const single = ["", "health", "settings"].includes(slug);
  const isJobModule = ["jobs", "verification"].includes(slug);

  const params = new URLSearchParams({
    page: String(page),
    size: "10",
    ...(search ? { q: search } : {}),
    ...(state ? { state } : {}),
    ...(isJobModule && missingEmployer ? { missing_employer: "true" } : {}),
    ...(isJobModule && missingPermission ? { missing_permission: "true" } : {}),
    ...(isJobModule && unknownLocation ? { unknown_location: "true" } : {}),
    ...(isJobModule && invalidQualification ? { invalid_qualification: "true" } : {}),
    ...(slug === "sources" && categoryGroup ? { category_group: categoryGroup } : {}),
    ...(slug === "scans" && scanResult ? { result: scanResult } : {}),
    ...(slug === "companies" && companyStatus ? { company_status: companyStatus } : {}),
  });

  const url =
    slug === "health" ? "/api/health" : api + (mod.path || slug || "stats") + (single ? "" : "?" + params);
  const key = url + "@" + version;
  const current = loaded?.key === key ? loaded : undefined;
  const collection = single || mod.customOnly ? undefined : (current?.data as Page<Entry> | undefined);
  const row = single ? (current?.data as Row | undefined) : undefined;

  useEffect(() => {
    if (mod.customOnly) return;
    let active = true;
    request<Row | Page<Entry>>(url)
      .then((data) => {
        if (active) setLoaded({ key, data });
      })
      .catch((e) => {
        if (active) setLoaded({ key, error: e.message });
      });
    return () => {
      active = false;
    };
  }, [key, url, mod.customOnly]);

  function refresh(message = "") {
    setEdit(null);
    setNotice(message);
    setVersion((x) => x + 1);
  }

  async function change(targetUrl: string, method: "POST" | "DELETE", question?: string, body?: unknown) {
    if (question && !confirm(question)) return;
    setSaving(true);
    try {
      await request(targetUrl, {
        method,
        body: method === "POST" ? JSON.stringify(body ?? {}) : undefined,
      });
      refresh("Changes saved.");
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Action failed.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="wrap console">
      <aside className="panel">
        <h3>Local admin</h3>
        <nav aria-label="Administration">
          {modules.map((m) => (
            <Link
              key={m.slug}
              href={"/admin" + (m.slug ? "/" + m.slug : "")}
              aria-current={m.slug === slug ? "page" : undefined}
            >
              <m.icon size={18} />
              {m.name}
            </Link>
          ))}
        </nav>
      </aside>
      <section>
        <div className="section-head">
          <h1>{mod.name}</h1>
          <div className="flex items-center gap-2">
            <button className="btn" aria-label="Refresh" onClick={() => refresh()}>
              <RefreshCw size={17} />
            </button>
            {mod.add && (
              <button className="btn primary" onClick={() => setEdit({})}>
                <Plus size={17} />
                {mod.add}
              </button>
            )}
            {slug === "settings" && row && (
              <button className="btn primary" onClick={() => setEdit(row)}>
                Edit settings
              </button>
            )}
          </div>
        </div>
        <p>{mod.description}</p>

        {slug === "companies" && <CompaniesToolsPanel onChanged={(m) => refresh(m)} />}
        {slug === "sources" && (
          <SourcesToolbar
            categoryGroup={categoryGroup}
            setCategoryGroup={(val) => {
              setCategoryGroup(val);
              setPage(1);
            }}
            onChanged={(m) => refresh(m)}
          />
        )}
        {slug === "career-sites" && <SmartScannerPanel onSaved={(m) => refresh(m)} />}
        {slug === "duplicates" && <DuplicatesPanel />}
        {slug === "automation" && <AutomationPanel />}

        {mod.search && (
          <form
            className="control-bar"
            onSubmit={(e) => {
              e.preventDefault();
              setSearch(String(new FormData(e.currentTarget).get("q")).trim());
              setPage(1);
              setNotice("");
            }}
          >
            <input
              name="q"
              aria-label={mod.search}
              type="search"
              className="field"
              placeholder={mod.search}
              maxLength={160}
            />
            <button className="btn">Search</button>
            {slug === "companies" && (
              <select
                className="field"
                aria-label="Filter by company status"
                value={companyStatus}
                onChange={(e) => {
                  setCompanyStatus(e.target.value);
                  setPage(1);
                }}
              >
                <option value="">All statuses</option>
                <option value="discovered">Discovered</option>
                <option value="verified">Verified</option>
                <option value="actively_hiring">Actively hiring</option>
                <option value="quarantined">Quarantined</option>
              </select>
            )}
            {slug === "jobs" && (
              <select
                className="field"
                aria-label="Filter by status"
                value={state}
                onChange={(e) => {
                  setState(e.target.value);
                  setPage(1);
                }}
              >
                <option value="">All statuses</option>
                {states.map((s) => (
                  <option key={s} value={s}>
                    {title(s)}
                  </option>
                ))}
              </select>
            )}
          </form>
        )}

        {slug === "scans" && (
          <div className="control-bar">
            {[
              ["", "All scans"],
              ["failed", "Failed"],
              ["skipped", "Skipped"],
              ["success", "Succeeded"],
            ].map(([val, lbl]) => (
              <button
                key={val}
                type="button"
                className={"btn " + (scanResult === val ? "primary" : "")}
                onClick={() => {
                  setScanResult(val);
                  setPage(1);
                }}
              >
                {lbl}
              </button>
            ))}
            <a className="btn" href={api + "reports/export?kind=scans&fmt=csv"} download>
              <Download size={15} /> Export Scans CSV
            </a>
            <a className="btn" href={api + "reports/export?kind=scans&fmt=json"} download>
              Export JSON
            </a>
          </div>
        )}

        {isJobModule && (
          <div className="control-bar" aria-label="Quality control filters">
            <label className="check">
              <input
                type="checkbox"
                checked={missingEmployer}
                onChange={(e) => {
                  setMissingEmployer(e.target.checked);
                  setPage(1);
                }}
              />
              Missing employer evidence
            </label>
            <label className="check">
              <input
                type="checkbox"
                checked={missingPermission}
                onChange={(e) => {
                  setMissingPermission(e.target.checked);
                  setPage(1);
                }}
              />
              Missing permission
            </label>
            <label className="check">
              <input
                type="checkbox"
                checked={unknownLocation}
                onChange={(e) => {
                  setUnknownLocation(e.target.checked);
                  setPage(1);
                }}
              />
              Unknown location
            </label>
            <label className="check">
              <input
                type="checkbox"
                checked={invalidQualification}
                onChange={(e) => {
                  setInvalidQualification(e.target.checked);
                  setPage(1);
                }}
              />
              Invalid qualification
            </label>
          </div>
        )}

        {slug === "verification" && (
          <div className="control-bar">
            {["pending", "verified", "quarantined", "rejected", "expired"].map((s) => (
              <button
                key={s}
                className={"btn " + (state === s ? "primary" : "")}
                onClick={() => {
                  setState(s);
                  setPage(1);
                  setNotice("");
                }}
              >
                {title(s)}
              </button>
            ))}
          </div>
        )}

        {notice && (
          <p className="notice" role="status">
            {notice}
          </p>
        )}

        {!mod.customOnly && !current ? (
          <p className="mt-6">Loading…</p>
        ) : current?.error ? (
          <p className="notice" role="alert">
            {current.error} Check the API and refresh.
          </p>
        ) : null}

        {row &&
          (!slug ? (
            <><ControlCenter /><Overview data={row} /></>
          ) : (
            <div className="panel record mt-6">
              <Properties row={row} />
            </div>
          ))}

        {collection && (
          <>
            <p className="mt-6 text-sm">
              {collection.total} {collection.total === 1 ? "record" : "records"}
            </p>
            {!collection.items.length && (
              <div className="panel text-center p-10 mt-4">
                <h3>{search ? "No matches" : "No records here yet"}</h3>
                <p className="mt-2">
                  {search
                    ? "Adjust the search and try again."
                    : mod.add
                      ? "Use “" + mod.add + "” to create a record."
                      : slug === "verification"
                        ? "New vacancies appear here for review."
                        : slug === "publishing-queue"
                          ? "Add a verified vacancy to the queue."
                          : "New messages will appear here."}
                </p>
              </div>
            )}
            {collection.items.map((item) => (
              <RecordView
                key={String("job" in item ? (item.job as Row).id : item.id)}
                mod={mod}
                entry={item}
                edit={setEdit}
                change={change}
                saving={saving}
                onActionResult={(m) => refresh(m)}
              />
            ))}
            <div className="pager">
              {page > 1 && (
                <button className="btn" onClick={() => setPage(page - 1)}>
                  ← Previous
                </button>
              )}
              {collection.total > page * collection.size && (
                <button className="btn" onClick={() => setPage(page + 1)}>
                  Next →
                </button>
              )}
            </div>
          </>
        )}
      </section>
      {edit && (
        <Editor
          row={edit}
          mod={mod}
          onClose={() => setEdit(null)}
          onSave={() => {
            setPage(1);
            refresh("Changes saved.");
          }}
        />
      )}
    </div>
  );
}
