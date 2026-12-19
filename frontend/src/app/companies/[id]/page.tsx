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
  return (
    <div className="wrap view">
      <Link href="/companies" className="action">
        ← Company directory
      </Link>
      <article className="panel detail my-7">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1>{c.name}</h1>
          <div className="flex flex-wrap gap-2">
            {c.company_status && <span className="tag">{title(c.company_status)}</span>}
            {c.website_status && c.website_status !== "unknown" && (
              <span className="tag">Website: {title(c.website_status)}</span>
            )}
          </div>
        </div>
        <p>
          {title(c.sector)} · {[c.city, c.district, c.state, countryName(c.country)].filter(Boolean).join(", ")}
          {c.industry && c.industry !== "other" ? ` · ${title(c.industry)}` : ""}
        </p>
        {c.description && <p className="my-5 whitespace-pre-wrap">{c.description}</p>}
        {c.website && (
          <a className="action mt-3" href={c.website} rel="noopener noreferrer" target="_blank">
            Visit website ({c.official_domain || c.website}) <ArrowUpRight size={17} />
          </a>
        )}
      </article>
      <h2 className="mb-5">Open roles</h2>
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
