import { Results } from "@/components/results";
import type { Params } from "@/lib/data";
export const metadata = { title: "Find jobs" };
export default async function Jobs({ searchParams }: { searchParams: Promise<Params> }) {
  return <Results params={await searchParams} />;
}
