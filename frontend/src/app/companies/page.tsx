import Link from "next/link";
import { ArrowRight, Building2, Search } from "lucide-react";
import { Empty, Offline, Pager } from "@/components/discovery";
import {
  type Company,
  type Page,
  type Params,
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
  const url = "/companies?q=" + encodeURIComponent(q);
  const data = await read<Page<Company>>(url.slice(1) + "&page=" + pageNumber(params.page));
  return (
    <div className="wrap view">
      <div className="search-top">
        <h1>Company directory</h1>
        <form className="searchbox compact" action="/companies" key={q}>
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
      </div>
      {!data ? (
        <Offline />
      ) : (
        <>
          {!data.items.length ? (
            <Empty
              heading={q ? "No matching companies" : "No companies yet"}
              text={q ? "Try another company name." : "Company profiles will appear here once added."}
              reset={q ? "/companies" : undefined}
            />
          ) : (
            <div className="cards">
              {data.items.map((c) => (
                <Link className="panel card" key={c.id} href={"/companies/" + c.id}>
                  <Building2 size={27} className="accent mb-4" />
                  <h3>{c.name}</h3>
                  <p className="mt-2">
                    {title(c.sector)} · {countryName(c.country)}
                  </p>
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
