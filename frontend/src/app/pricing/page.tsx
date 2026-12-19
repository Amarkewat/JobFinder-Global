import Link from "next/link";
export const metadata = { title: "Pricing" };
export default function Pricing() {
  return (
    <div className="wrap view">
      <div className="search-top">
        <h1>Plans and pricing</h1>
        <p>Job search is free. Paid plans and a 24-hour trial are planned for a future release.</p>
      </div>
      <div className="cards">
        {[
          ["Free", "₹0", "Search jobs, explore companies and bookmark openings on this device."],
          ["Premium", "₹200", "Planned tools include job alerts and application tracking."],
          ["Premium Pro", "₹499", "Planned extras include resume tools and personalized matching."],
        ].map(([name, price, copy], i) => (
          <article className="panel card" key={name}>
            <h3>{name}</h3>
            <h2 className="my-5">
              {price}
              <small className="muted text-sm"> / month</small>
            </h2>
            <p className="mb-6">{copy}</p>
            {i === 0 ? (
              <Link className="btn primary mt-auto" href="/jobs">
                Browse jobs
              </Link>
            ) : (
              <span className="tag self-start mt-auto">Coming soon</span>
            )}
          </article>
        ))}
      </div>
    </div>
  );
}
