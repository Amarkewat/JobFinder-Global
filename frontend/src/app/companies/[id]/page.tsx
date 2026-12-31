import { textOnlySource } from "@/lib/source-links";
import { notFound } from "next/navigation";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { Cards, Empty, Offline, Pager } from "@/components/discovery";
import {
  ApiError,
  countryName,
  pageNumber,
  read,
  request,
  title,
  type Company,
  type Job,
  type Page,
  type Params,
} from "@/lib/data";

export const metadata = { title: "Company details" };
export default async function CompanyPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<Params>;
}) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();
  let c: Company;
  try {
    c = await request<Company>("/api/v1/companies/" + id);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    return <Offline />;
  }
  const data = await read<Page<Job>>(
    "jobs?company_id=" + id + "&page=" + pageNumber((await searchParams).page),
  );
  const verifiedWebsite = c.website && !textOnlySource(c.website) && c.website_status === "verified" ? c.website : null;
  const activeCount = c.active_vacancies_count ?? 0;
  const displayStatus =
    activeCount > 0 ? "actively_hiring" : c.website_status === "verified" ? "verified" : "discovered";

  return (
    <div className="wrap view">
      <Link href="/companies" className="action">
        ← Company directory
      </Link>
      <article className="panel detail my-7">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1>{c.display_name || c.name}</h1>
            {c.display_name && c.display_name !== c.name && (
              <p className="muted mt-1">{c.name}</p>
            )}
          </div>
          <div className="flex flex-wrap gap-2">
            <span className="tag">{title(displayStatus)}</span>
            {c.website_status && c.website_status !== "unknown" && (
              <span className="tag">Website: {title(c.website_status)}</span>
            )}
            {c.last_verified_at && (
              <span className="tag">Verified {String(c.last_verified_at).slice(0, 10)}</span>
            )}
          </div>
        </div>
        <p className="mt-2">
          {title(c.sector)} · {[c.city, c.district, c.state, countryName(c.country)].filter(Boolean).join(", ")}
          {c.industry && c.industry !== "other" ? ` · ${title(c.industry)}` : ""}
        </p>
        {c.description && <p className="my-5 whitespace-pre-wrap">{c.description}</p>}
        <div className="flex flex-wrap gap-3 mt-3">
          {verifiedWebsite && (
            <a className="action" href={verifiedWebsite} rel="noopener noreferrer" target="_blank">
              Official website ({c.official_domain || verifiedWebsite}) <ArrowUpRight size={17} />
            </a>
          )}
          {c.career_pages?.map((cp) => (
            <a key={cp.id} className="action" href={cp.url} rel="noopener noreferrer" target="_blank">
              Official career page{cp.ats_provider ? ` (${title(cp.ats_provider)})` : ""} <ArrowUpRight size={17} />
            </a>
          ))}
        </div>
      </article>
      <h2 className="mb-5">
        Open roles{activeCount > 0 ? ` (${activeCount})` : ""}
      </h2>
      {!data ? (
        <Offline />
      ) : (
        <>
          {data.items.length ? <Cards jobs={data.items} /> : <Empty />}
          <Pager data={data} url={"/companies/" + id} />
        </>
      )}
    </div>
  );
}
