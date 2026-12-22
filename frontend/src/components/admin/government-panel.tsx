"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { request, uploadFile } from "@/lib/data";

const path = "/api/v1/admin/government";
type Source = {id:number; name:string; url:string; kind:string; manual:boolean; status:string; schedule:boolean;
  minutes?:number; last?:string; next?:string; reason?:string; evidence?:string};
type Center = {
  counts:Record<string,number>; stages:Record<string,number>; worker:string; sources: Source[];
  history:{id:number; stage:string; reason:string; title?:string; source:number}[];
  failures:{id:number; source:number; date:string; notes:string}[];
  deadlines:{id:number; title:string; deadline:string}[];
};
type Preview = {match:string;job_id?:number;notice:Record<string,unknown>; weak_pages:number[]; ocr_pages:number[]};
const blank = {advertisement:"",title:"",issuer:"",country:"IN",state:"",action:"new",tags:[],posted:"",start:null,
  deadline:"",exam:null,application:"",website:"",pdf:"",fees:null,selection:null,evidence:"",total:null,
  posts:[{name:"",department:null,vacancies:null,criteria:null,qualifications:[],min_age:null,max_age:null,
    pay:null,experience:null,relaxation:null,categories:{}}]};
const stamp=(iso?:string)=>iso ? new Date(iso+"Z").toLocaleString("en-GB") : "—";

type NoticeFields = Record<string, string | number | null | string[]>;
type EditableNotice = {posts: NoticeFields[]} & Record<string,unknown>;
const fields = ["title","issuer","advertisement","state","district","posted","start","deadline","exam","pdf",
  "application","website","evidence","total","fees","selection","tags"];
const postFields = ["name","department","vacancies","criteria","qualifications","min_age","max_age","relaxation","experience","pay"];
const fieldLabels:Record<string,string> = {
  issuer:"Recruiting authority",advertisement:"Advertisement number",posted:"Issued",start:"Opens",deadline:"Closes",
  pdf:"Official notification PDF",application:"Official application URL",website:"Official website",evidence:"Verification notes",
  total:"Advertised vacancies",tags:"Types, separated by commas",name:"Post name",qualifications:"Education labels, separated by commas",
  min_age:"Minimum age",max_age:"Maximum age",criteria:"Required qualifications",relaxation:"Age relaxations"
};
function NoticeEditor({value,change}:{value:string;change:(v:string)=>void}) {
  let record:EditableNotice;
  try { record=JSON.parse(value) }
  catch { return <p role="alert">Finish editing the structured data to return to the form.</p> }
  if(!record || !Array.isArray(record.posts) || record.posts.some(p=>!p || typeof p!=="object"))return <p>Enter the notice fields and posts in the structured data below.</p>;
  const update=(data:EditableNotice)=>change(JSON.stringify(data,null,2));
  function field(key:string,index?:number){
    const value=index===undefined?record[key]:record.posts[index][key];
    const type=["posted","start","deadline","exam"].includes(key)?"date":
      ["min_age","max_age","vacancies","total"].includes(key)?"number":
      ["website","application","pdf"].includes(key)?"url":"text";
    const label=fieldLabels[key] || key[0].toUpperCase()+key.slice(1);
    const input=Array.isArray(value)?value.join(","):String(value ?? "");
    function set(raw:string){
      const next=["tags","qualifications"].includes(key)?raw.split(","):raw===""?null:type==="number"?Number(raw):raw;
      if(index===undefined) update({...record,[key]:next});
      else update({...record,posts:record.posts.map((p,i)=>i===index?{...p,[key]:next}:p)});
    }
    return <label key={key} className="grid gap-1 text-sm min-w-0">{label}
      <input className="field w-full" type={type} value={input} onChange={e=>set(e.target.value)}/>
    </label>;
  }
  return <>
    <label className="grid gap-1 my-3">Notice type
      <select className="field" value={String(record.action || "new")} onChange={e=>update({...record,action:e.target.value})}>
        <option value="new">New advertisement</option><option value="extension">Deadline extension</option>
        <option value="corrigendum">Corrected advertisement</option><option value="cancelled">Cancellation</option>
      </select>
    </label>
    <div className="grid gap-3 sm:grid-cols-2">{fields.map(k=>field(k))}</div>
    <h3 className="my-4">Posts and eligibility</h3>
    {record.posts.map((post,i)=><details className="my-2" key={i} open={record.posts.length===1}>
      <summary className="cursor-pointer font-semibold">{i+1}. {String(post?.name || "Untitled post")}</summary>
      <div className="grid gap-3 my-2 sm:grid-cols-2">{postFields.map(k=>field(k,i))}</div>
      <p>Category counts · {JSON.stringify(post?.categories || {})}</p>
      <button className="action" onClick={()=>update({...record,posts:record.posts.filter((_,n)=>n!==i)})}>Remove this post</button>
    </details>)}
    <button className="btn my-2" onClick={()=>update({...record,posts:[...record.posts,{}]})}>Add a post</button>
  </>;
}

export function GovernmentPanel() {
  const [data,setData]=useState<Center>();
  const [text,setText]=useState(JSON.stringify(blank,null,2));
  const [error,setError]=useState("");
  const [feedback,setFeedback]=useState("");
  const [filter,setFilter]=useState("");
  const [busy,setBusy]=useState(false);
  const [ocr,setOcr]=useState(false);
  const [verified,setVerified]=useState(false);
  const [review,setReview]=useState<number>();
  const [source,setSource]=useState("");
  useEffect(()=>{
    let active=true;
    const load=()=>request<Center>(path).then(result=>{if(active)setData(result)}).catch(e=>{if(active)setError(e.message)});
    void load();
    const timer=window.setInterval(()=>{if(document.visibilityState==="visible")void load()},15000);
    return ()=>{active=false;window.clearInterval(timer)};
  },[]);
  async function run(action:()=>Promise<string>) {
    setBusy(true);setError("");setFeedback("");
    try {setFeedback(await action());setData(await request<Center>(path))}
    catch(e){setError(e instanceof Error ? e.message : "Request failed")}
    finally{setBusy(false)}
  }
  function scan(id?:number){
    void run(async()=>{
      const rows=await request<{name:string;scheduled:string}[]>(path+"/scan"+(id?"?source_id="+id:""),{method:"POST",body:"{}"});
      return rows.map(x=>x.name+" · "+stamp(x.scheduled)).join(" / ");
    });
  }
  function view(value:unknown,key?:number) {
    setReview(key);setText(JSON.stringify(value,null,2));setVerified(false);
  }
  if(!data)return <p role="status">{error || "Loading recruitment data…"}</p>;
  const allowed=data.sources.filter(s=>s.manual);
  const choices=data.sources.filter(s=>s.name.toLowerCase().includes(filter.toLowerCase()));
  const selected=Number(source || allowed[0]?.id);
  return <div className="grid gap-5 min-w-0">
    <section className="panel detail">
      <div className="flex gap-3 flex-wrap items-center justify-between">
        <h2>Private worker · {data.worker}</h2>
        <button className="btn primary" disabled={busy || data.worker!=="running" || !data.sources.some(s=>s.schedule || s.manual)}
          onClick={()=>scan()}>Scan all eligible government sources</button>
      </div>
      <div className="flex flex-wrap gap-2 my-3">
        {["latest","notices","posts","vacancies"].map(k=><span className="tag" key={k}>{data.counts[k]||0} {k==="latest"?"active listings":k}</span>)}
        {["queued","review","duplicate","failed"].map(k=><span className="tag" key={k}>{data.stages[k]||0} {k}</span>)}
      </div>
      <p>Scans respect permission holds and cooldowns. Goa uses a local PDF inbox. Only files you put in data/government-inbox/gssc are checked every five minutes. No Goa website polling.</p>
      <Link className="action" href="/admin/automation">Manage automation and intervals →</Link>
      {error && <p role="alert">{error}</p>}{feedback && <p role="status">{feedback}</p>}
    </section>
    <details className="panel detail">
      <summary className="cursor-pointer font-bold">Source registry · {data.sources.length} sources</summary>
      <input className="field my-3" placeholder="Filter sources" value={filter} onChange={e=>setFilter(e.target.value)}/>
      <div className="max-h-96 overflow-auto">
        {choices.map(s=><div className="py-3 border-b border-[var(--edge)]" key={s.id}>
          <a className="action" href={s.url} target="_blank" rel="noopener noreferrer">{s.name} ↗</a>
          <span> · {s.kind} · {s.status} · {s.manual?"Verified manual import":s.schedule?"Eligible schedule":"No active grant"}</span>
          {s.evidence?.startsWith("https://") && <a className="action" href={s.evidence} target="_blank" rel="noopener noreferrer"> · Evidence ↗</a>}
          {s.reason && <p>{s.reason}</p>}
          {s.manual && <button className="btn" disabled={busy || data.worker!=="running"} onClick={()=>scan(s.id)}>Scan local inbox now</button>}
          {s.schedule && <div className="flex gap-3 flex-wrap items-center">
            <button className="btn" disabled={busy || data.worker!=="running"} onClick={()=>scan(s.id)}>Scan now</button>
            <span>Every {s.minutes} min · Last {stamp(s.last)} · Next {stamp(s.next)}</span>
          </div>}
        </div>)}
      </div>
    </details>
    <section className="panel detail min-w-0">
      <h2>Notification PDF or manual entry</h2>
      <p>Review the extracted facts against the original. Missing dates must stay null. Use YYYY-MM-DD for known dates.</p>
      <div className="flex gap-3 my-3 flex-wrap">
        <select className="field" aria-label="Approved issuer" value={selected || ""} onChange={e=>{setSource(e.target.value);setVerified(false)}}>
          {allowed.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}
        </select>
        <label><input type="checkbox" checked={ocr} onChange={e=>setOcr(e.target.checked)}/> Local OCR if needed</label>
        <input type="file" className="field max-w-full" aria-label="Notification PDF" accept="application/pdf" disabled={busy} onChange={e=>{
          const file=e.target.files?.[0];
          if(file)void run(async()=>{
            if(file.size>6*1024*1024)throw Error("Maximum file size is 6 MiB");
            const result=await uploadFile<Preview>(path+"/preview?ocr="+ocr,file);
            view(result.notice);
            if(result.match==="duplicate")return "Same PDF already indexed for job #"+result.job_id+". No import needed.";
            if(result.match==="changed")return "PDF changed for job #"+result.job_id+". Check for a corrigendum, extension or cancellation.";
            return "Preview ready · "+result.weak_pages.length+" weak pages · "+result.ocr_pages.length+" OCR pages. Verify each field.";
          });
        }}/>
        <button className="btn" onClick={()=>view(blank)}>New manual entry</button>
      </div>
      <h3 className="mt-4">Extracted notification preview</h3>
      <NoticeEditor value={text} change={v=>{setText(v);setVerified(false)}}/>
      <details><summary className="cursor-pointer">Edit category counts and structured data</summary>
      <label>Notice JSON
        <textarea className="field w-full font-mono text-sm" style={{height:"20rem"}} value={text}
          onChange={e=>{setText(e.target.value);setVerified(false)}}/>
      </label></details>
      <p>Use the exact issuer, advertisement number and official links. For changes, choose extension, corrigendum or cancelled in the action field. Enter state or central in Types. For Goa use Goa Staff Selection Commission, https://gssc.goa.gov.in/ and the official CBES advertisement page.</p>
      <label className="block my-3"><input type="checkbox" checked={verified} onChange={e=>setVerified(e.target.checked)}/> I verified the government employer, official document, dates and permitted use.</label>
      <button className="btn primary" disabled={!verified || !allowed.some(s=>s.id===selected) || busy} onClick={()=>void run(async()=>{
        const result=await request<{id:number}>(path+"/entry",{method:"POST",body:JSON.stringify({
          notice:JSON.parse(text),verified:true,source_id:selected,review_id:review})});
        setVerified(false);setReview(undefined);return "Queued local verification #"+result.id;
      })}>Queue verified notice</button>
      {error && <p role="alert">{error}</p>}{feedback && <p>{feedback}</p>}
    </section>
    <section className="panel detail"><h2>Verification history</h2>
      {data.history.map(r=><div key={r.id} className="my-2">
        <button className="action" onClick={()=>void run(async()=>{
          view(await request(path+"/review/"+r.id),["review","failed"].includes(r.stage)?r.id:undefined);
          setSource(String(r.source));return "Loaded notice #"+r.id;
        })}>#{r.id} {r.title || "View notice"}</button> · {r.stage} {r.reason}</div>)}
      {!data.history.length && <p>No notices submitted yet.</p>}
      <h2>Closing dates</h2>
      {data.deadlines.map(d=><p key={d.id}>{d.deadline} · <Link className="action" href={"/jobs/"+d.id}>{d.title}</Link></p>)}
      <h2>Recent failed scans</h2>
      {data.failures.map(f=><p key={f.id}>{stamp(f.date)} · Source #{f.source} · {f.notes}</p>)}
      {!data.failures.length && <p>No failed scans recorded.</p>}
    </section>
  </div>;
}
