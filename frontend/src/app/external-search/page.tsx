import Link from "next/link";
import { ArrowUpRight, Search } from "lucide-react";
import { read, single, type ExternalSearchLink, type Params } from "@/lib/data";
import { Offline } from "@/components/discovery";

export const metadata = { title: "External job search" };

export default async function ExternalSearchPage({ searchParams }: { searchParams: Promise<Params> }) {
  const params = await searchParams;
  const q = single(params.q) || "software engineer";
  const location = single(params.location) || "India";
  const workMode = single(params.work_mode);
  const experience = single(params.experience);
  const employmentType = single(params.employment_type);

  const qs = new URLSearchParams({
    q,
    location,
    ...(workMode ? { work_mode: workMode } : {}),
    ...(experience ? { experience } : {}),
    ...(employmentType ? { employment_type: employmentType } : {}),
    ...(experience === "fresher" ? { fresher_only: "true" } : {}),
  });

  const data = await read<{ items: ExternalSearchLink[] }>("external-search-links?" + qs);

  return (
    <div className="wrap view">
      <div className="search-top">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1>External job search</h1>
          <Link className="action" href="/jobs">
            ← Back to local database jobs
          </Link>
        </div>
        <p className="mt-2">
          Generate direct search URLs for restricted third-party portals (LinkedIn, Naukri, Indeed, foundit, Glassdoor,
          Wellfound, Internshala, Cutshort, Hirist, Instahyre, Freshersworld) using your keywords and filters. These
          links open externally in a new tab and are strictly separated from JobFinder’s locally stored vacancies — no
          restricted platform is scraped.
        </p>

        <form className="filter-bar mt-4" action="/external-search">
          <input className="field" name="q" aria-label="Keywords" placeholder="Role, skill, company" defaultValue={q} />
          <input className="field" name="location" aria-label="Location" placeholder="City, state, or country" defaultValue={location} />
          <select className="field" name="work_mode" aria-label="Work mode" defaultValue={workMode}>
            <option value="">Any work mode</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
            <option value="onsite">Onsite</option>
          </select>
          <select className="field" name="experience" aria-label="Experience" defaultValue={experience}>
            <option value="">Any experience</option>
            <option value="fresher">Fresher</option>
            <option value="experienced">Experienced</option>
          </select>
          <select className="field" name="employment_type" aria-label="Employment type" defaultValue={employmentType}>
            <option value="">Any type</option>
            <option value="Full-time">Full-time</option>
            <option value="Internship">Internship</option>
            <option value="Contract">Contract</option>
          </select>
          <button className="btn primary" type="submit">
            <Search size={16} /> Update search links
          </button>
        </form>
      </div>

      {!data ? (
        <Offline />
      ) : (
        <div className="cards mt-6">
          {data.items.map((item) => (
            <article key={item.name} className="panel card">
              <div className="flex items-center justify-between gap-2">
                <strong>{item.name}</strong>
                <span className="tag">External link only</span>
              </div>
              <p className="muted mt-2">{item.host}</p>
              <a className="btn primary mt-auto" href={item.url} target="_blank" rel="noopener noreferrer">
                Search on {item.name} <ArrowUpRight size={16} />
              </a>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
