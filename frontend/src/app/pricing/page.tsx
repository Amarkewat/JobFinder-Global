import Link from "next/link";
export const metadata = { title: "Pricing" };
export default function Pricing() {
  return (
    <div className="wrap view">
      <div className="search-top">
        <h1>Plans and pricing</h1>
        <p>Job search is free. Try a 24-hour Premium trial or simulate a subscription locally. No money changes hands.</p>
      </div>
      <div className="cards">
        {[
          ["Free", "₹0", "Search jobs, explore companies and bookmark openings on this device."],
          ["Premium", "₹200", "Higher daily resume comparison allowance with Premium."],
          ["Premium Pro", "₹499", "The largest daily allowance for local resume matching."],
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
              <Link href="/account" className="btn mt-auto">Open local account</Link>
            )}
          </article>
        ))}
      </div>
    </div>
  );
}
