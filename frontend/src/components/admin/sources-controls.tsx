"use client";
import { useState } from "react";
import { AlertOctagon, Download, Play, ShieldCheck, UploadCloud } from "lucide-react";
import { request, type Page } from "@/lib/data";
import { api, type Row } from "./catalog";

export function SourcesToolbar({
  categoryGroup,
  setCategoryGroup,
  onChanged,
}: {
  categoryGroup: string;
  setCategoryGroup: (val: string) => void;
  onChanged: (msg: string) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  async function importCandidates() {
    setBusy(true);
    setMsg("Importing 55 candidate job websites…");
    try {
      const res = await request<{ total_catalog: number; inserted: number; skipped: number }>(
        api + "sources/import-candidates",
        { method: "POST", body: "{}" },
      );
      const summary = `Candidate registry (${res.total_catalog}): ${res.inserted} imported, ${res.skipped} already present (scraping disabled by default).`;
      setMsg(summary);
      onChanged(summary);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Candidate import failed.");
    } finally {
      setBusy(false);
    }
  }

  async function validateBatch() {
    setBusy(true);
    setMsg("Validating candidate domains, robots.txt & availability…");
    try {
      const res = await request<{ validated: number }>(
        api + "sources/validate-candidates?limit=15&only_unchecked=true",
        { method: "POST", body: "{}" },
      );
      const summary = `Validated ${res.validated} candidate source(s).`;
      setMsg(summary);
      onChanged(summary);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Validation failed.");
    } finally {
      setBusy(false);
    }
  }

  async function bulkScanEnabled() {
    setBusy(true);
    setMsg("Checking enabled sources for bulk scan…");
    try {
      const list = await request<Page<Row>>(api + "sources?enabled=true&size=50");
      const ids = list.items.map((s) => Number(s.id));
      if (!ids.length) {
        setMsg("No enabled sources available. Enable an approved source with collection permission first.");
        return;
      }
      const res = await request<{ started: number; skipped: number }>(api + "sources/bulk-scan?background=true", {
        method: "POST",
        body: JSON.stringify({ source_ids: ids }),
      });
      const summary = `Bulk scan started for ${res.started} source(s) (${res.skipped} skipped due to policy).`;
      setMsg(summary);
      onChanged(summary);
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Bulk scan failed.");
    } finally {
      setBusy(false);
    }
  }

  async function emergencyStop() {
    if (!confirm("Activate Emergency Stop? This disables automation and cancels active scans immediately.")) return;
    setBusy(true);
    try {
      await request(api + "automation/emergency-stop", { method: "POST", body: "{}" });
      setMsg("Emergency Stop activated: automation disabled and active tasks cancelled.");
      onChanged("Emergency Stop activated.");
    } catch (err) {
      setMsg(err instanceof Error ? err.message : "Emergency Stop failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="panel record mt-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <strong>Source Registry & Operations</strong>
        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn primary" disabled={busy} onClick={importCandidates}>
            <UploadCloud size={15} /> Import 55 Candidates
          </button>
          <button type="button" className="btn" disabled={busy} onClick={validateBatch}>
            <ShieldCheck size={15} /> Validate Candidates
          </button>
          <button type="button" className="btn" disabled={busy} onClick={bulkScanEnabled}>
            <Play size={15} /> Bulk Scan Enabled
          </button>
          <a className="btn" href={api + "reports/export?kind=sources&fmt=csv"} download>
            <Download size={15} /> Export Sources CSV
          </a>
          <button type="button" className="btn" disabled={busy} onClick={emergencyStop}>
            <AlertOctagon size={15} /> Emergency Stop
          </button>
        </div>
      </div>

      <div className="control-bar">
        <select
          className="field"
          aria-label="Filter by source category"
          value={categoryGroup}
          onChange={(e) => setCategoryGroup(e.target.value)}
        >
          <option value="">All source categories</option>
          <option value="private_fresher">Private & Fresher (15)</option>
          <option value="government">Government (15)</option>
          <option value="international">International (15)</option>
          <option value="major_platform">Major Platforms (10)</option>
          <option value="employer">Employers</option>
          <option value="ats">ATS Boards</option>
        </select>
      </div>

      {msg && <p className="notice">{msg}</p>}
    </div>
  );
}
