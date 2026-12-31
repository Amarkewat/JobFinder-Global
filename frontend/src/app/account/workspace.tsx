"use client";

import Link from "next/link";
import { createContext, useContext, useEffect, useState, type FormEvent } from "react";
import { ApiError, request, title, type Job, type Page } from "@/lib/data";
import { Office } from "./office";
import { CareerSecurity, Operations, Salary, Practice } from "./tools";
import HiringPanel from "./hiring";

type Profile = {
  summary:string;
  projects:string;
  certifications:string;
  achievements:string;
  languages:string;
  alert_country:string;
  alert_remote:boolean;
  name: string;
  goal: string;
  experience: string;
  education: string;
  skills: string;
  template: string;
  notify: boolean;
  alerts: string;
  government_alerts: boolean;
  alert_district: string;
};
type Case = { id: number; subject: string; message: string; response: string; stage: string };
type Order = {
  id: number;
  amount: number;
  plan: string;
  created_at: string;
  until: string;
  refunded_at?: string;
};
type Entry = {
  job_id: number;
  stage: string;
  interview?: string;
  reminder: boolean;
  notes: string;
  available: boolean;
};
type User = {
  email: string;
  profile: Profile;
  operator: boolean;
  cases: Case[];
  orders: Order[];
  tracking: Entry[];
  alerts: number[];
  access: { plan: string; until?: string; trial_used: boolean; remaining: number; analysis_limit: number };
};
type Analysis = {
  coverage: number;
  examples:string[];
  checks:string[];
  words:number;
  matched: string[];
  gaps: string[];
  missing_sections: string[];
  roadmap: string[];
  letter: string;
  questions: string[];
  recommendations: { job_id: number; score: number; reasons:string[] }[];
};
function meeting(id:number, value:string) {
  const utc=(date:Date)=>date.toISOString().replace(/[-:]/g,"").replace(/\.\d+Z$/,"Z");
  const date=new Date(value+"Z");
  return "data:text/calendar;charset=utf-8,"+encodeURIComponent([
    "BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//JobFinder//Interviews//EN","BEGIN:VEVENT",
    "UID:interview-"+id+"@localhost","DTSTAMP:"+utc(new Date()),"DTSTART:"+utc(date),
    "SUMMARY:JobFinder interview "+id,"BEGIN:VALARM","TRIGGER:-PT30M","ACTION:DISPLAY",
    "DESCRIPTION:Upcoming interview","END:VALARM","END:VEVENT","END:VCALENDAR",""
  ].join("\r\n"));
}
type Fields = Record<string, string>;
const passphraseHints = { login: "current-password", register: "new-password" } as const;
const base = "/api/v1/member";
const dates = (value?: string) => (value ? new Date(value + "Z").toLocaleString() : "—");
const amount = (n: number) => "₹" + (n / 100).toFixed(2);
const fields = (event: FormEvent<HTMLFormElement>) => {
  event.preventDefault();
  return Object.fromEntries(new FormData(event.currentTarget)) as Fields;
};
const Openings = createContext<Record<number, Job>>({});
function Opening({ id }: { id: number }) {
  const job = useContext(Openings)[id];
  return (
    <>
      <Link className="action" href={"/jobs/" + id} prefetch={false}>
        {job ? job.title + " · " + job.company_name : "View opening #" + id} ↗
      </Link>
      {job?.source_name && job.attribution_url && (
        <span className="block text-sm muted">
          <a href={job.attribution_url} target="_blank" rel="noopener noreferrer">
            {job.source_name} ↗
          </a>
          {job.source_url?.startsWith("https://devglobaljobs.com/") && (
            <>
              {" "}
              ·{" "}
              <a href="https://devglobaljobs.com" target="_blank" rel="noopener noreferrer">
                Powered by Dev Global Jobs
              </a>
            </>
          )}
        </span>
      )}
    </>
  );
}
function download(name: string, data: unknown) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = name + ".json";
  a.click();
  URL.revokeObjectURL(url);
}
export default function Workspace({ job }: { job?: number }) {
  const [user, setUser] = useState<User | null>();
  const [tab, setTab] = useState(job ? "Tracker" : "Resume");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [analysis, setAnalysis] = useState<Analysis>();
  const [mode, setMode] = useState<keyof typeof passphraseHints>("login");
  useEffect(() => {
    let alive = true;
    request<User | null>(base + "/session")
      .then((u) => {
        if (alive) setUser(u);
      })
      .catch((e) => {
        if (alive) {
          setUser(null);
          if (e.status !== 401) setMessage("Account service unavailable.");
        }
      });
    return () => {
      alive = false;
    };
  }, []);
  async function send(path: string, data: unknown = {}, method = "POST") {
    if (busy) return;
    setBusy(true);
    setMessage("");
    try {
      const result = await request<Analysis>(base + path, { method, body: JSON.stringify(data) });
      if (path === "/passphrase" || path === "/logout" || path === "/erase") {
        setUser(null);
        setOpenings({});
        setAnalysis(undefined);
        setTab("Resume");
        setMode("login");
        setMessage(path === "/erase" ? "Account deleted." : "Signed out.");
      } else {
        if (path === "/analysis") setAnalysis(result);
        if (path.startsWith("/auth/")) {
          setOpenings({});
          setAnalysis(undefined);
        }
        if (path === "/profile") setAnalysis(undefined);
        setUser(await request<User>(base + "/me"));
        setMessage(
          path === "/analysis"
            ? "Comparison ready."
            : path.startsWith("/auth/")
              ? "Signed in on this device."
              : "Updated on this device.",
        );
      }
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        setUser(null);
        setOpenings({});
        setAnalysis(undefined);
      }
      setMessage(e instanceof Error ? e.message : "Unable to save.");
    } finally {
      setBusy(false);
    }
  }
  const [openings, setOpenings] = useState<Record<number, Job>>({});
  useEffect(() => {
    const ids = user
      ? Array.from(
          new Set([
            ...(job ? [job] : []),
            ...user.alerts,
            ...(analysis?.recommendations.map((x) => x.job_id) || []),
            ...user.tracking.filter((x) => x.available).map((x) => x.job_id),
          ]),
        ).slice(0, 50)
      : [];
    if (!ids.length) return;
    let alive = true;
    const params = new URLSearchParams({ size: "50" });
    ids.forEach((id) => params.append("ids", String(id)));
    request<Page<Job>>("/api/v1/jobs?" + params)
      .then((r) => {
        if (alive) setOpenings(Object.fromEntries(r.items.map((x) => [x.id, x])));
      })
      .catch(() => {
        if (alive) setOpenings({});
      });
    return () => {
      alive = false;
    };
  }, [job, user, analysis]);
  useEffect(() => {
    if (!user?.profile.notify || tab !== "Alerts" || busy) return;
    let active = true;
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible")
        request<User | null>(base + "/session")
          .then((u) => {
            if (active) setUser(u);
          })
          .catch(() => {});
    }, 60000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [tab, user?.profile.notify, busy]);

  if (user === undefined) return <div className="wrap view">Loading local account…</div>;
  const p = user?.profile;
  const access = user?.access;
  const sections = [
    "Resume",
    "Compare",
    "Tracker",
    "Alerts",
    "Sandbox",
    "Support",
    "Hiring",
    "Account",
    ...(user?.operator ? ["Office"] : []),
  ];
  const receipt = (o: Order) => ({
    type: "Simulation only",
    invoice: o.id,
    plan: o.plan,
    amount: amount(o.amount),
    issued: dates(o.created_at),
    until: dates(o.until),
    refunded: dates(o.refunded_at),
  });
  return (
    <Openings.Provider value={openings}>
      <div className="wrap view career">
        <div className="controls justify-between">
          <h1>My career</h1>
          {user && (
            <button className="btn" onClick={() => send("/logout")}>
              Sign out
            </button>
          )}
        </div>
        {message && (
          <p role="status" className="notice">
            {message}
          </p>
        )}
        {!user || !p || !access ? (
          <div className="panel max-w-xl">
            <h2>{mode === "login" ? "Sign in" : "Create an account"}</h2>
            <p className="muted">
              Local accounts stay on this computer. Use a unique passphrase. Email ownership is unverified and
              no email is sent.
            </p>
            <form onSubmit={(e) => send("/auth/" + mode, fields(e))}>
              <label>
                Email
                <input className="field" type="email" name="email" required autoComplete="username" />
              </label>
              <label>
                Passphrase · 12 or more characters
                <input
                  className="field"
                  type="password"
                  name="passphrase"
                  minLength={12}
                  maxLength={200}
                  required
                  autoComplete={passphraseHints[mode]}
                />
              </label>
              {mode === "register" && <label>Local referral code (optional)
                <input className="field" name="invite" maxLength={32} autoComplete="off"/>
              </label>}
              <div className="controls">
                <button disabled={busy} className="btn primary">
                  {mode === "login" ? "Sign in" : "Register locally"}
                </button>
                <button
                  type="button"
                  className="action"
                  onClick={() => setMode(mode === "login" ? "register" : "login")}
                >
                  {mode === "login" ? "Create account" : "Back to sign in"}
                </button>
              </div>
            </form>
          </div>
        ) : (
          <>
            <p className="muted">
              {user.email} · {title(access.plan)} · {access.remaining} of {access.analysis_limit} daily
              comparisons left
            </p>
            <nav aria-label="Career tools">
              {sections.map((label) => (
                <button
                  key={label}
                  aria-pressed={tab === label}
                  onClick={() => {
                    setTab(label);
                    setMessage("");
                  }}
                >
                  {label}
                </button>
              ))}
            </nav>
            {tab === "Resume" && (
              <>
                <form className="panel" onSubmit={(e) => send("/profile", { ...p, ...fields(e) }, "PUT")}>
                  <h2>Build your resume</h2>
                  <p className="muted">
                    Save only information you want kept in the local database and its backups.
                  </p>
                  <label>
                    Full name
                    <input className="field" name="name" defaultValue={p.name} />
                  </label>
                  <label>
                    Target role
                    <input className="field" name="goal" defaultValue={p.goal} />
                  </label>
                  {(["summary", "skills", "experience", "education", "projects", "achievements", "certifications", "languages"] as const).map((key) => (
                    <label key={key}>
                      {title(key)}
                      <textarea className="field" name={key} defaultValue={p[key]} />
                    </label>
                  ))}
                  <label>
                    Template
                    <select className="field" name="template" defaultValue={p.template}>
                      <option value="classic">Experience first</option>
                      <option value="skills">Skills first</option>
                    </select>
                  </label>
                  <div className="controls">
                    <button className="btn primary" disabled={busy}>
                      Save resume
                    </button>
                    <button className="btn" type="button" onClick={() => window.print()}>
                      Print saved resume / PDF
                    </button>
                    <a className="action" href={base + "/resume.docx"}>
                      Download saved DOCX
                    </a>
                  </div>
                </form>
                <article className="panel paper">
                  <h2>{p.name}</h2>
                  <p>{user.email}</p>
                  <p>{p.goal}</p>
                  {(p.template === "skills"
                    ? (["summary", "skills", "experience", "education", "projects", "achievements", "certifications", "languages"] as const)
                    : (["summary", "experience", "education", "skills", "projects", "achievements", "certifications", "languages"] as const)
                  ).map(
                    (k) =>
                      p[k] && (
                        <div key={k}>
                          <h3>{title(k)}</h3>
                          {p[k]}
                        </div>
                      ),
                  )}
                </article>
              </>
            )}
            {tab === "Compare" && (
              <section className="panel">
                <h2>Compare your resume</h2>
                <p className="muted">
                  Local text analysis uses the saved resume. Keyword overlap measures shared words. It cannot
                  predict hiring outcomes or an employer’s ATS score.
                </p>
                <form onSubmit={(e) => send("/analysis", fields(e))}>
                  <label>
                    Role
                    <input className="field" name="role" defaultValue={p.goal} required />
                  </label>
                  <label>
                    Job description
                    <textarea
                      className="field"
                      name="description"
                      minLength={12}
                      maxLength={12000}
                      required
                    />
                  </label>
                  <button className="btn primary" disabled={busy}>
                    Compare locally
                  </button>
                </form>
                {analysis && (
                  <>
                    <h3>{analysis.coverage}% keyword overlap · {analysis.words} resume words</h3>
                    {analysis.checks.map(c=><p key={c}>{c}</p>)}
                    <p>Matches · {analysis.matched.join(", ") || "None"}</p>
                    <p>Review these words · {analysis.gaps.join(", ") || "None"}</p>
                    <p>Missing resume sections · {analysis.missing_sections.join(", ") || "None"}</p>
                    {analysis.examples.length>0 && <><h3>Relevant lines from your resume</h3>
                      {analysis.examples.map(line=><blockquote key={line} className="border-l-2 pl-3">{line}</blockquote>)}</>}
                    <h3>Related jobs</h3>
                    <p className="muted">
                      TF-IDF similarity gives more weight to distinctive terms across up to 2,000 recent openings.
                    </p>
                    {analysis.recommendations.map((r) => (
                      <p key={r.job_id}>
                        <Opening id={r.job_id} /> · {r.score}% similarity · {r.reasons.join(", ")}
                      </p>
                    ))}
                    {!analysis.recommendations.length && <p>No matching keywords yet.</p>}
                    <h3>Practice plan</h3>
                    {analysis.roadmap.map((line) => (
                      <p key={line}>{line}</p>
                    ))}
                    <h3>Interview practice</h3>
                    {analysis.questions.map((q) => (
                      <Practice question={q} key={q}/>
                    ))}
                    <label>
                      Cover letter draft · review before use
                      <textarea
                        className="field"
                        key={analysis.letter}
                        defaultValue={analysis.letter}
                        rows={10}
                      />
                    </label>
                  </>
                )}
              </section>
            )}
            {tab === "Tracker" && (
              <section className="panel">
                <h2>Application tracker</h2>
                <p>Save openings here from their detail pages. Interview times use your local clock.</p>
                {job && !user.tracking.some((r) => r.job_id === job) && (
                  <div className="controls">
                    <Opening id={job} />
                    <button
                      className="btn primary"
                      onClick={() => send("/tracker", { job_id: job, stage: "saved" }, "PUT")}
                    >
                      Save to tracker
                    </button>
                  </div>
                )}
                {!user.tracking.length && !job && (
                  <Link className="action" href="/jobs">
                    Find an opening
                  </Link>
                )}
                {user.tracking.map((r) => (
                  <div key={r.job_id} className="entry">
                    {r.available ? <Opening id={r.job_id} /> : <strong>Opening no longer available</strong>}
                    {r.reminder && <p>Closing within three days</p>}
                    {r.interview && <p>Interview · {dates(r.interview)}</p>}
                    {r.available && (
                      <form
                        onSubmit={(e) => {
                          const v = fields(e);
                          void send(
                            "/tracker",
                            {
                              job_id: r.job_id,
                              stage: v.stage,
                              notes: v.notes,
                              interview: v.interview
                                ? new Date(v.interview).toISOString()
                                : r.interview && !v.clear
                                  ? r.interview + "Z"
                                  : "",
                            },
                            "PUT",
                          );
                        }}
                      >
                        <label>
                          Progress
                          <select className="field" name="stage" defaultValue={r.stage}>
                            {["saved", "applied", "interview", "offer", "closed"].map((s) => (
                              <option value={s} key={s}>
                                {title(s)}
                              </option>
                            ))}
                          </select>
                        </label>
                        <label>
                          Set interview
                          <input className="field" type="datetime-local" name="interview" />
                        </label>
                        {r.interview && (
                          <><label>
                            <input type="checkbox" name="clear" /> Clear interview time
                          </label>
                          <a className="action" download={"interview-"+r.job_id+".ics"}
                            href={meeting(r.job_id,r.interview)}>Download interview reminder</a></>
                        )}
                        <label>
                          Notes
                          <input className="field" name="notes" defaultValue={r.notes} />
                        </label>
                        <button className="btn">Update tracker</button>
                      </form>
                    )}
                    <button
                      className="action mt-2"
                      onClick={() => send("/tracker", { job_id: r.job_id, stage: "remove" }, "PUT")}
                    >
                      Remove from tracker
                    </button>
                  </div>
                ))}
              </section>
            )}
            {tab === "Alerts" && (
              <section className="panel">
                <h2>Local alerts</h2>
                <form
                  onSubmit={(e) => {
                    const v = fields(e);
                    void send("/profile", { ...p, alerts: v.alerts, alert_country:v.alert_country, alert_remote:!!v.alert_remote, government_alerts: !!v.government_alerts, alert_district: v.alert_district, notify: !!v.notify }, "PUT");
                  }}
                >
                  <label>
                    Job title contains
                    <input className="field" name="alerts" defaultValue={p.alerts} />
                  </label>
                  <label>Country code
                    <input className="field" name="alert_country" placeholder="Any country" pattern="[A-Za-z]{2}" maxLength={2} defaultValue={p.alert_country}/>
                  </label>
                  <label><input type="checkbox" name="alert_remote" defaultChecked={p.alert_remote}/> Remote only</label>
                  <label>
                    <input type="checkbox" name="government_alerts" defaultChecked={p.government_alerts} /> Indian government notices only
                  </label>
                  <label>District for government notices (optional)
                    <input className="field" name="alert_district" defaultValue={p.alert_district} maxLength={100} />
                  </label>
                  <label>
                    <input type="checkbox" name="notify" defaultChecked={p.notify} /> Enable in-app matches
                    and closing reminders
                  </label>
                  <button className="btn primary">Save preferences</button>
                </form>
                <p>Matches refresh every minute while this tab is visible. Nothing is sent externally.</p>
                {user.alerts.map((id) => (
                  <p key={id}>
                    <Opening id={id} />
                  </p>
                ))}
                {user.tracking
                  .filter((r) => r.reminder)
                  .map((r) => (
                    <p key={r.job_id}>
                      Closing soon · <Opening id={r.job_id} />
                    </p>
                  ))}
              </section>
            )}
            {tab === "Sandbox" && (
              <section className="panel">
                <h2>Subscription sandbox</h2>
                <p>
                  Simulation only. No bank, card, payment provider or automatic charge. Each renewal adds 30
                  days.
                </p>
                <p>
                  Current plan · {title(access.plan)}{" "}
                  {access.plan !== "free" && "until " + dates(access.until)}
                </p>
                {!access.trial_used && access.plan === "free" && (
                  <button className="btn" onClick={() => send("/trial")}>
                    Start 24-hour Premium trial
                  </button>
                )}
                <form onSubmit={(e) => send("/sandbox", { ...fields(e), reference: crypto.randomUUID() })}>
                  <label>
                    Simulated plan
                    <select name="plan" className="field">
                      <option value="premium">Premium · ₹200</option>
                      <option value="pro">Premium Pro · ₹499</option>
                    </select>
                  </label>
                  <label>
                    Coupon
                    <input name="coupon" className="field" placeholder="LOCAL10 for 10% off" />
                  </label>
                  <button className="btn primary" disabled={busy}>
                    Simulate purchase or renewal
                  </button>
                </form>
                {user.orders.map((o) => (
                  <div className="entry" key={o.id}>
                    <p>
                      Simulation #{o.id} · {o.plan} · {amount(o.amount)} · {dates(o.created_at)}
                    </p>
                    <div className="controls">
                      <button className="action" onClick={() => download("simulation-" + o.id, receipt(o))}>
                        Invoice JSON
                      </button>
                      {o.refunded_at
                        ? "Refunded"
                        : o.until === access.until &&
                          access.plan !== "free" && (
                            <button className="btn" onClick={() => send("/sandbox/" + o.id + "/refund")}>
                              Simulate refund
                            </button>
                          )}
                    </div>
                  </div>
                ))}
              </section>
            )}
            {tab === "Support" && (
              <section className="panel">
                <h2>Local support</h2>
                <form onSubmit={(e) => send("/support", fields(e))}>
                  <label>
                    Subject
                    <input name="subject" className="field" required />
                  </label>
                  <label>
                    Question
                    <textarea name="message" className="field" required />
                  </label>
                  <button className="btn primary">Open local case</button>
                </form>
                {user.cases.map((c) => (
                  <div className="entry" key={c.id}>
                    <strong>
                      {c.subject} · {c.stage}
                    </strong>
                    <p>{c.message}</p>
                    <p>{c.response}</p>
                  </div>
                ))}
              </section>
            )}
            {tab === "Hiring" && <HiringPanel operator={user.operator} />}
            {tab === "Office" && user.operator && <><Office /><Operations /></>}
            {tab === "Compare" && <Salary />}
            {tab === "Account" && <CareerSecurity onRotate={e=>void send("/passphrase",fields(e))} busy={busy}/>}
            {tab === "Account" && (
              <section className="panel">
                <h2>Privacy and account</h2>
                <p>Export your profile, tracked references, preferences, cases and simulated orders.</p>
                <button className="btn" onClick={() => download("my-account", user)}>
                  Download account JSON
                </button>
                <details className="mt-6">
                  <summary>Delete local account</summary>
                  <p>
                    This removes your live account data and sessions. Existing offline backups are retained.
                  </p>
                  <form
                    onSubmit={(e) => {
                      const v = fields(e);
                      if (confirm("Permanently delete this local account?"))
                        void send("/erase", { email: user.email, ...v });
                    }}
                  >
                    <label>
                      Confirm passphrase
                      <input name="passphrase" className="field" type="password" required />
                    </label>
                    <button className="btn">Delete my account</button>
                  </form>
                </details>
              </section>
            )}
          </>
        )}
      </div>
    </Openings.Provider>
  );
}
