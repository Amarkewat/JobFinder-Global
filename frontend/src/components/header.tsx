"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useContext, useEffect, useRef, useState } from "react";
import { Bookmark, ChevronDown, Menu, Moon, Sun, X } from "lucide-react";
import { categories, categoriesPath, label } from "@/lib/data";
import { ToggleTheme } from "./theme-provider";

export function Brand() {
  return (
    <Link href="/" className="brand" aria-label="JobFinder Global home">
      <svg viewBox="0 0 40 40" width="39" height="39" aria-hidden="true">
        <rect x="1" y="1" width="38" height="38" rx="12" fill="#f46026" />
        <g stroke="white" strokeWidth="2" fill="none" strokeLinejoin="round">
          <path d="M15 14v-2a3 3 0 013-3h4a3 3 0 013 3v2" />
          <rect x="8" y="14" width="24" height="17" rx="4" />
          <path d="M8 19q12 8 24 0M20 21v4" strokeLinecap="round" />
        </g>
      </svg>
      <span>
        JobFinder<span className="brand-global"> Global</span>
      </span>
    </Link>
  );
}

function Navigation({ path }: { path: string }) {
  const toggleTheme = useContext(ToggleTheme);
  const [open, setOpen] = useState(false);
  const [jobs, setJobs] = useState(false);
  const header = useRef<HTMLElement>(null);
  function close() {
    setOpen(false);
    setJobs(false);
  }
  useEffect(() => {
    const click = (e: PointerEvent) => {
      if (!header.current?.contains(e.target as Node)) close();
    };
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
    };
    document.addEventListener("pointerdown", click);
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("pointerdown", click);
      document.removeEventListener("keydown", key);
    };
  }, []);
  return (
    <header ref={header} className={"site-header " + (path === "/" ? "on-hero" : "")}>
      <div className="wrap header-inner">
        <Brand />
        <nav
          className={open ? "open" : ""}
          aria-label="Main"
          onClick={(e) => {
            if ((e.target as Element).closest("a")) close();
          }}
        >
          <Link className={path === "/" ? "active" : ""} href="/">
            Home
          </Link>
          <div className="nav-menu">
            <button
              className={path.startsWith("/jobs") || path.endsWith("-jobs") ? "active" : ""}
              onClick={() => setJobs(!jobs)}
              aria-expanded={jobs}
            >
              Jobs <ChevronDown size={15} />
            </button>
            {jobs && (
              <div className="menu-list">
                <Link href="/account">My career</Link>
                <Link href="/guides">Career guides</Link>
                <Link href="/jobs">All jobs</Link>
                <Link href="/jobs?recent_days=1">Posted today</Link>
                <Link href="/jobs?recent_days=1&date_basis=discovered">Discovered today</Link>
                <Link href="/jobs?recent_days=7">Last 7 days</Link>
                <Link href="/internships">Internships</Link>
                <Link href="/experienced-jobs">Experienced jobs</Link>
                {categories.map((c) => (
                  <Link key={c} href={categoriesPath(c)}>
                    {label(c)}
                  </Link>
                ))}
                <Link href="/external-search">External search platforms</Link>
              </div>
            )}
          </div>
          {["Companies", "Pricing", "About"].map((text) => (
            <Link
              key={text}
              className={path.startsWith("/" + text.toLowerCase()) ? "active" : ""}
              href={"/" + text.toLowerCase()}
            >
              {text}
            </Link>
          ))}
        </nav>
        <div className="flex items-center gap-3">
          <button aria-label="Toggle dark mode" className="icon-btn glass" onClick={toggleTheme}>
            <Moon className="moon" size={19} />
            <Sun className="sun" size={19} />
          </button>
          <Link href="/saved" className="glass saved-link" aria-label="Saved jobs">
            <Bookmark size={18} />
            <span>Saved jobs</span>
          </Link>
          <button
            className="menu-btn icon-btn"
            aria-label="Toggle navigation"
            aria-expanded={open}
            onClick={() => setOpen(!open)}
          >
            {open ? <X /> : <Menu />}
          </button>
        </div>
      </div>
    </header>
  );
}

export function Header() {
  const path = usePathname();
  return <Navigation key={path} path={path} />;
}
