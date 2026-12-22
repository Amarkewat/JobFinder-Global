import Workspace from "./workspace";
import "./workspace.css";

export const metadata = { title: "My career", robots: { index: false, follow: false } };
export default async function Account({ searchParams }: { searchParams: Promise<{ job?: string }> }) {
  const { job } = await searchParams;
  return <Workspace job={job && /^\d+$/.test(job) ? Number(job) : undefined} />;
}
