import Link from "next/link";
import { countryName, title } from "@/lib/data";

export type HomeData = {
  counts: Record<string, number>;
  facets: Record<string, { label: string; value: string | number; count: number }[]>;
};

const sections = [
  ["posted", "Posted today", "/jobs?recent_days=1"],
  ["discovered", "Discovered today", "/jobs?recent_days=1&date_basis=discovered"],
  ["closing", "Closing within 7 days", "/jobs?closing_soon=true"],
  ["india", "Indian jobs", "/jobs?country=IN"],
  ["international", "International jobs", "/international-jobs"],
  ["remote", "Remote jobs", "/remote-jobs"],
  ["government", "Government jobs", "/government-jobs"],
  ["private", "Private sector", "/private-jobs"],
  ["internships", "Internships", "/internships"],
  ["apprentice", "Apprenticeships", "/jobs?employment_type=Apprenticeship"],
  ["fresher", "Fresher jobs", "/fresher-jobs"],
  ["experienced", "Experienced jobs", "/experienced-jobs"],
  ["latest", "All current openings", "/jobs"],
];

const groups = [
  ["country", "Country"], ["industry", "Industry"], ["job_category", "Role"],
  ["qualification", "Qualification"], ["company_id", "Company"],
];

export function Collections({ data }: { data: HomeData }) {
  return (
    <section aria-label="Job collections" className="wrap pb-14">
      <h2>Explore openings</h2>
      <p className="muted mt-2 mb-6">Posting dates come from the source. Discovery dates show when a listing first reached JobFinder.</p>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {sections.map(([key, label, href]) => (
          <Link key={key} prefetch={false} className="panel flex justify-between items-center gap-2 py-4 px-5 hover:underline" href={href}>
            {label}<strong className="action">{(data.counts[key] ?? 0).toLocaleString("en-IN")}</strong>
          </Link>
        ))}
      </div>
      <h2 className="mt-12 mb-2">Browse by</h2>
      <p className="muted mb-5">Country counts include explicit eligibility. One opening may be available in several countries.</p>
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {groups.map(([key, group]) => {
          const rows = data.facets[key] || [];
          function links(start: number, end?: number) {
            return rows.slice(start, end).map(({ value, label, count }) => (
              <Link key={value} prefetch={false} className="flex justify-between gap-3 py-2 hover:underline"
                href={"/jobs?" + new URLSearchParams({ [key]: String(value) })}>
                <span className="break-words min-w-0">{key === "country" ? countryName(label) : key === "job_category" ? title(label) : label}</span>
                <span className="muted tabular-nums">{count}</span>
              </Link>
            ));
          }
          return <section key={key} className="panel min-w-0 p-6">
            <h3 className="mb-3">{group}</h3>
            {rows.length ? links(0, 5) : <p className="muted">No matching records yet.</p>}
            {rows.length > 5 && <details><summary className="action cursor-pointer py-2">Show more</summary>{links(5)}</details>}
          </section>;
        })}
      </div>
    </section>
  );
}
