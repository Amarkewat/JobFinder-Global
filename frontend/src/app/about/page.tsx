import Link from "next/link";
export const metadata = { title: "About" };
export default function About() {
  return (
    <div className="wrap view narrow">
      <article className="panel detail">
        <h1>About JobFinder Global</h1>
        <p>
          We bring openings from employers and authorized job sources into one searchable directory,
          starting with India and extending worldwide.
        </p>
        <h2>How jobs reach the directory</h2>
        <p>
          Each vacancy goes through manual review before publication. We require documented collection
          and reuse rights for third-party sources. Listings with a past deadline are hidden.
        </p>
        <h2>Applying for a job</h2>
        <p>
          Follow the application link to the employer or recruitment platform. Check the destination and
          closing date before sharing personal information.
        </p>
        <Link className="action mt-6" href="/contact">
          Report a listing or get in touch →
        </Link>
      </article>
    </div>
  );
}
