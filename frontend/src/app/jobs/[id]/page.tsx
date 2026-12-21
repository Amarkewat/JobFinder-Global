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
  const facts: [string, string][] = [];
  const displayDate = (value: string) => new Date(value + "Z").toLocaleString("en-GB");
  facts.push(["Posted", j.posted_at ? displayDate(j.posted_at) : "Date unavailable"]);
  if (j.discovered_at) facts.push(["First discovered", displayDate(j.discovered_at)]);
  if (j.salary_text) facts.push(["Salary", j.salary_text]);
  if (j.experience_text) facts.push(["Experience", j.experience_text]);
  if (j.required_qualification) facts.push(["Required qualification", j.required_qualification]);
  else if (j.qualification) facts.push(["Qualification", j.qualification]);
  if (j.preferred_qualification) facts.push(["Preferred qualification", j.preferred_qualification]);
  if (j.remote_scope && j.remote_scope !== "onsite_only" && j.remote_scope !== "unknown") {
    facts.push(["Remote scope", title(j.remote_scope)]);
  }
  if (j.eligibility_countries) facts.push(["Eligible countries", j.eligibility_countries]);
  if (j.graduation_batch) facts.push(["Graduation batch", j.graduation_batch]);
  if (j.skills) facts.push(["Required skills", j.skills]);
  if (j.vacancy_count) facts.push(["Vacancies", String(j.vacancy_count)]);
  if (j.job_category) facts.push(["Category", title(j.job_category)]);
  if (j.is_local_only) facts.push(["Visibility", "Local private search only"]);
  if (j.requisition_id) facts.push(["Requisition ID", j.requisition_id]);
  if (j.source_name) facts.push(["Source", j.source_name]);
  if (j.verified_at) facts.push(["Last verified", j.verified_at.slice(0, 16).replace("T", " ") + " UTC"]);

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
          {j.location_city && j.location_state ? `${j.location_city}, ${j.location_state}` : j.location},{" "}
          {countryName(j.country)} · {title(j.work_mode)} · {j.employment_type}
          {j.is_fresher ? " · Fresher" : ""}
        </p>

        {facts.length > 0 && (
          <div className="flex flex-wrap gap-2 my-5">
            {facts.map(([label, val]) => (
              <span key={label} className="tag">
                {label}: {val}
              </span>
            ))}
          </div>
        )}

        {j.generated_summary && (
          <>
            <h2>Job summary</h2>
            <p className="whitespace-pre-wrap">{j.generated_summary}</p>
          </>
        )}

        {j.description !== j.generated_summary && <>
          <h2>Job description</h2>
          <p className="whitespace-pre-wrap">{j.description}</p>
        </>}
        {j.deadline && <p className="mt-5">Apply by {j.deadline} (UTC)</p>}
        <div className="flex flex-wrap items-center gap-3 mt-7">
          <a className="btn primary" target="_blank" rel="noopener noreferrer" href={j.apply_url}>
            Apply on {new URL(j.apply_url).hostname} <ArrowUpRight size={18} />
          </a>
          {j.source_url?.startsWith("https://devglobaljobs.com/") && (
            <a className="action text-sm" target="_blank" rel="noopener noreferrer" href="https://devglobaljobs.com">Powered by Dev Global Jobs</a>
          )}
          {j.source_url && j.source_name && (
            <a className="action" target="_blank" rel="noopener noreferrer" href={j.attribution_url || j.source_url}>
              Source attribution: {j.source_name} <ArrowUpRight size={15} />
            </a>
          )}
        </div>
      </article>
    </div>
  );
}
