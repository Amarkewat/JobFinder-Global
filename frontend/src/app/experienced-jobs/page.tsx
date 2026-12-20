import { Results } from "@/components/results";
import type { Params } from "@/lib/data";

export const metadata = { title: "Experienced jobs" };

export default async function ExperiencedJobsPage({ searchParams }: { searchParams: Promise<Params> }) {
  return (
    <Results
      params={await searchParams}
      fixedExp="experienced"
      heading="Experienced jobs"
      subheading="Roles for professionals with prior work experience"
    />
  );
}
