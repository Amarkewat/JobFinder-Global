import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { Cards, Categories, Empty, Offline, Pager, SearchBox } from "./discovery";
import {
  categoriesPath,
  label,
  pageNumber,
  read,
  single,
  title,
  type Category,
  type Company,
  type ExternalSearchLink,
  type Job,
  type Page,
  type Params,
  type Taxonomy,
} from "@/lib/data";

export async function Results({
  params,
  category,
  heading,
  subheading,
  fixedEmploymentType,
  fixedExp,
}: {
  params: Params;
  category?: Category;
  heading?: string;
  subheading?: string;
  fixedEmploymentType?: string;
  fixedExp?: string;
}) {
  const q = single(params.q),
    location = single(params.location),
    country = single(params.country),
    state = single(params.state),
    city = single(params.city),
    companyId = single(params.company_id),
    exp = fixedExp || single(params.exp),
    workMode = single(params.work_mode),
    sector = single(params.sector),
    employmentType = fixedEmploymentType || single(params.employment_type),
    jobCategory = single(params.job_category),
    qualification = single(params.qualification),
    discovered = single(params.recent_days) === "discovered" || single(params.date_basis) === "discovered",
    recentDays = single(params.recent_days) === "discovered" ? "1" : single(params.recent_days),
    page = pageNumber(params.page);

  const filters = new URLSearchParams();
  if (single(params.closing_soon) === "true") filters.set("closing_soon", "true");
  if (q) filters.set("q", q);
  if (location) filters.set("location", location);
  if (country && /^[A-Za-z]{2}$/.test(country)) filters.set("country", country.toUpperCase());
  if (state) filters.set("state", state);
  if (city) filters.set("city", city);
  if (companyId && /^\d+$/.test(companyId)) filters.set("company_id", companyId);
  if (!fixedExp && exp) filters.set("exp", exp);
  if (workMode) filters.set("work_mode", workMode);
  if (sector) filters.set("sector", sector);
  if (!fixedEmploymentType && employmentType) filters.set("employment_type", employmentType);
  if (jobCategory) filters.set("job_category", jobCategory);
  if (qualification) filters.set("qualification", qualification);
  if (discovered && recentDays === "1") filters.set("date_basis", "discovered");
  if (recentDays && /^\d+$/.test(recentDays)) filters.set("recent_days", recentDays);

  for (const key of ["currency", "salary_min", "salary_max", "posted_since", "industry"]) {
    const value = single(params[key]);
    if (value) filters.set(key, value);
  }
  const query = filters.size ? "?" + filters : "";
  const basePath = fixedEmploymentType === "Internship" ? "/internships" : fixedExp === "experienced" ? "/experienced-jobs" : category ? categoriesPath(category) : "/jobs";
  const url = basePath + query;

  const apiParams = new URLSearchParams(filters);
  apiParams.delete("exp");
  if (apiParams.has("country")) {
    apiParams.set("eligible_in", country.toUpperCase());
    apiParams.delete("country");
  }
  if (exp === "fresher") apiParams.set("fresher_only", "true");
  else if (exp === "experienced") apiParams.set("experienced_only", "true");
  else if (exp === "0-3") {
    apiParams.set("exp_min", "0");
    apiParams.set("exp_max", "3");
  } else if (exp === "3-5") {
    apiParams.set("exp_min", "3");
    apiParams.set("exp_max", "5");
  } else if (exp === "5+") {
    apiParams.set("exp_min", "5");
  }
  if (fixedEmploymentType) apiParams.set("employment_type", fixedEmploymentType);
  apiParams.set("page", page);
  if (category) apiParams.set("category", category);

  const extParams = new URLSearchParams();
  if (q) extParams.set("q", q);
  if (location || city) extParams.set("location", location || city);
  if (workMode) extParams.set("work_mode", workMode);
  if (exp) extParams.set("experience", exp);
  if (employmentType) extParams.set("employment_type", employmentType);
  if (exp === "fresher" || category === "fresher") extParams.set("fresher_only", "true");

  const [data, taxonomy, companyList, extLinks] = await Promise.all([
    read<Page<Job>>("jobs?" + apiParams),
    read<Taxonomy>("taxonomy"),
    read<Page<Company>>("companies?size=50"),
    read<{ items: ExternalSearchLink[] }>("external-search-links?" + extParams),
  ]);

  const hasFilters = Boolean(filters.size || category || fixedEmploymentType || fixedExp || page !== "1");

  return (
    <div className="wrap view">
      <div className="search-top">
        <h1>{heading || (category ? label(category) : "Find jobs")}</h1>
        {(subheading || category === "international") && (
          <p>{subheading || "Openings based outside India"}</p>
        )}
        {category === "government" && <p className="flex flex-wrap gap-3 text-sm my-3">
          Indian recruitment notices
          <a className="action" href="https://www.ncs.gov.in/pages/govt-job-vacancies.aspx" target="_blank" rel="noopener noreferrer">National Career Service ↗</a>
          <a className="action" href="https://employmentnews.gov.in/NewEmp/AllJobs.aspx?k=All" target="_blank" rel="noopener noreferrer">Employment News ↗</a>
        </p>}
        <SearchBox key={url} q={q} location={location} category={category} />
        <Categories active={category} query={query} />
        <div className="chips mt-2" aria-label="Quick filters">
          <Link className={"glass chip " + (!recentDays && !category && !fixedEmploymentType && !fixedExp ? "selected" : "")} href="/jobs">
            All &amp; latest
          </Link>
          <Link className={"glass chip " + (recentDays === "1" && !discovered ? "selected" : "")} href="/jobs?recent_days=1">
            Posted today
          </Link>
          <Link className={"glass chip " + (discovered ? "selected" : "")} href="/jobs?recent_days=1&date_basis=discovered">
            Discovered today
          </Link>
          <Link className={"glass chip " + (recentDays === "7" ? "selected" : "")} href="/jobs?recent_days=7">
            Last 7 days
          </Link>
          <Link className={"glass chip " + (fixedEmploymentType === "Internship" ? "selected" : "")} href="/internships">
            Internships
          </Link>
          <Link className={"glass chip " + (fixedExp === "experienced" ? "selected" : "")} href="/experienced-jobs">
            Experienced jobs
          </Link>
          <Link className="glass chip" href={"/external-search" + (q || location ? `?q=${encodeURIComponent(q)}&location=${encodeURIComponent(location)}` : "")}>
            External search platforms <ArrowUpRight size={14} />
          </Link>
        </div>
        <form className="filter-bar" action={basePath}>
          {q && <input type="hidden" name="q" value={q} />}
          {location && <input type="hidden" name="location" value={location} />}
          <select name="country" aria-label="Filter by country or listed eligibility" className="field" defaultValue={country}>
            <option value="">All countries and eligible regions</option>
            <option value="IN">India</option>
            <option value="US">United States</option>
            <option value="GB">United Kingdom</option>
            <option value="DE">Germany</option>
            <option value="CA">Canada</option>
            <option value="SG">Singapore</option>
            <option value="AE">UAE</option>
            <option value="AU">Australia</option>
            <option value="SA">Saudi Arabia</option>
            <option value="CH">Switzerland</option>
            <option value="FR">France</option>
            <option value="QA">Qatar</option>
            <option value="BH">Bahrain</option>
            <option value="OM">Oman</option>
            <option value="KW">Kuwait</option>
            <option value="ZZ">Country unspecified</option>
          </select>
          <select name="state" aria-label="Filter by state" className="field" defaultValue={state}>
            <option value="">All states</option>
            {taxonomy?.indian_states_and_uts.map((s) => (
              <option key={s.code} value={s.name}>
                {s.name}
              </option>
            ))}
          </select>
          <input className="field" name="city" aria-label="Filter by city" placeholder="City (e.g. Bengaluru)" defaultValue={city} />
          <select name="job_category" aria-label="Filter by role category" className="field" defaultValue={jobCategory}>
            <option value="">All role categories</option>
            {(taxonomy?.job_categories || []).map((c) => (
              <option key={c} value={c}>
                {title(c)}
              </option>
            ))}
          </select>
          <select name="qualification" aria-label="Filter by qualification" className="field" defaultValue={qualification}>
            <option value="">Any qualification</option>
            {(taxonomy?.qualifications || []).map((qual) => (
              <option key={qual} value={qual}>
                {qual}
              </option>
            ))}
          </select>
          <select name="employment_type" aria-label="Filter by employment type" className="field" defaultValue={employmentType}>
            <option value="">Any employment type</option>
            {(taxonomy?.employment_types || ["Full-time", "Part-time", "Contract", "Internship", "Apprenticeship", "Temporary"]).map((et) => (
              <option key={et} value={et}>
                {et}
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
            <option value="experienced">Experienced only</option>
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
          <label className="flex items-center gap-2"><input type="checkbox" name="closing_soon" value="true" defaultChecked={filters.has("closing_soon")} /> Closing within 7 days</label>
          <select name="recent_days" aria-label="Filter by recency" className="field" defaultValue={discovered ? "discovered" : recentDays}>
            <option value="">Any date</option>
            <option value="1">Posted today</option>
            <option value="discovered">First discovered today</option>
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
        <h2>{data ? data.total + (data.total === 1 ? " local opening" : " local openings") : "Search results"}</h2>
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
              text="Try a different keyword, location, qualification, or category."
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
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3>Also search external job platforms (external links only, no local scraping)</h3>
            <Link className="action" href={"/external-search" + (q || location ? `?q=${encodeURIComponent(q)}&location=${encodeURIComponent(location)}` : "")}>
              Open full External Search Hub →
            </Link>
          </div>
          <p className="mt-1">
            Restricted third-party platforms are linked directly with your search query without unauthorized scraping.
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
