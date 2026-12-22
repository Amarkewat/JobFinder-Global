import Link from "next/link";
import { read, title } from "@/lib/data";
import { Offline } from "@/components/discovery";

export const metadata = { title: "Career guides", alternates: { canonical: "http://localhost:3000/guides" } };
export const dynamic = "force-dynamic";
export default async function Guides() {
  const guides = await read<{ slug: string; topic: string; title: string }[]>("member/articles");
  return (
    <div className="wrap view">
      <h1>Career guides</h1>
      {!guides ? (
        <Offline />
      ) : guides.length ? (
        <div className="cards my-6">
          {guides.map((g) => (
            <Link key={g.slug} className="panel card" href={"/guides/" + g.slug}>
              <p className="muted">{title(g.topic)}</p>
              <h3>{g.title}</h3>
            </Link>
          ))}
        </div>
      ) : (
        <p className="muted mt-4">No reviewed guides have been released yet.</p>
      )}
    </div>
  );
}
