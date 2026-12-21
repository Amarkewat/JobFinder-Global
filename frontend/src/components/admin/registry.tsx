"use client";

import { useState } from "react";
import { request } from "@/lib/data";

type Registry = {
  sources: { id: number; name: string; host: string; kind: string; evidence?: string;
    decision: string; reason?: string; collection: boolean; display: boolean; api: boolean;
    rss: boolean; rpm?: number; credit?: string; successes: number; failures: number;
    active?: number; countries?: string; categories?: string; newest?: string }[];
  candidates: { host: string; provider: string; identity: string; source: number }[];
  history: { source: number; time: string; result: string; added: number; duplicates: number; rejected: number; pages: number }[];
};

export function RegistryPanel() {
  const [data, setData] = useState<Registry>();
  const [error, setError] = useState(false);
  const [filter, setFilter] = useState("");
  async function load() {
    try {
      setData(await request<Registry>("/api/v1/admin/automation/registry"));
      setError(false);
    } catch { setError(true); }
  }
  return <details className="my-4" onToggle={e => { if (e.currentTarget.open && !data) void load(); }}>
    <summary className="cursor-pointer font-semibold">Source review and scan history</summary>
    <button className="btn my-3" onClick={load}>Refresh registry</button>
    {error && <p role="alert">Could not read the local registry.</p>}
    {data && <>
      <h4>Latest scans · UTC</h4>
      <div className="max-h-56 overflow-auto">
        {data.history.map(r => <p className="py-1 text-sm" key={r.time + r.source}>
          {r.time.slice(0,16).replace("T"," ")} · #{r.source} · {r.result} · {r.pages} pages · {r.added} new · {r.duplicates} duplicate · {r.rejected} rejected
        </p>)}
      </div>
      <h4 className="mt-4">Sources and permissions</h4>
      <input className="field my-2 w-full" aria-label="Filter sources" placeholder="Search by country, role, provider or review status"
        value={filter} onChange={e => setFilter(e.target.value)} />
      <div className="max-h-96 overflow-auto text-sm break-words">
        {data.sources.filter(s => [s.name,s.host,s.categories,s.countries,s.decision].join(" ").toLowerCase().includes(filter.toLowerCase())).map(s =>
          <div className="py-3 border-b border-current/10" key={s.id}>
            <strong>#{s.id} {s.name} · {s.decision}</strong> {s.reason}
            <p>{s.host} · {s.api ? "API" : s.rss ? "RSS" : s.kind} · {s.evidence || "No evidence"} · {s.rpm ?? "Unknown"} requests/min</p>
            <p>Collection {s.collection ? "allowed" : "held"} · Local display {s.display ? "allowed" : "held"} · {s.successes} succeeded · {s.failures} failed</p>
            <p>{s.active ?? 0} active · Latest posting {s.newest?.slice(0,10) || "—"} · {s.countries} · {s.categories}</p>
            <p className="muted">{s.credit}</p>
          </div>)}
      </div>
      <h4 className="mt-4">Additional career endpoints awaiting review ({data.candidates.length})</h4>
      {data.candidates.map((c,i) => <p key={i} className="text-sm break-words">#{c.source} · {c.host} · {c.provider} · Identity {c.identity}</p>)}
    </>}
  </details>;
}
