import { Results } from "@/components/results";
import type { Params } from "@/lib/data";

export const metadata = { title: "Internships" };

export default async function InternshipsPage({ searchParams }: { searchParams: Promise<Params> }) {
  return (
    <Results
      params={await searchParams}
      fixedEmploymentType="Internship"
      heading="Internships"
      subheading="Verified and local private internship opportunities from authorized sources and manual entries"
    />
  );
}
