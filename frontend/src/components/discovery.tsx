import Link from "next/link";
import {
  ArrowRight,
  Building2,
  Earth,
  GraduationCap,
  Landmark,
  Laptop,
  MapPin,
  Search,
  WifiOff,
} from "lucide-react";
import {
  categories,
  categoriesPath,
  countryName,
  title,
  type Category,
  type Job,
  type Page,
} from "@/lib/data";
import { BookmarkButton } from "./bookmarks";

const icons = {
  remote: Laptop,
  fresher: GraduationCap,
  government: Landmark,
  private: Building2,
  international: Earth,
};

export function SearchBox({
  keep,
  q = "",
  location = "",
  category,
}: {
  keep?: Record<string,string>;
  q?: string;
  location?: string;
  category?: Category;
}) {
  return (
    <form className="searchbox" action={category ? categoriesPath(category) : "/jobs"} role="search">
      {Object.entries(keep || {}).map(([key,value]) => <input type="hidden" key={key} name={key} value={value}/>)}
      <label>
        <Search size={22} />
        <input
          name="q"
          aria-label="Job title, company, or keyword"
          placeholder="Job title, company, or keyword"
          defaultValue={q}
          maxLength={160}
        />
      </label>
      <label>
        <MapPin size={22} />
        <input
          name="location"
          aria-label="City or country code"
          placeholder="City or country code"
          defaultValue={location}
          maxLength={160}
        />
      </label>
      <button className="btn primary" type="submit">
        Search jobs <ArrowRight size={19} />
      </button>
    </form>
  );
}

export function Categories({ active, query = "" }: { active?: Category; query?: string }) {
  return (
    <div className="chips">
      {categories.map((c) => {
        const Icon = icons[c];
        return (
          <Link
            key={c}
            className={"glass chip " + (active === c ? "selected" : "")}
            aria-label={title(c) + " jobs"}
            href={(active === c ? "/jobs" : categoriesPath(c)) + query}
          >
            <Icon size={16} />
            {title(c)}
          </Link>
        );
      })}
    </div>
  );
}

export function Offline() {
  return (
    <div className="panel empty" role="alert">
      <WifiOff size={34} />
      <h3>We couldn’t load this page</h3>
      <p>Check that the local API is running, then refresh.</p>
    </div>
  );
}

export function Empty({
  heading = "No jobs published yet",
  text = "New openings will appear here once they’re verified.",
  reset,
}: {
  heading?: string;
  text?: string;
  reset?: string;
}) {
  return (
    <div className="panel empty">
      <svg className="empty-art" viewBox="0 0 160 104" aria-hidden="true">
        <defs>
          <linearGradient id="folder" x2=".3" y2="1">
            <stop stopColor="#ffbf83" />
            <stop offset="1" stopColor="#ff884f" />
          </linearGradient>
          <linearGradient id="lens" x2="1" y2="1">
            <stop stopColor="#fff" />
            <stop offset="1" stopColor="#b3d9ff" />
          </linearGradient>
        </defs>
        <ellipse cx="80" cy="94" rx="56" ry="5" fill="#b0bdd3" opacity=".24" />
        <path
          d="M22 42h10m-5-5v10M119 15v12m-6-6h12M128 57h9m-4-4v9"
          stroke="#ff9a4b"
          strokeWidth="2.6"
          strokeLinecap="round"
        />
        <g fill="#a2b5cf">
          <circle cx="40" cy="21" r="2" />
          <circle cx="141" cy="38" r="2" />
          <circle cx="18" cy="71" r="2" />
        </g>
        <g transform="rotate(-7 73 53)">
          <path d="M38 81V34q0-5 6-5h20l9 8h32q6 0 6 6v38Z" fill="#ef783f" />
          <rect
            x="52"
            y="16"
            width="50"
            height="62"
            rx="5"
            fill="#fff8ef"
            stroke="#ffc49b"
            strokeWidth="2"
          />
          <path d="M62 28h19M62 36h30M62 44h22" stroke="#c4cfe0" strokeWidth="3" strokeLinecap="round" />
          <path d="M33 50q0-5 5-5h66q6 0 7 6l4 32q1 5-6 5H44q-6 0-7-6Z" fill="url(#folder)" />
          <path d="M38 47h67" stroke="#ffe0bd" strokeWidth="2" />
          <rect x="46" y="57" width="22" height="5" rx="2.5" fill="#ffdfbc" />
        </g>
        <path d="M116 80l13 12" stroke="#3b4c69" strokeWidth="8" strokeLinecap="round" />
        <circle cx="103" cy="67" r="19" fill="url(#lens)" stroke="#536882" strokeWidth="5" />
        <path d="M93 66q1-8 10-10" stroke="white" strokeWidth="4" fill="none" strokeLinecap="round" />
      </svg>
      <h3>{heading}</h3>
      <p>{text}</p>
      {reset && (
        <Link className="action mt-3" href={reset}>
          Clear filters <ArrowRight size={16} />
        </Link>
      )}
    </div>
  );
}

export function Pager({ data, url }: { data: Page<unknown>; url: string }) {
  const total = Math.ceil(data.total / data.size);
  const page = (n: number) => url + (url.includes("?") ? "&" : "?") + "page=" + n;
  if (total <= 1 && data.page === 1) return null;
  return (
    <div className="pager">
      {data.page > 1 && <Link href={page(data.page - 1)}>← Previous</Link>}
      <span>
        Page {data.page} of {Math.max(data.page, total)}
      </span>
      {data.page < total && <Link href={page(data.page + 1)}>Next →</Link>}
    </div>
  );
}

export function Cards({ jobs, lang="en" }: { jobs: Job[]; lang?: string }) {
  return (
    <div className="cards">
      {jobs.map((j) => (
        <article key={j.id} className="panel card">
          <div className="flex items-start justify-between gap-2">
            <Link href={"/companies/" + j.company_id} className="muted">
              {j.company_name}
            </Link>
            <BookmarkButton id={j.id} />
          </div>
          <h3>
            <Link href={"/jobs/" + j.id + (j.recruitment && ["mr","hi"].includes(lang) ? "?lang="+lang : "")}>{j.title}</Link>
          </h3>
          <p className="flex items-center gap-2 mt-2">
            <MapPin size={16} />
            {j.recruitment ? [j.recruitment.district,j.recruitment.state,countryName(j.country)].filter(Boolean).join(", ") : [j.location,countryName(j.country)].join(", ")}
          </p>
          <div className="flex gap-2 flex-wrap my-5">
            {j.is_local_only && <span className="tag">Local index</span>}
            {j.job_category && j.job_category !== "general" && <span className="tag">{title(j.job_category)}</span>}
            {j.recruitment && <>
              {!!j.recruitment.posts.length && <span className="tag">{j.recruitment.posts.length} {lang==="mr"?"पद नोंदी":lang==="hi"?"पद प्रविष्टियाँ":"post entries"}</span>}
              <span className="tag">{j.vacancy_count ?? "—"} {lang==="mr"?"जागा":lang==="hi"?"रिक्तियाँ":"vacancies"}</span>
              <span className="tag">{lang==="mr"?"अंतिम दिनांक":lang==="hi"?"अंतिम तिथि":"Apply by"} {j.deadline}</span>
            </>}
            {j.work_mode !== "unknown" && <span className="tag">{title(j.work_mode)}</span>}
            {j.employment_type !== "Unspecified" && <span className="tag">{j.employment_type}</span>}
            {j.is_fresher && <span className="tag">Fresher</span>}
            {j.experience_text && <span className="tag">{j.experience_text}</span>}
            {j.salary_text && <span className="tag">{j.salary_text}</span>}
          </div>
          {j.source_url?.startsWith("https://devglobaljobs.com/") && (
            <a className="action text-sm" target="_blank" rel="noopener noreferrer" href="https://devglobaljobs.com">Powered by Dev Global Jobs</a>
          )}
          {j.attribution_url && j.source_name && (
            <a className="muted mb-2 text-sm" target="_blank" rel="noopener noreferrer" href={j.attribution_url}>
              {j.source_name} ↗
            </a>
          )}
          <Link href={"/jobs/" + j.id} className="action mt-auto">
            View details <ArrowRight size={16} />
          </Link>
        </article>
      ))}
    </div>
  );
}
