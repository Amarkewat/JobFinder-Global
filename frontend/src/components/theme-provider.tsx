"use client";

import { useServerInsertedHTML } from "next/navigation";
import { createContext, useEffect, useRef, useState, useSyncExternalStore } from "react";

const key = "jf-theme";
const query = "(prefers-color-scheme: dark)";
type Preference = "light" | "dark" | "system";

function readPreference(): Preference {
  if (typeof window === "undefined") return "system";
  try {
    const value = window.localStorage.getItem(key);
    if (value === "light" || value === "dark") return value;
  } catch {
    // Private browsing can disable storage. The system setting still works.
  }
  return "system";
}

function subscribeSystem(notify: () => void) {
  const media = window.matchMedia(query);
  media.addEventListener("change", notify);
  return () => media.removeEventListener("change", notify);
}

// Hydrate what was actually painted. React then checks the live preference in
// case the OS theme or storage changed while the client bundle was loading.
function initialDark() {
  return typeof document !== "undefined" && document.documentElement.classList.contains("dark");
}

// Run during HTML parsing, even if the client bundles have not arrived yet.
const initialTheme = `(() => {
  let value;
  try { value = localStorage.getItem("${key}"); } catch {}
  if (value === "dark" || (value !== "light" && matchMedia("${query}").matches)) {
    document.documentElement.classList.add("dark");
  }
})();`;

export const ToggleTheme = createContext<() => void>(() => {});

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  // Next can flush a streamed document in several chunks. Insert this only
  // once on the server, outside the tree React mounts on client navigations.
  const inserted = useRef(false);
  useServerInsertedHTML(() => {
    if (inserted.current) return null;
    inserted.current = true;
    return <script id="jf-initial-theme">{initialTheme}</script>;
  });

  const [preference, setPreference] = useState(readPreference);
  const dark = useSyncExternalStore(
    subscribeSystem,
    () => preference === "dark" || (preference === "system" && window.matchMedia(query).matches),
    initialDark,
  );

  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key === key || event.key === null) setPreference(readPreference());
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  function toggle() {
    const next = dark ? "light" : "dark";
    setPreference(next);
    try {
      window.localStorage.setItem(key, next);
    } catch {
      // Keep the current tab usable even when persistence is unavailable.
    }
  }

  return (
    <html lang="en" className={dark ? "dark" : undefined}>
      <ToggleTheme.Provider value={toggle}>{children}</ToggleTheme.Provider>
    </html>
  );
}
