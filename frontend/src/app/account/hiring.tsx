"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { request } from "@/lib/data";

type Hiring = {
  analytics: {id:number; title:string; closing:string; stages:Record<string,number>}[];
  registered: boolean;
  approved: boolean;
  openings: {
    id: number;
    job_id: number;
    title: string;
    company: string;
    closing: string;
    mine: boolean;
    event: string;
    venue: string;
    featured: boolean;
  }[];
  registrations: {
    id: number;
    company_id: number;
    member_id: number;
    evidence: string;
    approved: boolean;
    decision: string;
  }[];
  drafts: {
    id: number;
    title: string;
    description: string;
    apply_url: string;
    closing: string;
    event?: string;
    venue: string;
    job_id?: number;
    featured: boolean;
  }[];
  applications: { id: number; draft_id: number; stage: string }[];
  totals: Record<string, number>;
  inbox: { id: number; title: string; introduction: string; stage: string }[];
};
const base = "/api/v1/member/hiring";
const values = (e: FormEvent<HTMLFormElement>) => {
  e.preventDefault();
  return Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>;
};
export default function HiringPanel({ operator }: { operator: boolean }) {
  const [data, setData] = useState<Hiring>();
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    request<Hiring>(base)
      .then(setData)
      .catch(() => setNotice("Could not load hiring tools."));
  }, []);
  async function send(path: string, body: unknown = {}) {
    if (busy) return;
    setBusy(true);
    try {
      await request(base + path, { method: "POST", body: JSON.stringify(body) });
      setData(await request<Hiring>(base));
      setNotice("Saved locally.");
    } catch (e) {
      setNotice(e instanceof Error ? e.message : "Could not save.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div>
      {notice && (
        <p className="notice" role="status">
          {notice}
        </p>
      )}
      {data && (
        <>
          <section className="panel">
            <h2>Local hiring</h2>
            <p>
              Only independently reviewed, employer-submitted openings can receive an introduction here. This
              does not submit an application to an external website.
            </p>
            {!data.openings.length && <p className="muted">No reviewed employer submissions are open.</p>}
            {data.openings.map((o) => (
              <article className="entry" key={o.id}>
                {o.featured && <span className="tag">Featured · local promotion</span>}
                <h3>
                  <Link className="action" href={"/jobs/" + o.job_id}>
                    {o.title} · {o.company}
                  </Link>
                </h3>
                <p>Closing {o.closing}</p>
                {o.event && (
                  <p>
                    Walk-in · {new Date(o.event + "Z").toLocaleString()} · {o.venue}
                  </p>
                )}
                {!o.mine && !data.applications.some((a) => a.draft_id === o.id) && (
                  <form
                    onSubmit={(e) => {
                      const v = values(e);
                      void send("/apply/" + o.id, { introduction: v.introduction, consent: !!v.consent });
                    }}
                  >
                    <label>
                      Introduction
                      <textarea className="field" name="introduction" minLength={10} required />
                    </label>
                    <label>
                      <input type="checkbox" name="consent" required />
                      Share this text with this local employer account. My resume and email stay private.
                    </label>
                    <button className="btn" disabled={busy}>
                      Send local introduction
                    </button>
                  </form>
                )}
              </article>
            ))}
            {data.applications.map((a) => (
              <div key={a.id} className="controls entry">
                {data.openings.find((o) => o.id === a.draft_id)?.title || "Opening unavailable"} · {a.stage}
                <button className="action" onClick={() => send("/application/" + a.id + "/withdraw")}>
                  Withdraw
                </button>
              </div>
            ))}
          </section>
          <section className="panel">
            <h2>Employer access</h2>
            {!data.registered ? (
              <form
                onSubmit={(e) => {
                  const v = values(e);
                  void send("/register", { company_id: Number(v.company_id), evidence: v.evidence });
                }}
              >
                <p>
                  Find your organization in the{" "}
                  <Link className="action" href="/companies">
                    company directory
                  </Link>
                  . Use the number in its profile URL.
                </p>
                <label>
                  Company ID
                  <input className="field" type="number" min="1" name="company_id" required />
                </label>
                <label>
                  Authority to represent the employer
                  <textarea
                    className="field"
                    name="evidence"
                    minLength={12}
                    placeholder="Give a reviewable reference. Do not include credentials."
                    required
                  />
                </label>
                <button className="btn">Request verification</button>
              </form>
            ) : !data.approved ? (
              <p>Employer verification is pending or access is on hold.</p>
            ) : (
              <>
                <h3>Applications by opening</h3>
                {data.analytics.map(a=><p key={a.id}><strong>{a.title}</strong> · closes {a.closing.slice(0,10)} · {
                  Object.entries(a.stages).map(([stage,n])=>n+" "+stage).join(" · ") || "No applications"}</p>)}
                {!data.analytics.length && <p>No submissions yet.</p>}
                <form
                  onSubmit={(e) => {
                    const v = values(e);
                    void send("/draft", { ...v, event: v.event ? new Date(v.event).toISOString() : "" });
                  }}
                >
                  <p>
                    Submit the original vacancy to the operator for source, destination and publication
                    review.
                  </p>
                  <label>
                    Vacancy title
                    <input className="field" name="title" required />
                  </label>
                  <label>
                    Description
                    <textarea className="field" name="description" minLength={40} required />
                  </label>
                  <label>
                    Official company job URL
                    <input className="field" type="url" name="apply_url" required />
                  </label>
                  <label>
                    Closing date
                    <input className="field" type="date" name="closing" required />
                  </label>
                  <label>
                    Optional walk-in time
                    <input className="field" type="datetime-local" name="event" />
                  </label>
                  <label>
                    Walk-in venue
                    <input className="field" name="venue" />
                  </label>
                  <button className="btn primary" disabled={busy}>
                    Submit for review
                  </button>
                </form>
                <h3>Application activity</h3>
                <p>
                  {Object.entries(data.totals)
                    .map(([stage, count]) => stage + " · " + count)
                    .join(" / ") || "No current introductions."}
                </p>
                {data.inbox.map((a) => (
                  <div key={a.id} className="entry">
                    <strong>
                      {a.title} · {a.stage}
                    </strong>
                    <p>{a.introduction}</p>
                    <div className="controls">
                      {["shortlist", "interview", "decline"].map((s) => (
                        <button
                          key={s}
                          className="btn"
                          onClick={() => send("/application/" + a.id + "/" + s)}
                        >
                          {s}
                        </button>
                      ))}
                    </div>
                  </div>
                ))}
              </>
            )}
          </section>
          {operator && (
            <section className="panel">
              <h2>Independent review</h2>
              <p>Verify the representative independently. A registered account alone is insufficient.</p>
              {data.registrations.map((r) => (
                <form
                  className="entry"
                  key={r.id}
                  onSubmit={(e) => {
                    const v = values(e);
                    void send("/verify/" + r.id, { decision: v.decision, approved: !!v.approved });
                  }}
                >
                  <strong>
                    Company #{r.company_id} · member #{r.member_id}
                  </strong>
                  <p>{r.evidence}</p>
                  <label>
                    Review evidence
                    <input
                      className="field"
                      name="decision"
                      defaultValue={r.decision}
                      minLength={12}
                      required
                    />
                  </label>
                  <label>
                    <input type="checkbox" name="approved" defaultChecked={r.approved} /> Verified
                    representative
                  </label>
                  <button className="btn">Record decision</button>
                </form>
              ))}
              <h3>Link reviewed openings</h3>
              <p>
                Use the existing manual job workflow to verify the destination and activate a local vacancy.
                Enter its ID only after reviewing the job and any walk-in details.
              </p>
              {data.drafts.map((d) => (
                <form
                  key={d.id}
                  className="entry"
                  onSubmit={(e) => {
                    const v = values(e);
                    void send("/link/" + d.id, {
                      job_id: v.job_id ? Number(v.job_id) : null,
                      featured: !!v.featured,
                    });
                  }}
                >
                  <strong>
                    {d.title} · {d.closing}
                  </strong>
                  <p>{d.apply_url}</p>
                  <p>{d.description}</p>
                  {d.event && (
                    <p>
                      {new Date(d.event + "Z").toLocaleString()} · {d.venue}
                    </p>
                  )}
                  <label>
                    Reviewed job ID · clear to unlink
                    <input
                      className="field"
                      name="job_id"
                      type="number"
                      min="1"
                      defaultValue={d.job_id || ""}
                    />
                  </label>
                  <label>
                    <input type="checkbox" name="featured" defaultChecked={d.featured} /> Label as featured in
                    the Free local hiring list
                  </label>
                  <button className="btn">Save link</button>
                </form>
              ))}
            </section>
          )}
        </>
      )}
    </div>
  );
}
