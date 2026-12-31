import { notFound } from "next/navigation";
import Link from "next/link";
import { read, title } from "@/lib/data";
type Props = { params: Promise<{ slug: string }> };
async function guide({ params }: Props) {
  const { slug } = await params;
  if (!/^[a-z0-9-]+$/.test(slug)) notFound();
  const item = await read<{ title: string; slug: string; topic: string; body: string; release: string }>(
    "member/articles/" + slug,
  );
  if (!item) notFound();
  return item;
}
export async function generateMetadata(props: Props) {
  const article = await guide(props);
  return {
    title: article.title,
    description: article.body.slice(0, 150),
    openGraph: {type:"article", title:article.title, description:article.body.slice(0,150),
      publishedTime:article.release, url:"http://localhost:3000/guides/"+article.slug},
    alternates: { canonical: "http://localhost:3000/guides/" + article.slug },
  };
}
export default async function Article(props: Props) {
  const article = await guide(props);
  return (
    <article className="wrap view narrow break-words">
      <script type="application/ld+json" dangerouslySetInnerHTML={{__html:JSON.stringify({
        "@context":"https://schema.org","@type":"Article",headline:article.title,datePublished:article.release,
        articleSection:article.topic,description:article.body.slice(0,150),
        url:"http://localhost:3000/guides/"+article.slug
      }).replace(/</g,"\\u003c")}} />
      <Link className="action" href="/guides">
        Career guides
      </Link>
      <p className="muted my-4">
        {title(article.topic)} · {article.release.slice(0, 10)}
      </p>
      <h1>{article.title}</h1>
      <div className="whitespace-pre-wrap leading-8 mt-6">{article.body}</div>
    </article>
  );
}
