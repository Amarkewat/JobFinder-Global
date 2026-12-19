import { notFound } from "next/navigation";
import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { BookmarkButton } from "@/components/bookmarks";
import { Offline } from "@/components/discovery";
import { ApiError, countryName, request, title, type Job } from "@/lib/data";
export const metadata = { title: "Job details" };
export default async function Detail({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^\d+$/.test(id)) notFound();
  let j: Job;
  try {
    j = await request<Job>("/api/v1/jobs/" + id);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    return <Offline />;
  }
  return (
    <div className="wrap view narrow">
      <Link href="/jobs" className="action">
        ← All jobs
      </Link>
      <article className="panel detail mt-6">
        <div className="flex justify-between items-center">
          <Link href={"/companies/" + j.company_id} className="action">
            {j.company_name}
          </Link>
          <BookmarkButton id={j.id} />
        </div>
        <h1>{j.title}</h1>
        <p>
          {j.location}, {countryName(j.country)} · {title(j.work_mode)} · {j.employment_type}
          {j.is_fresher ? " · Fresher" : ""}
        </p>
        <h2>Job description</h2>
        <p className="whitespace-pre-wrap">{j.description}</p>
        {j.deadline && <p className="mt-5">Apply by {j.deadline} (UTC)</p>}
        <a className="btn primary mt-7" target="_blank" rel="noopener noreferrer" href={j.apply_url}>
          Apply on {new URL(j.apply_url).hostname} <ArrowUpRight size={18} />
        </a>
      </article>
    </div>
  );
}
