import Link from "next/link";
import { ArrowUpRight, CalendarPlus, Landmark, FileText } from "lucide-react";
import { read, type Job } from "@/lib/data";
import { FeedRefresh } from "./feed-refresh";
import "./government.css";

type Stats = { counts: Record<string, number>; states: Record<string, number> };
export const branches = {
  central: "Central Government", state: "State Government", banking: "Public sector banking",
  railway: "Railway", defence: "Defence", police: "Police Bharti", mpsc: "MPSC", ssc: "SSC", upsc: "UPSC",
  psu: "PSU", healthcare: "Healthcare", teaching: "Teaching", municipal: "Municipal",
  apprenticeship: "Apprenticeships", judiciary: "Judiciary", university: "Universities", contract: "Contract",
};
const portals = [
  ["UPSC", "https://www.upsc.gov.in/advertisements/"], ["SSC", "https://ssc.gov.in/home/notice-board"],
  ["MPSC", "https://mpsc.gov.in/"], ["State commissions", "https://cms.upsc.gov.in/state-public-service-commissions/"],
  ["National Career Service", "https://www.ncs.gov.in/pages/govt-job-vacancies.aspx"],
  ["Employment News", "https://employmentnews.gov.in/NewEmp/AllJobs.aspx?k=All"],
  ["Railway boards", "https://www.rrbapply.gov.in/"], ["IBPS", "https://www.ibps.in/"],
  ["Chhatrapati Sambhajinagar", "https://chhatrapatisambhajinagar.maharashtra.gov.in/en/notice_category/recruitment/"],
  ["Ahilyanagar", "https://ahilyanagar.maharashtra.gov.in/en/notice/mahsul-sevak-kotwal-recruitment-2026/"],
  ["Dharashiv", "https://dharashiv.maharashtra.gov.in/notice/mahsul-sevak-kotwal-post-recruitment-2026-taluka-dharashiv/"],
];

export async function GovernmentBrowse({country, query}: {country: string; query: string}) {
  const base = country ? "country=" + encodeURIComponent(country) : "";
  const data = await read<Stats>("government?" + base);
  if (!data) return null;
  const { counts, states } = data;
  const groups: [string, string, string][] = [
    ["latest", "Latest", ""], ["today", "Posted today", "recent_days=1"],
    ...(!country || country === "IN" ? [["MH", "Maharashtra", "state=Maharashtra"] as [string,string,string]] : []),
    ["closing", "Closing soon", "closing_soon=true"],
    ...Object.entries(branches).map(([key,label]): [string,string,string] => [key,label,"recruitment="+key]),
    ...["10th Pass","12th Pass","ITI","Diploma","Graduate","Postgraduate"].map(
      (label): [string,string,string] => [label,label,"qualification="+encodeURIComponent(label)]),
  ];
  const count = (key: string) => (key === "MH" ? states.Maharashtra : counts[key]) || 0;
  const chip = ([key,name,filter]: [string,string,string]) => {
    const params = new URLSearchParams([base, filter].filter(Boolean).join("&")).toString();
    const url = params ? "?" + params : "";
    return <Link key={key} prefetch={false} className="gov-filter" aria-current={url === query ? "page" : undefined}
      href={"/government-jobs" + url}>{name} <b>{count(key)}</b></Link>;
  };
  return <section className="gov-browse" aria-label="Government recruitment collections">
    <FeedRefresh />
    <div className="gov-summary"><Landmark size={24} />
      <strong>{counts.notices || 0} recruitment notices</strong>
      <span>{counts.posts || 0} post entries</span>
      <span>{counts.vacancies || 0} disclosed vacancies</span>
      {(counts.latest || 0) > (counts.notices || 0) && <span>{counts.latest - (counts.notices || 0)} individual listings</span>}
    </div>
    <div className="gov-links">{groups.filter(([key],i)=>i < 4 || count(key)>0).map(chip)}</div>
    <div className="gov-options">
      <details><summary>More categories</summary><div className="gov-links">
        {groups.filter(([key],i)=>i >= 4 && !count(key)).map(chip)}
      </div></details>
      {(!country || country === "IN") && <details open={!counts.latest}><summary>Official Indian recruitment portals ↗</summary>
        <p>External notices are separate from the local results.</p>
        <div className="gov-links">{portals.map(([name,url])=><a key={name} className="action" href={url}
          target="_blank" rel="noopener noreferrer">{name} ↗</a>)}</div>
      </details>}
    </div>
  </section>;
}

function date(value?: string | null) {
  return value ? new Date(value+"T12:00:00Z").toLocaleDateString("en-GB",{day:"numeric",month:"short",year:"numeric",timeZone:"UTC"}) : "Not confirmed";
}

export function RecruitmentDetail({job}: {job: Job}) {
  const r = job.recruitment;
  if (!r) return null;
  const ics = ["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//JobFinder//Recruitment//EN","BEGIN:VEVENT",
    "UID:jobfinder-"+job.id+"@localhost","DTSTAMP:"+new Date().toISOString().replaceAll(/[-:]/g,"").slice(0,15)+"Z",
    "DTSTART;VALUE=DATE:"+r.deadline.replaceAll("-",""),"SUMMARY:Application deadline - "+job.title.replace(/[\r\n,;\\]/g," "),
    "URL:"+job.apply_url,"BEGIN:VALARM","TRIGGER:-P1D","ACTION:DISPLAY","DESCRIPTION:Application closes tomorrow",
    "END:VALARM","END:VEVENT","END:VCALENDAR",""].join("\r\n");
  return <section className="gov-detail">
    <h2>Recruitment overview</h2>
    <p>{r.evidence}</p>
    <p>Review residency, language and registration requirements in the official document before applying.</p>
    <div className="gov-links my-4">
      <a className="btn primary" target="_blank" rel="noopener noreferrer" href={job.apply_url}>Apply online <ArrowUpRight size={17}/></a>
      <a className="btn" target="_blank" rel="noopener noreferrer" href={r.pdf}><FileText size={16}/> Official notification</a>
      {r.amendment_pdf && <a className="action" target="_blank" rel="noopener noreferrer" href={r.amendment_pdf}>Official amendment ↗</a>}
      <a className="action" target="_blank" rel="noopener noreferrer" href={r.website}>Official website ↗</a>
    </div>
    <h2>Important dates</h2>
    <dl className="gov-dates">{[["Notice issued",r.posted],["Opens",r.start],["Apply by",r.deadline],["Exam",r.exam]].map(([key,value])=>
      <div key={key}><dt>{key}</dt><dd>{date(value)}</dd></div>)}</dl>
    <a className="action inline-flex gap-2 items-center mt-3" download={"jobfinder-"+job.id+".ics"}
      href={"data:text/calendar;charset=utf-8,"+encodeURIComponent(ics)}><CalendarPlus size={17}/> Add a calendar reminder</a>
    <h2>Vacancies and eligibility</h2>
    <p>{r.posts.length} post entries · {r.total ?? "Undisclosed"} vacancies. Check the official notice for cut-off times, exceptions and horizontal reservations.</p>
    {r.posts.map((post,i)=><details key={i} open={r.posts.length <= 2}>
      <summary>{post.name} · {post.vacancies ?? "Count unknown"}</summary>
      {post.department && <p>{post.department}</p>}
      <div className="gov-links my-2">{Object.entries(post.categories).map(([k,v])=><span key={k} className="tag">{k} {v}</span>)}</div>
      <p><b>Qualifications</b> · {post.criteria || "Check the official notice"}</p>
      <p><b>Experience</b> · {post.experience || "Not confirmed"}</p>
      <p><b>Age</b> · Minimum {post.min_age ?? "unknown"} · Maximum {post.max_age ?? "unknown"}</p>
      <p>{post.relaxation || "Age concessions not confirmed"}</p>
      <p><b>Pay</b> · {post.pay || "Not confirmed"}</p>
    </details>)}
    <h2>Application fees</h2><p>{r.fees || "Not confirmed"}</p>
    <h2>Selection process</h2><p>{r.selection || "Not confirmed"}</p>
  </section>;
}
