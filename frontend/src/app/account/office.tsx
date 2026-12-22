"use client";

import { useEffect, useState } from "react";
import { request } from "@/lib/data";

type Draft = {
  id: number;
  slug: string;
  title: string;
  topic: string;
  body: string;
  stage: string;
  release?: string;
};
type Board = {
  articles: Draft[];
  members: { id: number; email: string; disabled: boolean; plan: string }[];
  cases: {
    id: number;
    member_id: number;
    subject: string;
    message: string;
    response: string;
    stage: string;
  }[];
  accounts: number;
  trials: number;
  customers: number;
  simulated_paise: number;
};
const root = "/api/v1/member/office";
export function Office() {
  const [board, setBoard] = useState<Board>();
  const [draft, setDraft] = useState<Draft>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    request<Board>(root)
      .then(setBoard)
      .catch(() => setError("Office access unavailable."));
  }, []);
  async function save(path: string, data: unknown = {}, method = "POST") {
    setBusy(true);
    try {
      await request(root + path, { method, body: JSON.stringify(data) });
      setBoard(await request<Board>(root));
      setError("");
      if (path === "/article") setDraft(undefined);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div>
      {error && <p role="alert">{error}</p>}
      {board && (
        <>
          <section className="panel">
            <h2>Local activity</h2>
            <p>
              {board.accounts} accounts · {board.trials} trials · {board.customers} simulated buyers
            </p>
            <p>Simulated sales after refunds · ₹{(board.simulated_paise / 100).toFixed(2)}</p>
            <details>
              <summary>Manage local members</summary>
              {board.members.map((m) => (
                <div key={m.id} className="controls entry">
                  <span>
                    #{m.id} {m.email} · {m.plan}
                  </span>
                  <button
                    className="btn"
                    onClick={() => save("/accounts/" + m.id + "/" + (m.disabled ? "enable" : "disable"))}
                  >
                    {m.disabled ? "Enable" : "Disable"}
                  </button>
                </div>
              ))}
            </details>
          </section>
          <section className="panel">
            <h2>Editorial desk</h2>
            <p>
              Use original, reviewed material only. Saving an existing slug returns the guide to draft and
              removes its release.
            </p>
            <form
              key={draft?.slug || "new"}
              onSubmit={(e) => {
                e.preventDefault();
                void save("/article", Object.fromEntries(new FormData(e.currentTarget)), "PUT");
              }}
            >
              <label>
                Title
                <input className="field" name="title" defaultValue={draft?.title} required />
              </label>
              <label>
                URL slug
                <input
                  className="field"
                  name="slug"
                  pattern="[a-z0-9]+(-[a-z0-9]+)*"
                  readOnly={!!draft}
                  defaultValue={draft?.slug}
                  required
                />
              </label>
              <label>
                Topic
                <select name="topic" className="field" defaultValue={draft?.topic}>
                  {["career", "company", "resume", "interview"].map((k) => (
                    <option key={k}>{k}</option>
                  ))}
                </select>
              </label>
              <label>
                Guide text
                <textarea
                  className="field"
                  rows={8}
                  name="body"
                  minLength={40}
                  defaultValue={draft?.body}
                  required
                />
              </label>
              <div className="controls">
                <button className="btn primary" disabled={busy}>
                  Save draft
                </button>
                {draft && (
                  <button type="button" className="action" onClick={() => setDraft(undefined)}>
                    New article
                  </button>
                )}
              </div>
            </form>
            {board.articles.map((a) => (
              <details className="entry" key={a.id}>
                <summary>
                  {a.title} · {a.stage} {a.release && new Date(a.release + "Z").toLocaleString()}
                </summary>
                <p className="whitespace-pre-wrap">{a.body}</p>
                <div className="controls">
                  <button className="btn" onClick={() => setDraft(a)}>
                    Edit
                  </button>
                  {a.stage === "draft" ? (
                    <button className="btn" onClick={() => save("/article/" + a.id, { action: "review" })}>
                      Mark reviewed
                    </button>
                  ) : (
                    <button className="btn" onClick={() => save("/article/" + a.id, { action: "withdraw" })}>
                      Withdraw
                    </button>
                  )}
                </div>
                {a.stage === "reviewed" && (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const at = String(new FormData(e.currentTarget).get("at") || "");
                      void save("/article/" + a.id, {
                        action: "release",
                        release: at ? new Date(at).toISOString() : "",
                      });
                    }}
                  >
                    <label>
                      Local release time · leave blank for immediate release
                      <input className="field" name="at" type="datetime-local" />
                    </label>
                    <button className="btn primary">Release locally</button>
                  </form>
                )}
              </details>
            ))}
          </section>
          <section className="panel">
            <h2>Support inbox</h2>
            {!board.cases.length && <p>No cases.</p>}
            {board.cases.map((c) => (
              <form
                className="entry"
                key={c.id}
                onSubmit={(e) => {
                  e.preventDefault();
                  void save("/cases/" + c.id, Object.fromEntries(new FormData(e.currentTarget)), "PUT");
                }}
              >
                <strong>
                  Member #{c.member_id} · {c.subject}
                </strong>
                <p>{c.message}</p>
                <label>
                  Case progress
                  <select className="field" name="stage" defaultValue={c.stage}>
                    {["open", "reviewing", "resolved"].map((k) => (
                      <option key={k}>{k}</option>
                    ))}
                  </select>
                </label>
                <label>
                  In-app reply
                  <textarea className="field" name="response" defaultValue={c.response} />
                </label>
                <button className="btn" disabled={busy}>
                  Update case
                </button>
              </form>
            ))}
          </section>
        </>
      )}
    </div>
  );
}
