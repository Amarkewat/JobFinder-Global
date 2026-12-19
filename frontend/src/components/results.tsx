import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { Cards, Categories, Empty, Offline, Pager, SearchBox } from "./discovery";
import {
  categoriesPath,
  label,
  pageNumber,
  read,
  single,
  type Category,
  type Company,
  type ExternalSearchLink,
  type Job,
  type Page,
  type Params,
  type Taxonomy,
} from "@/lib/data";

export async function Results({ params, category }: { params: Params; category?: Category }) {
  const q = single(params.q),
    location = single(params.location),
    state = single(params.state),
    companyId = single(params.company_id),
    exp = single(params.exp),
    workMode = single(params.work_mode),
    sector = single(params.sector),
    recentDays = single(params.recent_days),
    page = pageNumber(params.page);

  const filters = new URLSearchParams();
  if (q) filters.set("q", q);
  if (location) filters.set("location", location);
  if (state) filters.set("state", state);
  if (companyId && /^\d+$/.test(companyId)) filters.set("company_id", companyId);
  if (exp) filters.set("exp", exp);
  if (workMode) filters.set("work_mode", workMode);
  if (sector) filters.set("sector", sector);
  if (recentDays && /^\d+$/.test(recentDays)) filters.set("recent_days", recentDays);

  for (const key of ["currency", "salary_min", "salary_max", "posted_since", "industry"]) {
    const value = single(params[key]);
    if (value) filters.set(key, value);
  }
  const query = filters.size ? "?" + filters : "";
  const url = (category ? categoriesPath(category) : "/jobs") + query;

  const apiParams = new URLSearchParams(filters);
  apiParams.delete("exp");
  if (exp === "fresher") apiParams.set("fresher_only", "true");
  else if (exp === "0-3") {
    apiParams.set("exp_min", "0");
    apiParams.set("exp_max", "3");
  } else if (exp === "3-5") {
    apiParams.set("exp_min", "3");
    apiParams.set("exp_max", "5");
  } else if (exp === "5+") {
    apiParams.set("exp_min", "5");
  }
  apiParams.set("page", page);
  if (category) apiParams.set("category", category);

  const [data, taxonomy, companyList, extLinks] = await Promise.all([
    read<Page<Job>>("jobs?" + apiParams),
    read<Taxonomy>("taxonomy"),
    read<Page<Company>>("companies?size=50"),
    read<{ items: ExternalSearchLink[] }>(
      "external-search-links?" + new URLSearchParams({ ...(q ? { q } : {}), ...(location ? { location } : {}) }),
    ),
  ]);

  const hasFilters = Boolean(filters.size || category || page !== "1");

  return (
    <div className="wrap view">
      <div className="search-top">
        <h1>{category ? label(category) : "Find jobs"}</h1>
        {category === "international" && <p>Openings based outside India</p>}
        <SearchBox key={url} q={q} location={location} category={category} />
        <Categories active={category} query={query} />
        <form className="filter-bar" action={category ? categoriesPath(category) : "/jobs"}>
          {q && <input type="hidden" name="q" value={q} />}
          {location && <input type="hidden" name="location" value={location} />}
          <select name="state" aria-label="Filter by state" className="field" defaultValue={state}>
            <option value="">All states</option>
            {taxonomy?.indian_states_and_uts.map((s) => (
              <option key={s.code} value={s.name}>
                {s.name}
              </option>
            ))}
          </select>
          <select name="company_id" aria-label="Filter by company" className="field" defaultValue={companyId}>
            <option value="">All companies</option>
            {companyList?.items.map((c) => (
              <option key={c.id} value={String(c.id)}>
                {c.name}
              </option>
            ))}
          </select>
          <select name="exp" aria-label="Filter by experience" className="field" defaultValue={exp}>
            <option value="">Any experience</option>
            <option value="fresher">Fresher / 0–1 yr</option>
            <option value="0-3">0–3 years</option>
            <option value="3-5">3–5 years</option>
            <option value="5+">5+ years</option>
          </select>
          <select name="work_mode" aria-label="Filter by work mode" className="field" defaultValue={workMode}>
            <option value="">All work modes</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
            <option value="onsite">Onsite</option>
          </select>
          <select name="sector" aria-label="Filter by sector" className="field" defaultValue={sector}>
            <option value="">All sectors</option>
            <option value="private">Private</option>
            <option value="government">Government</option>
          </select>
          <select name="recent_days" aria-label="Filter by recency" className="field" defaultValue={recentDays}>
            <option value="">Any date</option>
            <option value="1">Last 24 hours</option>
            <option value="7">Last 7 days</option>
            <option value="30">Last 30 days</option>
          </select>
          <select name="industry" aria-label="Industry" className="field" defaultValue={single(params.industry)}>
            <option value="">All industries</option>
            {taxonomy?.industries.map((item) => <option key={item.key} value={item.key}>{item.label}</option>)}
          </select>
          <input className="field" type="number" min="0" name="salary_min" aria-label="Minimum salary" placeholder="Minimum salary" defaultValue={single(params.salary_min)} />
          <input className="field" type="number" min="0" name="salary_max" aria-label="Maximum salary" placeholder="Maximum salary" defaultValue={single(params.salary_max)} />
          <input className="field" name="currency" aria-label="Salary currency" placeholder="Currency (INR)" maxLength={3} pattern="[a-zA-Z]{3}" defaultValue={single(params.currency)} />
          <label>Posted since <input className="field" type="date" name="posted_since" defaultValue={single(params.posted_since)} /></label>
          <button className="btn" type="submit">
            Apply filters
          </button>
        </form>
      </div>
      <div className="section-head">
        <h2>{data ? data.total + (data.total === 1 ? " opening" : " openings") : "Search results"}</h2>
        {hasFilters && (
          <Link className="action" href="/jobs">
            Clear filters
          </Link>
        )}
      </div>
      {!data ? (
        <Offline />
      ) : (
        <>
          {data.items.length ? (
            <Cards jobs={data.items} />
          ) : hasFilters ? (
            <Empty
              heading="No matching jobs"
              text="Try a different keyword, location, or category."
              reset="/jobs"
            />
          ) : (
            <Empty />
          )}
          <Pager data={data} url={url} />
        </>
      )}
      {extLinks && extLinks.items.length > 0 && (
        <section className="panel detail mt-10">
          <h3>Also search external job platforms</h3>
          <p className="mt-1">
            Restricted third-party platforms are linked directly for external search without unauthorized scraping.
          </p>
          <div className="flex flex-wrap gap-2 mt-4">
            {extLinks.items.map((link) => (
              <a
                key={link.name}
                href={link.url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn"
              >
                {link.name} <ArrowUpRight size={15} />
              </a>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
