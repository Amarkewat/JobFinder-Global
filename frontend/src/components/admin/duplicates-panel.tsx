"use client";
import { textOnlySource } from "@/lib/source-links";
import { useEffect, useState } from "react";
import { ArrowUpRight, RefreshCw } from "lucide-react";
import { request, type Page } from "@/lib/data";
import { api } from "./catalog";

type DuplicateEntry = {
  job_id: number;
  title: string;
  company_id: number;
  state: string;
  apply_url: string;
  canonical_apply_url: string | null;
  requisition_id: string | null;
  reference_count: number;
  references: {
    id: number;
    source_id: number;
    source_url: string;
    extraction_method: string;
    last_seen_at: string;
  }[];
};

export function DuplicatesPanel() {
  const [data, setData] = useState<Page<DuplicateEntry> | null>(null);
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0);

  function load() {
    setError("");
    setVersion((v) => v + 1);
  }

  useEffect(() => {
    let active = true;
    request<Page<DuplicateEntry>>(api + "duplicates?size=25")
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load duplicate records.");
      });
    return () => {
      active = false;
    };
  }, [version]);

  return (
    <div className="fields mt-4">
      <div className="flex justify-end">
        <button type="button" className="btn" onClick={() => void load()}>
          <RefreshCw size={15} /> Refresh
        </button>
      </div>
      {error && <p className="notice">{error}</p>}
      {!data ? (
        <p>Loading duplicate & source-reference records…</p>
      ) : !data.items.length ? (
        <div className="panel text-center p-10">
          <h3>No canonical job references tracked yet</h3>
          <p className="mt-2">
            When the scanner detects matching jobs across multiple sources, one canonical vacancy keeps all source links here.
          </p>
        </div>
      ) : (
        data.items.map((entry) => (
          <article key={entry.job_id} className="panel record">
            <div className="flex flex-wrap justify-between gap-2">
              <h3>
                {entry.title} <small className="muted">Job #{entry.job_id}</small>
              </h3>
              <span className="tag">
                {entry.reference_count} source {entry.reference_count === 1 ? "reference" : "references"} · {entry.state}
              </span>
            </div>
            <p>
              Canonical URL: {entry.canonical_apply_url || entry.apply_url}
              {entry.requisition_id ? ` · Requisition ID: ${entry.requisition_id}` : ""}
            </p>
            <div className="table-wrap">
              <table className="mini-table">
                <thead>
                  <tr>
                    <th>Ref ID</th>
                    <th>Source ID</th>
                    <th>Method</th>
                    <th>Source URL</th>
                    <th>Last Seen</th>
                  </tr>
                </thead>
                <tbody>
                  {entry.references.map((ref) => (
                    <tr key={ref.id}>
                      <td>#{ref.id}</td>
                      <td>#{ref.source_id}</td>
                      <td>{ref.extraction_method}</td>
                      <td>
                        {textOnlySource(ref.source_url) ? ref.source_url : <a className="action" href={ref.source_url} target="_blank" rel="noreferrer">
                          {ref.source_url} <ArrowUpRight size={14} />
                        </a>}
                      </td>
                      <td>{ref.last_seen_at.slice(0, 16).replace("T", " ")} UTC</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </article>
        ))
      )}
    </div>
  );
}
