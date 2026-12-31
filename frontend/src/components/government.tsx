import { textOnlySource } from "@/lib/source-links";
import Link from "next/link";
import { ArrowUpRight, CalendarPlus, Landmark, FileText } from "lucide-react";
import { read, type Job } from "@/lib/data";
import { FeedRefresh } from "./feed-refresh";
import "./government.css";

type Stats = { state_counts?:Record<string,Record<string,number>>; maharashtra?:{districts:Record<string,string>;portals:Record<string,string>}; counts: Record<string, number>; states: Record<string, number>; districts: Record<string,number>; coverage: {name:string;listings:number}[] };
export const branches = {
  central: "Central Government", state: "State Government", banking: "Public sector banking",
  railway: "Railway", defence: "Defence", police: "Police Bharti", mpsc: "MPSC", ssc: "SSC", upsc: "UPSC",
  psu: "PSU", healthcare: "Healthcare", teaching: "Teaching", municipal: "Municipal",
  talathi:"Talathi", zilla_parishad:"Zilla Parishad", education:"Education", apprenticeship: "Apprenticeships", judiciary: "Judiciary", university: "Universities", contract: "Contract",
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

export function language(value?: string | null) {
  return value === "mr" || value === "hi" ? value : "en";
}

function translator(lang: string) {
  return (en: string, mr: string, hi: string) => lang === "mr" ? mr : lang === "hi" ? hi : en;
}

export async function GovernmentBrowse({country, query}: {country: string; query: string}) {
  const active = new URLSearchParams(query);
  const lang = language(active.get("lang"));
  const t = translator(lang);
  const base = new URLSearchParams();
  if (country) base.set("country", country);
  const data = await read<Stats>("government?" + base);
  if (!data) return null;
  const { counts, states, districts, coverage } = data;
  if (lang !== "en") base.set("lang", lang);
  const names:Record<string,string> = {
    central:t("Central Government","केंद्र सरकार","केंद्र सरकार"), state:t("State Government","राज्य शासन","राज्य सरकार"),
    police:t("Police Bharti","पोलीस भरती","पुलिस भर्ती"), banking:t("Banking jobs","बँक भरती","बैंक भर्ती"),
    railway:t("Railway jobs","रेल्वे भरती","रेलवे भर्ती"), ssc:t("SSC recruitment","SSC भरती","SSC भर्ती"),
    upsc:t("UPSC recruitment","UPSC भरती","UPSC भर्ती"), mpsc:t("MPSC recruitment","MPSC भरती","MPSC भर्ती"),
  };
  function link(params:URLSearchParams) {
    return "/government-jobs" + (params.size ? "?" + params : "");
  }
  function chip(label:string, number:number, field?:string, value?:string) {
    const next = new URLSearchParams(base);
    if (field && value) next.set(field,value);
    const current = next.size === active.size && [...next].every(([k,v])=>active.get(k)===v);
    return <Link key={label} prefetch={false} className="gov-filter" aria-current={current?"page":undefined}
      href={link(next)}>{label} <b>{number || 0}</b></Link>;
  }
  const selectedState=active.get("state") || "";
  const regional=data.state_counts?.[selectedState];
  const india = !country || country === "IN";
  return <section className="gov-browse" lang={lang} aria-label="Government recruitment collections">
    <FeedRefresh />
    <nav className="gov-links" aria-label="Language">
      {Object.entries({en:"English",mr:"मराठी",hi:"हिन्दी"}).map(([k,v])=>{
        const params=new URLSearchParams(active);
        if(k==="en") params.delete("lang"); else params.set("lang",k);
        return <Link key={k} lang={k} className="gov-filter" prefetch={false}
          aria-current={lang===k?"page":undefined} href={link(params)}>{v}</Link>;
      })}
    </nav>
    {selectedState && india && <p className="mb-2 font-semibold">{t("All India totals","संपूर्ण भारत","पूरे भारत के आँकड़े")}</p>}
    <div className="gov-summary"><Landmark size={24} />
      <strong>{counts.notices || 0} {t("recruitment notices","भरती जाहिराती","भर्ती सूचनाएँ")}</strong>
      <span>{counts.unique_posts || 0} {t("distinct post names","वेगवेगळी पदनावे","अलग पदनाम")}</span>
      <span>{counts.posts || 0} {t("post entries","पद नोंदी","पद प्रविष्टियाँ")}</span>
      <span>{counts.vacancies || 0} {t("disclosed vacancies","जाहीर जागा","घोषित रिक्तियाँ")}</span>
      <span>{counts.organizations || 0} {t("organizations","संस्था","संगठन")}</span>
    </div>
    {!!counts.undisclosed && <p className="mb-3">{t("Notices without a vacancy count","जागांची संख्या उपलब्ध नसलेल्या जाहिराती","रिक्तियों की संख्या के बिना सूचनाएँ")} · {counts.undisclosed}</p>}
    <div className="gov-links">
      {chip(t("Latest","नवीन भरती","नवीनतम भर्तियाँ"),counts.latest)}
      {chip(t("Posted today","आज प्रसिद्ध","आज प्रकाशित"),counts.today,"recent_days","1")}
      {india && chip(t("Maharashtra Bharti","महाराष्ट्र भरती","महाराष्ट्र भर्ती"),states.Maharashtra,"state","Maharashtra")}
      {Object.entries(names).map(([key,name])=>chip(name,counts[key],"recruitment",key))}
      {chip(t("Closing soon","अंतिम तारीख जवळ","जल्द समाप्त"),counts.closing,"closing_soon","true")}
    </div>
    {india && regional && <aside className="panel p-4 mt-4">
      <strong>{selectedState} · {regional.notices} {t("recruitment notices","भरती जाहिराती","भर्ती सूचनाएँ")}</strong>
      <p>{regional.posts} {t("post entries","पद नोंदी","पद प्रविष्टियाँ")} · {regional.vacancies} {t("disclosed vacancies","जाहीर जागा","घोषित रिक्तियाँ")} · {t("Notices without a vacancy count","जागांची संख्या उपलब्ध नसलेल्या जाहिराती","रिक्तियों की संख्या के बिना सूचनाएँ")} · {regional.undisclosed}</p>
    </aside>}
    {india && active.get("state")==="Maharashtra" && !states.Maharashtra &&
      <aside className="panel p-4 mt-4">
        <p>{t("No verified Maharashtra listings in the local index. Check these official recruitment pages directly.",
          "स्थानिक यादीत महाराष्ट्रातील पडताळलेल्या जाहिराती नाहीत. अधिकृत भरती संकेतस्थळे पहा.",
          "स्थानीय सूची में महाराष्ट्र की सत्यापित भर्तियाँ नहीं हैं। आधिकारिक भर्ती पेज देखें।")}</p>
        <div className="gov-links mt-2">
          {[["MPSC","https://mpsc.gov.in/"],["Pune","https://pune.gov.in/en/notice_category/recruitment/"],
            ["Gadchiroli","https://gadchiroli.gov.in/notice_category/recruitment/"],
            ["ZP Palghar","https://www.zppalghar.gov.in/en/notice-category/recruitments/"],
            ["AIIMS Nagpur","https://aiimsnagpur.edu.in/recruitment"]].map(([name,url])=>
            <a key={name} className="action" href={url} target="_blank" rel="noopener noreferrer">{name} ↗</a>)}
        </div>
      </aside>}
    <div className="gov-options">
      {india && data.maharashtra && <details><summary>{t("Maharashtra directory","महाराष्ट्र जिल्हे","महाराष्ट्र के ज़िले")}</summary>
        <p className="mt-3">{t("Official links open separately. Counts show verified local results only.","अधिकृत दुवे स्वतंत्रपणे उघडतील. संख्या स्थानिक जाहिरातींची आहे.","आधिकारिक लिंक अलग खुलेंगे। संख्या स्थानीय सूचनाओं की है।")}</p>
        <div className="gov-links">{Object.entries(data.maharashtra.portals).map(([name,url])=>
          <a className="action" target="_blank" rel="noopener noreferrer" key={name} href={url}>{name} ↗</a>)}</div>
        <div className="grid gap-2 grid-cols-1 sm:grid-cols-2 md:grid-cols-3 mt-4">
          {Object.entries(data.maharashtra.districts).sort(([a],[b])=>a.localeCompare(b)).map(([name,url])=>{
            const params=new URLSearchParams(base);
            params.set("state","Maharashtra");params.set("district",name);
            return <div key={name} className="panel flex justify-between items-center px-3 py-2 gap-2">
              <Link prefetch={false} href={link(params)}>{name} · {districts[name]||0}</Link>
              <a className="action" target="_blank" rel="noopener noreferrer" href={url} aria-label={name+" official website"}>↗</a></div>;
          })}
        </div>
      </details>}
      <details><summary>{t("By qualification","पात्रतेनुसार","योग्यता के अनुसार")}</summary>
        <div className="gov-links">{["10th Pass","12th Pass","ITI","Diploma","Graduate","Postgraduate","PhD"].map(q=>chip(q,counts[q],"qualification",q))}</div>
      </details>
      {india && <details><summary>{t("States and territories","राज्ये व केंद्रशासित प्रदेश","राज्य और केंद्र शासित प्रदेश")}</summary>
        <div className="gov-links">{coverage.map(r=>chip(r.name,r.listings,"state",r.name))}</div>
      </details>}
      <details><summary>{t("By district","जिल्ह्यानुसार","ज़िले के अनुसार")}</summary>
        <div className="gov-links">{Object.entries(districts).map(([name,n])=>chip(name,n,"district",name))}
          {!Object.keys(districts).length && <p>{t("No active notice specifies a district.","जाहिरातींमध्ये जिल्हा नमूद नाही.","सूचनाओं में ज़िला नहीं दिया गया है।")}</p>}
        </div>
      </details>
      <details><summary>{t("More categories","इतर प्रकार","अन्य श्रेणियाँ")}</summary><div className="gov-links">
        {Object.entries(branches).filter(([key])=>!(key in names)).map(([key,label])=>chip(label,counts[key],"recruitment",key))}
      </div></details>
      {india && <details open={!counts.latest}><summary>{t("Official Indian recruitment portals","अधिकृत भरती संकेतस्थळे","आधिकारिक भर्ती पोर्टल")} ↗</summary>
        <p>{t("External notices are separate from the local results.","बाह्य जाहिराती स्थानिक निकालांपेक्षा वेगळ्या आहेत.","बाहरी सूचनाएँ स्थानीय परिणामों से अलग हैं।")}</p>
        <div className="gov-links">{portals.map(([name,url])=><a key={name} className="action" href={url}
          target="_blank" rel="noopener noreferrer">{name} ↗</a>)}</div>
      </details>}
    </div>
  </section>;
}

function date(lang:string, value?: string | null) {
  return value ? new Date(value+"T12:00:00Z").toLocaleDateString(lang==="en"?"en-GB":lang+"-IN",{day:"numeric",month:"short",year:"numeric",timeZone:"UTC"}) : translator(lang)("Not confirmed","पुष्टी बाकी","पुष्टि बाकी");
}

export function RecruitmentDetail({job, lang="en"}: {job: Job; lang?:string}) {
  const t=translator(lang);
  const r = job.recruitment;
  if (!r) return null;
  const unknown=t("Not confirmed","पुष्टी बाकी","पुष्टि बाकी");
  const textOnly=textOnlySource(job.source_url);
  const ics = ["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//JobFinder//Recruitment//EN","BEGIN:VEVENT",
    "UID:jobfinder-"+job.id+"@localhost","DTSTAMP:"+new Date().toISOString().replaceAll(/[-:]/g,"").slice(0,15)+"Z",
    "DTSTART;VALUE=DATE:"+r.deadline.replaceAll("-",""),"SUMMARY:Application deadline - "+job.title.replace(/[\r\n,;\\]/g," "),
    ...(textOnly?[]:["URL:"+job.apply_url]),"BEGIN:VALARM","TRIGGER:-P1D","ACTION:DISPLAY","DESCRIPTION:Application closes tomorrow",
    "END:VALARM","END:VEVENT","END:VCALENDAR",""].join("\r\n");
  return <section className="gov-detail" lang={lang}>
    <h2>{t("Recruitment overview","भरतीचा आढावा","भर्ती का विवरण")}</h2>
    <p>{r.evidence}</p>
    <p>{t("Check residency, language and registration requirements in the official notice.",
      "अधिकृत जाहिरातीत निवास, भाषा व नोंदणीच्या अटी तपासा.","आधिकारिक सूचना में निवास, भाषा और पंजीकरण की शर्तें देखें।")}</p>
    {textOnly ? <div className="my-4">
      <strong>{r.issuer}</strong>
      <p>{t("Open the official Mumbai Port Authority website. Choose People & Career → Jobs → Advertisements. Find the advertisement number below and check the full instructions before applying.",
        "मुंबई बंदर प्राधिकरणाच्या अधिकृत संकेतस्थळावर People & Career → Jobs → Advertisements मध्ये जाहिरात क्रमांक शोधा. अर्ज करण्यापूर्वी सर्व सूचना वाचा.",
        "मुंबई पत्तन प्राधिकरण की आधिकारिक वेबसाइट पर People & Career → Jobs → Advertisements में विज्ञापन संख्या खोजें। आवेदन से पहले पूरा नोटिस पढ़ें।")}</p>
    </div> : <div className="gov-links my-4">
      <a className="btn primary" target="_blank" rel="noopener noreferrer" href={job.apply_url}>{job.apply_url==="https://recruitment.ssb.gov.in/notificationUrl" ? t("Application instructions","अर्जाच्या सूचना","आवेदन निर्देश") : t("Apply online","ऑनलाइन अर्ज","ऑनलाइन आवेदन")} <ArrowUpRight size={17}/></a>
      <a className="btn" target="_blank" rel="noopener noreferrer" href={r.pdf}><FileText size={16}/>{t("Official notification","अधिकृत जाहिरात","आधिकारिक सूचना")}</a>
      {r.amendment_pdf && <a className="action" target="_blank" rel="noopener noreferrer" href={r.amendment_pdf}>Official amendment ↗</a>}
      <a className="action" target="_blank" rel="noopener noreferrer" href={r.website}>{t("Official website","अधिकृत संकेतस्थळ","आधिकारिक वेबसाइट")} ↗</a>
    </div>}
    <h2>{t("Important dates","महत्त्वाच्या तारखा","महत्वपूर्ण तिथियाँ")}</h2>
    <dl className="gov-dates">{[[t("Notice issued","प्रसिद्धी दिनांक","प्रकाशन तिथि"),r.posted],[t("Opens","अर्ज सुरू","आवेदन शुरू"),r.start],[t("Apply by","अंतिम दिनांक","अंतिम तिथि"),r.deadline],[t("Exam","परीक्षा","परीक्षा"),r.exam]].map(([key,value])=>
      <div key={key}><dt>{key}</dt><dd>{date(lang,value)}</dd></div>)}</dl>
    {r.closes_ist && <p>{t("Closing time","अंतिम वेळ","अंतिम समय")} · {r.closes_ist} IST</p>}
    <a className="action inline-flex gap-2 items-center mt-3" download={"jobfinder-"+job.id+".ics"}
      href={"data:text/calendar;charset=utf-8,"+encodeURIComponent(ics)}><CalendarPlus size={17}/>{t("Add a calendar reminder","दिनदर्शिकेत स्मरणपत्र जोडा","कैलेंडर में अनुस्मारक जोड़ें")}</a>
    <h2>{t("Vacancies and eligibility","जागा आणि पात्रता","रिक्तियाँ और पात्रता")}</h2>
    <p>{r.posts.length ? r.posts.length+" "+t("post entries","पद नोंदी","पद प्रविष्टियाँ") : t("Post breakdown unavailable","पदांचा तपशील उपलब्ध नाही","पदों का विवरण उपलब्ध नहीं है")} · {r.total ?? "—"} {t("vacancies","जागा","रिक्तियाँ")}. {t("Check the official notice for cut-off times, exceptions and horizontal reservations.","अंतिम वेळ, सवलती व समांतर आरक्षणासाठी जाहिरात पहा.","अंतिम समय, छूट और क्षैतिज आरक्षण के लिए आधिकारिक सूचना देखें।")}</p>
    {r.posts.map((post,i)=><details key={i} open={r.posts.length <= 2}>
      <summary>{post.name} · {post.vacancies ?? unknown}</summary>
      {post.department && <p>{post.department}</p>}
      <div className="gov-links my-2">{Object.entries(post.categories).map(([k,v])=><span key={k} className="tag">{k} {v}</span>)}</div>
      <p><b>{t("Qualifications","पात्रता","योग्यता")}</b> · {post.criteria || t("Check the official notice","अधिकृत जाहिरात पहा","आधिकारिक सूचना देखें")}</p>
      <p><b>{t("Experience","अनुभव","अनुभव")}</b> · {post.experience || unknown}</p>
      <p><b>{t("Age","वय","आयु")}</b> · {t("Minimum","किमान","न्यूनतम")} {post.min_age ?? "—"} · {t("Maximum","कमाल","अधिकतम")} {post.max_age ?? "—"}</p>
      <p>{post.relaxation || t("Age concessions not confirmed","वयातील सवलतीची पुष्टी बाकी","आयु में छूट की पुष्टि बाकी")}</p>
      <p><b>{t("Pay","वेतन","वेतन")}</b> · {post.pay || unknown}</p>
    </details>)}
    <h2>{t("Application fees","अर्ज शुल्क","आवेदन शुल्क")}</h2><p>{r.fees || unknown}</p>
    <h2>{t("Selection process","निवड प्रक्रिया","चयन प्रक्रिया")}</h2><p>{r.selection || unknown}</p>
  </section>;
}
