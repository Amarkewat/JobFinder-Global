"use client";
import { useEffect, useState } from "react";
import { request, title, type Page } from "@/lib/data";
import { api, type Row } from "./catalog";

type Snapshot = {
  errors: string[];
  health: { host: string; result: string; notes: string }[];
} & Record<string, unknown>;

export function ControlCenter() {
  const [snapshot, setSnapshot] = useState<Snapshot>();
  const [error, setError] = useState("");
  const [version, refresh] = useState(0);
  useEffect(() => {
    let active = true;
    request<Snapshot>(api + "control").then((data) => {
      if (active) { setSnapshot(data); setError(""); }
    }).catch((err) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [version]);
  return (
    <section className="panel record mt-6">
      <div className="section-head">
        <h2>Founder control center</h2>
        <button className="btn" onClick={() => refresh(version + 1)}>Refresh metrics</button>
      </div>
      {error && <p role="alert">{error}</p>}
      {snapshot && <>
        <dl className="properties">
          {Object.entries(snapshot).filter(([k]) => k !== "health" && k !== "errors").map(([k, value]) =>
            <div key={k}><dt>{title(k)}</dt><dd>{value == null ? "None" :
              typeof value === "boolean" ? (value ? "On" : "Off") : String(value).replace("T", " ").replace(/\.\d+Z$/, "")}</dd></div>)}
        </dl>
        <details><summary>Source health and recent errors</summary>
          {snapshot.health.map(s => <p key={s.host}><strong>{s.host}</strong> · {s.result} · {s.notes}</p>)}
          {snapshot.errors.map((msg, i) => <p key={i}>{msg}</p>)}
          {!snapshot.health.length && !snapshot.errors.length && <p>No recorded failures.</p>}
        </details>
      </>}
    </section>
  );
}

export function ReviewTools({ row, company, queue, onChange }: {
  row: Row; company: boolean; queue: boolean; onChange: (message: string) => void;
}) {
  const [notes, setNotes] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  async function act(action: "history" | "check" | "approve" | "reject") {
    setBusy(true);
    try {
      if (action === "check") {
        const result = await request<{ findings: string[]; state: string; probe: string; reason?: string }>(
          api + "review/" + row.id, { method: "POST", body: "{}" });
        setNotes([result.state, result.probe, result.reason, ...result.findings].filter((s): s is string => !!s).map(title));
        if (result.state !== row.state) onChange("Assessment completed. " + title(result.state));
      } else if (action === "history") {
        const history = await request<Page<Row>>(api + "history/" + (company ? "company/" : "job/") + row.id);
        setNotes(history.items.length ? history.items.map(h => {
          const evidence = JSON.parse(String(h.evidence));
          const facts = Object.entries(evidence).filter(([,v]) => v != null && String(v)).map(([k,v]) => title(k) + " · " + String(v).replaceAll("_", " "));
          return [String(h.created_at).slice(0,16).replace("T"," ") + " UTC", title(String(h.action)), h.after, ...facts].join(" — ");
        }) : ["No review events recorded."]);
      } else {
        const evidence = prompt("Record your identity evidence or reason for rejecting this domain (at least 12 characters).");
        if (!evidence) return;
        await request(api + "website-review/" + row.id, { method: "POST", body: JSON.stringify({ approve: action === "approve", evidence }) });
        onChange("Website review saved.");
      }
    } catch (err) {
      setNotes([err instanceof Error ? err.message : "Could not retrieve review information."]);
    } finally { setBusy(false); }
  }
  return <>
    <div className="flex items-center gap-2 flex-wrap">
      {!company && ["pending","verified","queued","published"].includes(String(row.state)) &&
        <button className="btn" disabled={busy} onClick={() => act("check")}>Check evidence</button>}
      {queue && ["candidate", "under_review"].includes(String(row.website_status)) &&
        <button className="btn" disabled={busy} onClick={() => act("approve")}>Approve domain</button>}
      {queue && !["rejected", "invalid"].includes(String(row.website_status)) &&
        <button className="btn" disabled={busy} onClick={() => act("reject")}>Reject domain</button>}
      <button className="btn" disabled={busy} onClick={() => act("history")}>Review history</button>
    </div>
    <div aria-live="polite" className="wrap-anywhere">{notes.map((note,i) => <p key={i}>{note}</p>)}</div>
  </>;
}
