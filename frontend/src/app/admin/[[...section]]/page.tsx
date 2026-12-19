import { notFound } from "next/navigation";
import { Dashboard } from "@/components/admin/dashboard";
import { modules } from "@/components/admin/catalog";
import "./admin.css";

export const metadata = { title: "Local admin", robots: { index: false, follow: false } };
export default async function Admin({ params }: { params: Promise<{ section?: string[] }> }) {
  const slug = (await params).section?.join("/") || "";
  if (!modules.some((m) => m.slug === slug)) notFound();
  return <Dashboard slug={slug} key={slug} />;
}
