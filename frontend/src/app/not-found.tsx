import Link from "next/link";
export default function Missing() {
  return (
    <div className="wrap view narrow text-center">
      <h1>Page unavailable</h1>
      <p className="my-5">This page may have moved or the listing may have closed.</p>
      <Link href="/" className="action">
        Return home →
      </Link>
    </div>
  );
}
