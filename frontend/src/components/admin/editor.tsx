"use client";
import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import { request, title, type Page } from "@/lib/data";
import { api, type Field, type Module, type Row, type Value } from "./catalog";

function Lookup({ field, value }: { field: Field; value: Value }) {
  const [query, setQuery] = useState("");
  const [options, setOptions] = useState<Row[]>([]);
  const [failure, setFailure] = useState(false);
  const [picked, setPicked] = useState(String(value || ""));
  const path = field.type === "company" ? "companies" : "sources";
  useEffect(() => {
    let active = true;
    const timeout = setTimeout(async () => {
      try {
        const data = await request<Page<Row>>(api + path + "?size=25&q=" + encodeURIComponent(query));
        if (active) {
          setOptions(data.items);
          setFailure(false);
        }
      } catch {
        if (active) setFailure(true);
      }
    }, 150);
    return () => {
      active = false;
      clearTimeout(timeout);
    };
  }, [query, path]);
  return (
    <div className="lookup">
      <input
        aria-label={"Find " + field.name}
        type="search"
        placeholder="Filter by name"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />
      <select
        aria-label={field.name}
        name={field.key}
        value={picked}
        onChange={(e) => setPicked(e.target.value)}
        required
      >
        <option value="">
          {failure
            ? "Could not load options"
            : options.length
              ? "Select…"
              : "No matches — add a record first"}
        </option>
        {picked && !options.some((r) => String(r.id) === picked) && (
          <option value={picked}>Selected ID {picked}</option>
        )}
        {options.map((r) => (
          <option key={String(r.id)} value={String(r.id)}>
            #{r.id} · {r.name}
          </option>
        ))}
      </select>
    </div>
  );
}

function Control({ field: f, value }: { field: Field; value: Value }) {
  const props = {
    name: f.key,
    required: !f.optional,
    defaultValue: f.type === "date" ? String(value ?? "").slice(0, 10) : String(value ?? ""),
    placeholder: f.placeholder,
  };
  if (f.type === "checkbox")
    return (
      <label className="check">
        <input name={f.key} type="checkbox" defaultChecked={Boolean(value)} />
        {f.name}
      </label>
    );
  if (f.type === "company" || f.type === "source")
    return (
      <div className="resource-control">
        {f.name}
        <Lookup field={f} value={value} />
      </div>
    );
  return (
    <label>
      {f.name}
      {f.optional ? " (optional)" : ""}
      {f.options ? (
        <select {...props}>
          {f.options.map((s) => (
            <option key={s} value={s}>
              {title(s)}
            </option>
          ))}
        </select>
      ) : f.type === "long" ? (
        <textarea rows={4} {...props} />
      ) : (
        <input
          {...props}
          type={f.type || "text"}
          min={f.key === "page_size" || f.key === "priority" || f.key === "vacancy_count" || f.key === "rate_limit_rpm" ? 1 : f.key === "scan_frequency_minutes" ? 5 : 0}
          max={f.key === "page_size" ? 50 : f.key === "priority" ? 100 : f.key === "rate_limit_rpm" ? 120 : undefined}
          maxLength={f.key === "country" ? 2 : undefined}
          placeholder={f.type === "url" ? "https://" : f.placeholder}
        />
      )}
    </label>
  );
}

export function Editor({
  mod,
  row,
  onClose,
  onSave,
}: {
  mod: Module;
  row: Row;
  onClose: () => void;
  onSave: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const settings = mod.slug === "settings";
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const payload: Row = {};
    for (const f of mod.fields || []) {
      const value = String(values.get(f.key) || "").trim();
      if (f.key === "posted_at" && value && value === String(row.posted_at ?? "").slice(0, 10)) {
        payload[f.key] = row.posted_at;
      } else if (f.type === "checkbox") {
        payload[f.key] = values.has(f.key);
      } else if (f.type === "number" || f.type === "company" || f.type === "source") {
        payload[f.key] = value === "" && f.optional ? null : Number(value);
      } else if (f.type === "date" && !value) {
        payload[f.key] = null;
      } else if (f.optional && value === "" && f.key !== "description") {
        payload[f.key] = null;
      } else {
        payload[f.key] = value;
      }
    }
    if (
      row.id &&
      mod.slug === "jobs" &&
      !confirm("Return this job to verification? It will leave public search and the publishing queue.")
    )
      return;
    if (settings && payload.auto_publish && !row.auto_publish &&
        !confirm("Allow scheduled publishing only for jobs that pass every evidence check? Automation must be enabled separately.")) return;
    setBusy(true);
    setError("");
    try {
      await request(api + mod.slug + (row.id && !settings ? "/" + row.id : ""), {
        method: row.id || settings ? "PUT" : "POST",
        body: JSON.stringify(payload),
      });
      onSave();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save.");
      setBusy(false);
    }
  }
  return (
    <dialog className="editor panel" ref={ref} onCancel={onClose}>
      <div className="section-head">
        <h2>{settings ? "Settings" : row.id ? "Edit #" + row.id : mod.add}</h2>
        <button className="icon-btn" onClick={onClose} aria-label="Close">
          <X size={20} />
        </button>
      </div>
      <p className="mb-5">{mod.description}</p>
      <form className="fields" onSubmit={submit}>
        {mod.fields?.map((f) => (
          <Control key={f.key} field={f} value={row[f.key] ?? f.initial ?? null} />
        ))}
        {error && (
          <p role="alert" className="accent">
            {error}
          </p>
        )}
        <div className="flex gap-3">
          <button className="btn primary" disabled={busy}>
            {busy ? "Saving…" : "Save"}
          </button>
          <button type="button" className="btn" onClick={onClose}>
            Cancel
          </button>
        </div>
      </form>
    </dialog>
  );
}
