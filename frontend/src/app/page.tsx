import { Collections, type HomeData } from "@/components/collections";
import { FeedRefresh } from "@/components/feed-refresh";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Cards, Categories, Empty, Offline, SearchBox } from "@/components/discovery";
import { type Job, type Page, read } from "@/lib/data";

export const dynamic = "force-dynamic";
export default async function Home() {
  const [data, home] = await Promise.all([read<Page<Job>>("jobs?size=6"), read<HomeData>("home")]);
  return (
    <>
      <FeedRefresh />
      <section className="hero">
        <div className="hero-content wrap">
          <h1>
            Find your next <em>opportunity</em>
          </h1>
          <p>Discover jobs from official career pages and authorized sources worldwide.</p>
          <SearchBox />
          <Categories />
        </div>
      </section>
      <section className="wrap latest">
        <div className="section-head">
          <h2>Latest openings</h2>
          <Link className="action" href="/jobs">
            View all jobs <ArrowRight size={18} />
          </Link>
        </div>
        {!data ? <Offline /> : data.items.length ? <Cards jobs={data.items} /> : <Empty />}
      </section>
      {home && <Collections data={home} />}
    </>
  );
}
