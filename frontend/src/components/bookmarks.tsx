"use client";
import { useSyncExternalStore } from "react";
import { Bookmark } from "lucide-react";

const key = "jf-saved";
function subscribe(fn: () => void) {
  window.addEventListener("storage", fn);
  return () => window.removeEventListener("storage", fn);
}
function get() {
  try {
    return localStorage.getItem(key) || "[]";
  } catch {
    return "[]";
  }
}
export function useBookmarks() {
  const data = useSyncExternalStore(subscribe, get, () => null);
  if (data === null) return null;
  try {
    const result: number[] = JSON.parse(data);
    return result.filter((x) => Number.isSafeInteger(x) && x > 0).slice(0, 50);
  } catch {
    return [];
  }
}
export function BookmarkButton({ id }: { id: number }) {
  const ids = useBookmarks() || [];
  const saved = ids.includes(id);
  function toggle() {
    if (!saved && ids.length >= 50) {
      alert("Remove a saved job before saving more than 50.");
      return;
    }
    try {
      localStorage.setItem(key, JSON.stringify(saved ? ids.filter((i) => i !== id) : [id, ...ids]));
      window.dispatchEvent(new Event("storage"));
    } catch {
      alert("Enable browser storage to save jobs.");
    }
  }
  return (
    <button
      className={"icon-btn " + (saved ? "accent" : "")}
      aria-label={saved ? "Remove saved job" : "Save job"}
      aria-pressed={saved}
      onClick={toggle}
    >
      <Bookmark size={21} fill={saved ? "currentColor" : "none"} />
    </button>
  );
}
