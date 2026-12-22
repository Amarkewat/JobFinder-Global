import type { MetadataRoute } from "next";
import { read, type Job, type Page } from "@/lib/data";

export const dynamic = "force-dynamic";
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const root = "http://localhost:3000";
  const links = ["", "/jobs", "/companies", "/pricing", "/about", "/guides"].map((path) => ({
    url: root + path,
  }));
  const guides = await read<{ slug: string }[]>("member/articles");
  for (const guide of guides || []) links.push({ url: root + "/guides/" + guide.slug });
  for (let page = 1; page <= 25; page++) {
    const jobs = await read<Page<Job>>("public-export/jobs?size=100&page=" + page);
    if (!jobs) break;
    for (const job of jobs.items) {
      if (job.visibility_scope === "public_export" && !job.is_local_only)
        links.push({ url: root + "/jobs/" + job.id });
    }
    if (page * 100 >= jobs.total) break;
  }
  return links;
}
