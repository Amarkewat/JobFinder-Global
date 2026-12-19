"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useBookmarks } from "@/components/bookmarks";
import { Cards, Empty, Offline } from "@/components/discovery";
import { read, type Page, type Job } from "@/lib/data";

function SavedList({ query }: { query: string }) {
  const [data, setData] = useState<Page<Job> | null>();
  useEffect(() => {
    let active = true;
    read<Page<Job>>("jobs?size=50&" + query).then((value) => {
      if (active) setData(value);
    });
    return () => {
      active = false;
    };
  }, [query]);
  if (data === undefined) return <p>Loading saved jobs…</p>;
  return !data ? (
    <Offline />
  ) : data.items.length ? (
    <Cards jobs={data.items} />
  ) : (
    <Empty
      heading="Saved openings are unavailable"
      text="These roles may have closed or been removed."
    />
  );
}

export default function Saved() {
  const ids = useBookmarks();
  const query = ids?.map((id) => "ids=" + id).join("&");
  return (
    <div className="wrap view">
      <div className="section-head">
        <h1>Saved jobs</h1>
        <Link href="/jobs" className="action">
          Browse jobs →
        </Link>
      </div>
      {!ids ? (
        <p>Loading…</p>
      ) : query ? (
        <>
          <SavedList key={query} query={query} />
          <button
            className="action mt-6"
            onClick={() => {
              if (confirm("Clear all saved jobs on this device?")) {
                localStorage.removeItem("jf-saved");
                window.dispatchEvent(new Event("storage"));
              }
            }}
          >
            Clear saved jobs
          </button>
        </>
      ) : (
        <Empty
          heading="No saved jobs yet"
          text="Use the bookmark on a job to save it in this browser."
        />
      )}
    </div>
  );
}
