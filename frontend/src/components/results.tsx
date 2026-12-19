import { Cards, Categories, Empty, Offline, Pager, SearchBox } from "./discovery";
import {
  categoriesPath,
  label,
  pageNumber,
  read,
  single,
  type Category,
  type Job,
  type Page,
  type Params,
} from "@/lib/data";

export async function Results({ params, category }: { params: Params; category?: Category }) {
  const q = single(params.q),
    location = single(params.location),
    page = pageNumber(params.page);
  const filters = new URLSearchParams();
  if (q) filters.set("q", q);
  if (location) filters.set("location", location);
  const query = filters.size ? "?" + filters : "";
  const url = (category ? categoriesPath(category) : "/jobs") + query;
  filters.set("page", page);
  if (category) filters.set("category", category);
  const data = await read<Page<Job>>("jobs?" + filters);
  return (
    <div className="wrap view">
      <div className="search-top">
        <h1>{category ? label(category) : "Find jobs"}</h1>
        {category === "international" && <p>Openings based outside India</p>}
        <SearchBox key={url} q={q} location={location} category={category} />
        <Categories active={category} query={query} />
      </div>
      <div className="section-head">
        <h2>{data ? data.total + (data.total === 1 ? " opening" : " openings") : "Search results"}</h2>
      </div>
      {!data ? (
        <Offline />
      ) : (
        <>
          {data.items.length ? (
            <Cards jobs={data.items} />
          ) : q || location || category || page !== "1" ? (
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
    </div>
  );
}
