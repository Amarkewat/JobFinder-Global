"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowUpRight, Globe2, Plus, RefreshCw } from "lucide-react";
import { request, title, type Page } from "@/lib/data";
import { actions, api, modules, states, type Module, type Row, type Value } from "./catalog";
import { Editor } from "./editor";

function display(value: Value) {
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "string" && /^\d{4}-\d\d-\d\dT\d\d:/.test(value))
    return value.slice(0, 16).replace("T", " ") + " UTC";
  return value ?? "—";
}

function Properties({ row }: { row: Row }) {
  return (
    <dl className="properties">
      {Object.entries(row).map(([key, value]) => (
        <div key={key}>
          <dt>{title(key)}</dt>
          <dd>
            {typeof value === "string" &&
            /^https:\/\//.test(value) &&
            ["url", "apply_url", "website", "evidence_url"].includes(key) ? (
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
  return (
    <div className="metrics">
      {[...modules, { slug: "jobs", name: "Live openings", icon: Globe2, stat: "published" }].map(
        (m) =>
          m.stat && (
            <Link className="panel metric" key={m.stat} href={"/admin/" + m.slug}>
              <m.icon size={22} />
              <strong>{data[m.stat]}</strong>
              <span>{m.stat === "career_sites" ? "Career sites" : m.name}</span>
            </Link>
          ),
      )}
    </div>
  );
}

type Entry = Row | { job: Row; queued_at: string };
type Change = (url: string, method: "POST" | "DELETE", question?: string) => void;

function RecordView({
  mod,
  entry,
  edit,
  change,
  saving,
}: {
  mod: Module;
  entry: Entry;
  edit: (row: Row) => void;
  change: Change;
  saving: boolean;
}) {
  const [policy, setPolicy] = useState<Row>();
  const row = ("job" in entry ? entry.job : entry) as Row;
  const slug = mod.slug;
  const deletable = (mod.add && !mod.immutable && slug !== "jobs") || slug === "messages";
  const heading =
    row.name ||
    row.title ||
    row.host ||
    row.email ||
    row.url ||
    (row.source_id ? "Source #" + row.source_id : "Record");
  const label =
    row.state || row.result || (row.enabled !== undefined ? (row.enabled ? "Enabled" : "Disabled") : "");
  const path = api + slug + "/" + row.id;
  async function check() {
    try {
      setPolicy(await request<Row>(path + "/policy"));
    } catch {
      setPolicy({ status: "Could not load policy" });
    }
  }
  return (
    <article className="panel record">
      <div className="flex flex-wrap justify-between gap-2 items-start">
        <h3>
          {heading} <small className="muted">#{row.id}</small>
        </h3>
        {label && <span className="tag">{title(String(label))}</span>}
      </div>
      {entry.queued_at && <p>Queued {display(entry.queued_at)}</p>}
      {row.state && (
        <p>
          Company #{row.company_id} · Source #{row.source_id} · {row.location} · {row.country}
        </p>
      )}
      {slug === "permissions" && (
        <p>
          Collection {display(row.collection_allowed)} · Reuse {display(row.reuse_allowed)} · Expires{" "}
          {display(row.expires_on)}
        </p>
      )}
      {slug === "blocks" && <p>{row.reason}</p>}
      {slug === "scans" && (
        <p>
          {row.found} found · {display(row.created_at)}
        </p>
      )}
      <details>
        <summary>View details</summary>
        <Properties row={row} />
      </details>
      {policy && <Properties row={policy} />}
      <div className="flex items-center gap-2 flex-wrap">
        {row.state &&
          actions[String(row.state)]?.map((action, i) => (
            <button
              key={action}
              disabled={saving}
              className={"btn " + (i === 0 ? "primary" : "")}
              onClick={() =>
                change(
                  api + "jobs/" + row.id + "/" + action,
                  "POST",
                  action === "enqueue"
                    ? undefined
                    : action === "verify"
                      ? "Have you verified this role, the application URL and permission to publish?"
                      : title(action) + " this vacancy?",
                )
              }
            >
              {action === "enqueue" ? "Add to queue" : title(action)}
            </button>
          ))}
        {slug === "sources" && (
          <button className="btn" onClick={check}>
            Check policy
          </button>
        )}
        {mod.add && !mod.immutable && (
          <button className="btn" onClick={() => edit(row)}>
            Edit
          </button>
        )}
        {deletable && (
          <button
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
  const [search, setSearch] = useState("");
  const [edit, setEdit] = useState<Row | null>(null);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState("");
  const [loaded, setLoaded] = useState<{ key: string; data?: Row | Page<Entry>; error?: string }>();
  const single = ["", "health", "settings"].includes(slug);
  const url =
    slug === "health"
      ? "/api/health"
      : api +
        (mod.path || slug || "stats") +
        (single
          ? ""
          : "?" +
            new URLSearchParams({
              page: String(page),
              size: "10",
              ...(search ? { q: search } : {}),
              ...(state ? { state } : {}),
            }));
  const key = url + "@" + version;
  const current = loaded?.key === key ? loaded : undefined;
  const collection = single ? undefined : (current?.data as Page<Entry> | undefined);
  const row = single ? (current?.data as Row | undefined) : undefined;
  useEffect(() => {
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
  }, [key, url]);
  function refresh(message = "") {
    setEdit(null);
    setNotice(message);
    setVersion((x) => x + 1);
  }
  async function change(url: string, method: "POST" | "DELETE", question?: string) {
    if (question && !confirm(question)) return;
    setSaving(true);
    try {
      await request(url, { method, body: method === "POST" ? "{}" : undefined });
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
        {slug === "verification" && (
          <div className="control-bar">
            {["pending", "verified"].map((s) => (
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
        {!current ? (
          <p className="mt-6">Loading…</p>
        ) : current.error ? (
          <p className="notice" role="alert">
            {current.error} Check the API and refresh.
          </p>
        ) : null}
        {row &&
          (!slug ? (
            <Overview data={row} />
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
