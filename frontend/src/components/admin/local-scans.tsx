"use client";

import { RegistryPanel } from "./registry";
import { useState } from "react";
import { Pause, Play, RefreshCw, Square } from "lucide-react";
import { request, title } from "@/lib/data";
import { api } from "./catalog";

export type PrivateStatus = {
  state: "running" | "stopped" | "paused";
  active: number;
  collected_today: number;
  posted_today: number;
  successes: number;
  failures: number;
  duplicates: number;
  expired: number;
  usajobs_configured: boolean;
  sources: {
    source_id: number;
    name: string;
    state: string;
    minimum: number;
    interval: number;
    next_run: string | null;
    last_success: string | null;
    last_attempt: string | null;
    last_saved: number;
    error: string | null;
    blocked: string | null;
    retries: number;
  }[];
};

function timestamp(value: string | null) {
  return value ? new Date(value + "Z").toLocaleString() : "—";
}

export function PrivateScans({ data, emergency, running, busy, refresh }: {
  data: PrivateStatus;
  emergency: boolean;
  running: boolean;
  busy: boolean;
  refresh: () => void;
}) {
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  async function control(action: string, minutes?: number) {
    setPending(true);
    try {
      await request(api + "automation/local/" + action, {
        method: minutes === undefined ? "POST" : "PUT",
        body: JSON.stringify(minutes === undefined ? {} : { minutes }),
      });
      setMessage(action === "scan" ? "Queued eligible feeds. Provider cooldowns still apply." :
        minutes !== undefined ? "Scan interval updated." : "Private scanning controls updated.");
      refresh();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not update private scanning.");
    } finally {
      setPending(false);
    }
  }
  const active = data.state === "running";
  const metrics = [
    ["Active jobs", data.active], ["Collected today", data.collected_today],
    ["Posted today", data.posted_today], ["Successful scans", data.successes],
    ["Failed scans", data.failures], ["Duplicates skipped", data.duplicates], ["Expired", data.expired],
  ] as const;
  return (
    <section className="panel record min-w-0" aria-label="Private scans">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3>Private job scans · {title(data.state)}</h3>
        <span className="tag">{emergency ? "Emergency stop" : !running ? "Worker offline" :
          busy ? "Worker scanning" : active ? "Worker waiting" : "Worker ready"}</span>
      </div>
      <p className="muted mt-2">Verified openings appear in local search automatically. Public publishing stays separate.</p>
      <div className="flex flex-wrap gap-2 my-4">
        {emergency ? (
          <button className="btn" disabled={pending} onClick={() => control("reset")}>Clear emergency stop</button>
        ) : (
          <>
            {data.state === "stopped" ?
              <button className="btn primary" disabled={pending || !running} onClick={() => control("start")}><Play size={15} /> Start Automation</button> :
              <>
                <button className="btn primary" disabled={pending} onClick={() => control(active ? "pause" : "resume")}>
                  {active ? <Pause size={15} /> : <Play size={15} />} {active ? "Pause" : "Resume"}
                </button>
                <button className="btn" disabled={pending} onClick={() => control("stop")}><Square size={15} /> Stop Automation</button>
              </>}
            <button className="btn" disabled={pending || !active || !running} onClick={() => control("scan")}>
              <RefreshCw size={15} /> Scan All Eligible Sources
            </button>
          </>
        )}
      </div>
      {message && <p role="status" className="notice">{message}</p>}
      <dl className="flex flex-wrap gap-x-7 gap-y-3 my-5">
        {metrics.map(([label, value]) => (
          <div key={label}><dt className="muted text-sm">{label}</dt><dd className="text-xl font-bold">{value.toLocaleString()}</dd></div>
        ))}
      </dl>
      <RegistryPanel />
      <h4 className="font-semibold">Source schedules</h4>
      <p className="muted text-sm">Times use your local clock. Next scan shows the earliest queue time. Scans run one at a time.</p>
      {data.sources.map((feed) => (
        <div key={feed.source_id} className="flex flex-wrap items-center justify-between gap-3 py-4 border-b border-current/10">
          <div className="min-w-0 text-sm">
            <strong>{feed.name}</strong> · {feed.blocked ? "Review required" : title(feed.state)}
            <p>Last scan {timestamp(feed.last_attempt || feed.last_success)} · Next scan {timestamp(feed.next_run)}</p>
            <p className="muted">Last success {timestamp(feed.last_success)} · {feed.last_saved} new in last scan</p>
            {(feed.blocked || feed.error) && <p role="alert">{feed.blocked || feed.error} · {feed.retries} failed attempts</p>}
          </div>
          <form className="flex flex-wrap items-end gap-2" onSubmit={(event) => {
            event.preventDefault();
            const minutes = Number(new FormData(event.currentTarget).get("minutes"));
            void control("interval/" + feed.source_id, minutes);
          }}>
            <label className="text-xs">Minutes · min {feed.minimum}
              <input key={feed.interval} className="field block" name="minutes" type="number" required
                aria-label={feed.name + " interval in minutes"} min={feed.minimum} max={43200} defaultValue={feed.interval} />
            </label>
            <button className="btn" disabled={pending || !!feed.blocked} type="submit">Save</button>
          </form>
        </div>
      ))}
      {!data.sources.length && <p>No reviewed private schedules are enrolled.</p>}
      <p className="muted mt-4 text-sm">USAJOBS · {data.usajobs_configured ? "Credentials configured" :
        "Use ./scripts/configure-usajobs.sh in your local terminal to supply credentials securely."}</p>
    </section>
  );
}
