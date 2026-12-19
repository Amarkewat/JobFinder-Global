import Link from "next/link";
import { ArrowRight, Building2, Search } from "lucide-react";
import { Empty, Offline, Pager } from "@/components/discovery";
import {
  type Company,
  type Page,
  type Params,
  type Taxonomy,
  read,
  pageNumber,
  single,
  countryName,
  title,
} from "@/lib/data";

export const metadata = { title: "Companies" };
export default async function Companies({ searchParams }: { searchParams: Promise<Params> }) {
  const params = await searchParams;
  const q = single(params.q);
  const state = single(params.state);
  const industry = single(params.industry);
  const status = single(params.company_status);
  const queryParams = new URLSearchParams();
  if (q) queryParams.set("q", q);
  if (state) queryParams.set("state", state);
  if (industry) queryParams.set("industry", industry);
  if (status) queryParams.set("company_status", status);
  const url = "/companies" + (queryParams.size ? "?" + queryParams : "");

  const apiQuery = new URLSearchParams(queryParams);
  apiQuery.set("page", pageNumber(params.page));

  const [data, taxonomy] = await Promise.all([
    read<Page<Company>>("companies?" + apiQuery),
    read<Taxonomy>("taxonomy"),
  ]);

  const hasFilters = Boolean(q || state || industry || status);

  return (
    <div className="wrap view">
      <div className="search-top">
        <h1>Company directory</h1>
        <form className="searchbox compact" action="/companies" key={url}>
          <label>
            <Search size={20} />
            <input
              name="q"
              placeholder="Search by company name"
              aria-label="Company name"
              defaultValue={q}
              maxLength={160}
            />
          </label>
          <button className="btn primary">Search</button>
        </form>
        <form className="filter-bar" action="/companies">
          {q && <input type="hidden" name="q" value={q} />}
          <select name="state" aria-label="Filter by state" className="field" defaultValue={state}>
            <option value="">All states</option>
            {taxonomy?.indian_states_and_uts.map((s) => (
              <option key={s.code} value={s.name}>
                {s.name}
              </option>
            ))}
          </select>
          <select name="industry" aria-label="Filter by industry" className="field" defaultValue={industry}>
            <option value="">All industries</option>
            {taxonomy?.industries.map((ind) => (
              <option key={ind.key} value={ind.key}>
                {ind.label}
              </option>
            ))}
          </select>
          <select name="company_status" aria-label="Filter by status" className="field" defaultValue={status}>
            <option value="">All statuses</option>
            <option value="actively_hiring">Actively hiring</option>
            <option value="verified">Verified</option>
            <option value="discovered">Discovered</option>
          </select>
          <button className="btn" type="submit">
            Filter
          </button>
        </form>
      </div>
      {!data ? (
        <Offline />
      ) : (
        <>
          {!data.items.length ? (
            <Empty
              heading={hasFilters ? "No matching companies" : "No companies yet"}
              text={hasFilters ? "Try adjusting your filters." : "Company profiles will appear here once added."}
              reset={hasFilters ? "/companies" : undefined}
            />
          ) : (
            <div className="cards">
              {data.items.map((c) => (
                <Link className="panel card" key={c.id} href={"/companies/" + c.id}>
                  <div className="flex items-start justify-between gap-2 mb-3">
                    <Building2 size={27} className="accent" />
                    {c.company_status && <span className="tag">{title(c.company_status)}</span>}
                  </div>
                  <h3>{c.name}</h3>
                  <p className="mt-2">
                    {title(c.sector)} · {[c.city, c.state, countryName(c.country)].filter(Boolean).join(", ")}
                  </p>
                  {c.industry && c.industry !== "other" && (
                    <span className="tag self-start mt-3">{title(c.industry)}</span>
                  )}
                  <span className="action mt-5">
                    View company <ArrowRight size={16} />
                  </span>
                </Link>
              ))}
            </div>
          )}
          <Pager data={data} url={url} />
        </>
      )}
    </div>
  );
}
