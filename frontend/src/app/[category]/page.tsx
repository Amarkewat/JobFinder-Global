import { notFound } from "next/navigation";
import { Results } from "@/components/results";
import { categories, categoriesPath, label, type Params } from "@/lib/data";

type Props = { params: Promise<{ category: string }>; searchParams: Promise<Params> };
async function getCategory(params: Props["params"]) {
  const slug = (await params).category;
  return categories.find((c) => categoriesPath(c) === "/" + slug) || notFound();
}
export async function generateMetadata({ params }: Props) {
  return { title: label(await getCategory(params)) };
}
export default async function CategoryPage({ params, searchParams }: Props) {
  return <Results params={await searchParams} category={await getCategory(params)} />;
}
