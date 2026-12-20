"use client";
import { useEffect, useState } from "react";
import { FilePlus2, Link2, Upload } from "lucide-react";
import { request, title, uploadFile, type Page } from "@/lib/data";
import { api } from "./catalog";

type SourceOpt = { id: number; name: string; kind: string; enabled: boolean; status: string };

type JobBatch = {
  id: number;
  import_kind: string;
  filename: string;
  total_rows: number;
  valid_rows: number;
  inserted_rows: number;
  duplicate_rows: number;
  expired_rows: number;
  rejected_rows: number;
  status: string;
  errors_json?: string | null;
  created_at: string;
};

type BatchPreview = {
  batch: JobBatch;
  preview: {
    headers: string[];
    suggested_mapping: Record<string, string>;
    estimated_total_rows: number;
    preview: { row: number; mapped: Record<string, string | null>; duplicate: string; expired: boolean }[];
  };
};

export function JobImportsPanel({ onImported }: { onImported: (msg: string) => void }) {
  const [tab, setTab] = useState<"manual" | "urls" | "file">("manual");
  const [sources, setSources] = useState<SourceOpt[]>([]);
  const [batches, setBatches] = useState<JobBatch[]>([]);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [tick, setTick] = useState(0);

  // Manual entry form
  const [sourceId, setSourceId] = useState<string>("");
  const [titleVal, setTitleVal] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [applyUrl, setApplyUrl] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [location, setLocation] = useState("Bengaluru, Karnataka");
  const [country, setCountry] = useState("IN");
  const [workMode, setWorkMode] = useState<"onsite" | "remote" | "hybrid">("onsite");
  const [empType, setEmpType] = useState<"Full-time" | "Part-time" | "Contract" | "Internship" | "Temporary">("Full-time");
  const [jobCategory, setJobCategory] = useState("engineering_it");
  const [qualification, setQualification] = useState("");
  const [experienceText, setExperienceText] = useState("");
  const [skills, setSkills] = useState("");
  const [deadline, setDeadline] = useState("");
  const [sourceEvidence, setSourceEvidence] = useState("");
  const [description, setDescription] = useState("");
  const [isFresher, setIsFresher] = useState(false);
  const [activateLocal, setActivateLocal] = useState(true);

  // Multi-URL form
  const [urlListText, setUrlListText] = useState("");
  const [manualRefOnly, setManualRefOnly] = useState(true);
  const [urlEvidence, setUrlEvidence] = useState("");

  // File import state
  const [activePreview, setActivePreview] = useState<BatchPreview | null>(null);
  const [fileEvidence, setFileEvidence] = useState("");
  const [fileDryRun, setFileDryRun] = useState(true);

  useEffect(() => {
    let alive = true;
    Promise.all([
      request<Page<SourceOpt>>(api + "sources?size=100"),
      request<Page<JobBatch>>(api + "job-imports/batches?size=15"),
    ])
      .then(([sData, bData]) => {
        if (!alive) return;
        setSources(sData.items);
        if (!sourceId && sData.items.length) {
          const preferred = sData.items.find((s) => s.enabled) || sData.items[0];
          setSourceId(String(preferred.id));
        }
        setBatches(bData.items);
      })
      .catch(() => {
        // Ignore transient offline UI load
      });
    return () => {
      alive = false;
    };
  }, [tick, sourceId]);

  async function submitManual(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setNotice("");
    try {
      const res = await request<{ created: boolean; duplicate: boolean; activated_local: boolean; visibility_scope: string }>(
        api + "job-imports/manual",
        {
          method: "POST",
          body: JSON.stringify({
            source_id: sourceId ? Number(sourceId) : null,
            company_name: companyName || null,
            title: titleVal,
            apply_url: applyUrl,
            source_url: sourceUrl || null,
            location,
            country,
            work_mode: workMode,
            employment_type: empType,
            job_category: jobCategory,
            qualification: qualification || null,
            experience_text: experienceText || null,
            skills: skills || null,
            deadline: deadline || null,
            is_fresher: isFresher,
            source_evidence: sourceEvidence,
            description,
            activate_local: activateLocal,
          }),
        },
      );
      const summary = res.duplicate
        ? "Duplicate vacancy detected — linked source reference to existing record."
        : `Manual job saved (${res.activated_local ? "active in localhost search" : "staged in verification queue"}).`;
      setNotice(summary);
      setTick((x) => x + 1);
      onImported(summary);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Manual entry failed.");
    } finally {
      setBusy(false);
    }
  }

  async function submitUrls(e: React.FormEvent) {
    e.preventDefault();
    const urls = urlListText.split(/\s+/).map((s) => s.trim()).filter(Boolean);
    if (!urls.length) {
      setNotice("Enter at least one HTTPS URL.");
      return;
    }
    setBusy(true);
    try {
      const res = await request<{ mode: string; inserted_rows?: number; duplicate_rows?: number; rejected_rows?: number; activated_local?: number }>(
        api + "job-imports/urls",
        {
          method: "POST",
          body: JSON.stringify({
            urls,
            source_id: sourceId ? Number(sourceId) : null,
            manual_reference_only: manualRefOnly,
            default_company_name: companyName || null,
            default_location: location || "India",
            default_country: country || "IN",
            default_work_mode: workMode,
            default_employment_type: empType,
            source_evidence: urlEvidence,
            activate_local: activateLocal,
          }),
        },
      );
      const summary =
        res.mode === "manual_reference_only"
          ? `URL import: ${res.inserted_rows ?? 0} saved, ${res.duplicate_rows ?? 0} duplicates, ${res.rejected_rows ?? 0} rejected, ${res.activated_local ?? 0} activated locally.`
          : "Permitted URL fetch scan queued.";
      setNotice(summary);
      setTick((x) => x + 1);
      onImported(summary);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "URL import failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    try {
      const res = await uploadFile<BatchPreview>(api + "job-imports/upload", file);
      setActivePreview(res);
      setNotice(`Previewed ${res.preview.estimated_total_rows} rows from ${res.batch.filename}.`);
      setTick((x) => x + 1);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Job file upload failed.");
    } finally {
      setBusy(false);
    }
  }

  async function executeBatch() {
    if (!activePreview) return;
    setBusy(true);
    try {
      const res = await request<{ inserted_rows: number; duplicate_rows: number; expired_rows: number; rejected_rows: number; activated_local: number }>(
        api + `job-imports/batches/${activePreview.batch.id}/execute`,
        {
          method: "POST",
          body: JSON.stringify({
            source_id: sourceId ? Number(sourceId) : null,
            source_evidence: fileEvidence || "Manual batch factual import with operator provenance review",
            dry_run: fileDryRun,
            activate_local: activateLocal,
          }),
        },
      );
      const summary = fileDryRun
        ? `Dry run checked: ${res.duplicate_rows} duplicates, ${res.expired_rows} expired, ${res.rejected_rows} rejected.`
        : `Batch complete: ${res.inserted_rows} inserted, ${res.duplicate_rows} duplicates, ${res.expired_rows} expired, ${res.rejected_rows} rejected, ${res.activated_local} activated locally.`;
      setNotice(summary);
      setTick((x) => x + 1);
      onImported(summary);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Batch execution failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="fields mt-4">
      <div className="control-bar">
        <button type="button" className={"btn " + (tab === "manual" ? "primary" : "")} onClick={() => setTab("manual")}>
          <FilePlus2 size={15} /> Manual job entry
        </button>
        <button type="button" className={"btn " + (tab === "urls" ? "primary" : "")} onClick={() => setTab("urls")}>
          <Link2 size={15} /> Single / Multi job URLs
        </button>
        <button type="button" className={"btn " + (tab === "file" ? "primary" : "")} onClick={() => setTab("file")}>
          <Upload size={15} /> CSV / XLSX / JSON import
        </button>
      </div>

      <div className="panel record">
        <div className="flex flex-wrap gap-3 items-center">
          <label className="grow">
            Registered provenance source
            <select className="field" value={sourceId} onChange={(e) => setSourceId(e.target.value)}>
              {sources.map((s) => (
                <option key={s.id} value={s.id}>
                  #{s.id} · {s.name} ({s.enabled ? "Enabled" : "Disabled"} / {s.kind})
                </option>
              ))}
            </select>
          </label>
          <label className="check">
            <input type="checkbox" checked={activateLocal} onChange={(e) => setActivateLocal(e.target.checked)} />
            Activate eligible entries in localhost search (when source grants local display)
          </label>
        </div>
      </div>

      {notice && <p className="notice">{notice}</p>}

      {tab === "manual" && (
        <form className="panel record fields" onSubmit={submitManual}>
          <strong>Enter factual vacancy manually (no external fetch required)</strong>
          <div className="flex flex-wrap gap-3">
            <input className="field grow" placeholder="Job title *" value={titleVal} onChange={(e) => setTitleVal(e.target.value)} required />
            <input className="field grow" placeholder="Employer / Company name" value={companyName} onChange={(e) => setCompanyName(e.target.value)} />
          </div>
          <div className="flex flex-wrap gap-3">
            <input className="field grow" placeholder="Official Apply URL (https://...) *" type="url" value={applyUrl} onChange={(e) => setApplyUrl(e.target.value)} required />
            <input className="field grow" placeholder="Original source URL (optional)" type="url" value={sourceUrl} onChange={(e) => setSourceUrl(e.target.value)} />
          </div>
          <div className="flex flex-wrap gap-3">
            <input className="field" placeholder="Location *" value={location} onChange={(e) => setLocation(e.target.value)} required />
            <input className="field" placeholder="Country (IN)" maxLength={2} value={country} onChange={(e) => setCountry(e.target.value.toUpperCase())} />
            <select className="field" value={workMode} onChange={(e) => setWorkMode(e.target.value as "onsite" | "remote" | "hybrid")}>
              <option value="onsite">Onsite</option>
              <option value="remote">Remote</option>
              <option value="hybrid">Hybrid</option>
            </select>
            <select className="field" value={empType} onChange={(e) => setEmpType(e.target.value as "Full-time" | "Part-time" | "Contract" | "Internship" | "Temporary")}>
              <option value="Full-time">Full-time</option>
              <option value="Internship">Internship</option>
              <option value="Contract">Contract</option>
              <option value="Part-time">Part-time</option>
              <option value="Temporary">Temporary</option>
            </select>
            <select className="field" value={jobCategory} onChange={(e) => setJobCategory(e.target.value)}>
              {["engineering_it", "data_ai", "product_design", "sales_marketing", "operations_support", "finance_hr", "healthcare_science", "general"].map((c) => (
                <option key={c} value={c}>{title(c)}</option>
              ))}
            </select>
          </div>
          <div className="flex flex-wrap gap-3">
            <input className="field" placeholder="Qualification (e.g. B.Tech)" value={qualification} onChange={(e) => setQualification(e.target.value)} />
            <input className="field" placeholder="Experience (e.g. 0-2 years)" value={experienceText} onChange={(e) => setExperienceText(e.target.value)} />
            <input className="field" placeholder="Skills (Python, SQL)" value={skills} onChange={(e) => setSkills(e.target.value)} />
            <input className="field" type="date" aria-label="Deadline" value={deadline} onChange={(e) => setDeadline(e.target.value)} />
            <label className="check">
              <input type="checkbox" checked={isFresher} onChange={(e) => setIsFresher(e.target.checked)} /> Fresher eligible
            </label>
          </div>
          <input className="field" placeholder="Source evidence / attribution note *" value={sourceEvidence} onChange={(e) => setSourceEvidence(e.target.value)} required />
          <textarea className="field" rows={3} placeholder="Factual job description / requirements *" value={description} onChange={(e) => setDescription(e.target.value)} required />
          <button className="btn primary" type="submit" disabled={busy}>
            Save manual vacancy
          </button>
        </form>
      )}

      {tab === "urls" && (
        <form className="panel record fields" onSubmit={submitUrls}>
          <strong>Single or Multiple Job URLs</strong>
          <label className="check">
            <input type="checkbox" checked={manualRefOnly} onChange={(e) => setManualRefOnly(e.target.checked)} />
            Save as manual factual references without scraping restricted external pages
          </label>
          <textarea
            className="field"
            rows={4}
            placeholder="Paste one or more HTTPS job URLs (one per line)"
            value={urlListText}
            onChange={(e) => setUrlListText(e.target.value)}
          />
          <div className="flex flex-wrap gap-3">
            <input className="field" placeholder="Default employer name (optional)" value={companyName} onChange={(e) => setCompanyName(e.target.value)} />
            <input className="field" placeholder="Default location (India)" value={location} onChange={(e) => setLocation(e.target.value)} />
            <input className="field grow" placeholder="Source evidence note *" value={urlEvidence} onChange={(e) => setUrlEvidence(e.target.value)} required />
          </div>
          <button className="btn primary" type="submit" disabled={busy}>
            {manualRefOnly ? "Import URL references" : "Fetch via authorized scanner"}
          </button>
        </form>
      )}

      {tab === "file" && (
        <section className="panel record fields">
          <strong>Bulk Job File Import (.csv, .xlsx, .json)</strong>
          <div className="flex flex-wrap gap-3 items-center">
            <label className="btn primary">
              <Upload size={15} /> Upload CSV / XLSX / JSON
              <input type="file" accept=".csv,.xlsx,.xlsm,.json,.jsonl" hidden onChange={handleFileUpload} />
            </label>
            <input
              className="field grow"
              placeholder="Default source evidence note for rows lacking source_evidence"
              value={fileEvidence}
              onChange={(e) => setFileEvidence(e.target.value)}
            />
            <label className="check">
              <input type="checkbox" checked={fileDryRun} onChange={(e) => setFileDryRun(e.target.checked)} />
              Dry-run preview only
            </label>
            {activePreview && (
              <button type="button" className="btn primary" disabled={busy} onClick={executeBatch}>
                {fileDryRun ? "Run dry-run check" : "Execute job import"}
              </button>
            )}
          </div>
          {activePreview && (
            <div className="mt-2 text-sm">
              <p>
                Preview: {activePreview.preview.estimated_total_rows} rows ({activePreview.preview.headers.join(", ")})
              </p>
              <div className="mt-2 fields">
                {activePreview.preview.preview.slice(0, 10).map((r) => (
                  <p key={r.row}>
                    Row {r.row}: <strong>{r.mapped.title || "—"}</strong> @ {r.mapped.company_name || "—"} ·{" "}
                    {r.duplicate} {r.expired ? "· EXPIRED DEADLINE" : ""}
                  </p>
                ))}
              </div>
            </div>
          )}
        </section>
      )}

      {batches.length > 0 && (
        <section className="panel record">
          <strong>Recent job import batches</strong>
          <div className="mt-2 fields text-sm">
            {batches.map((b) => (
              <p key={b.id}>
                #{b.id} · {b.import_kind} ({b.filename}) · Status: {b.status} · Total {b.total_rows} · Saved{" "}
                {b.inserted_rows} · Dupes {b.duplicate_rows} · Expired {b.expired_rows} · Rejected {b.rejected_rows}
              </p>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
