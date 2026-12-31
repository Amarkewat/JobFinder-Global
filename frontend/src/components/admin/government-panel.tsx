"use client";

import { textOnlySource } from "@/lib/source-links";
import { useEffect, useState } from "react";
import Link from "next/link";
import { request, uploadFile } from "@/lib/data";

const path = "/api/v1/admin/government";
type Source = {id:number; name:string; url:string; kind:string; manual:boolean; inbox:boolean; disposition:string;local_display:boolean;collection:boolean;commercial:boolean;republication:boolean;permission:string; status:string; schedule:boolean;
  minutes?:number; last?:string; next?:string; reason?:string; evidence?:string};
type Center = {
  scheduler:boolean; busy:boolean; authorized:number; indian_automated:number; registry:number; new_day:number; received_day:number;
  coverage:{name:string;listings:number}[];
  pdf:{available:boolean;phase:string;last?:string;next?:string;files:number;failures:number};
  counts:Record<string,number>; stages:Record<string,number>; worker:string; sources: Source[];
  history:{id:number; created:string; stage:string; reason:string; title?:string; source:number}[];
  failures:{id:number; source:number; date:string; notes:string}[];
  deadlines:{id:number; title:string; deadline:string}[];
};
type Preview = {match:string;extracted_evidence?:Record<string,string>;job_id?:number;notice:Record<string,unknown>; weak_pages:number[]; ocr_pages:number[]};
const blank = {advertisement:"",title:"",issuer:"",country:"IN",state:"",action:"new",tags:[],posted:"",start:null,
  deadline:"",exam:null,application:"",website:"",pdf:"",fees:null,selection:null,evidence:"",total:null,
  posts:[{name:"",department:null,vacancies:null,criteria:null,qualifications:[],min_age:null,max_age:null,
    pay:null,experience:null,relaxation:null,categories:{}}]};
const stamp=(iso?:string)=>iso ? new Date(iso+"Z").toLocaleString("en-GB") : "—";

type NoticeFields = Record<string, string | number | null | string[]>;
type EditableNotice = {posts: NoticeFields[]} & Record<string,unknown>;
const fields = ["title","issuer","advertisement","state","district","posted","start","deadline","exam","pdf",
  "closes_ist","application","website","evidence","total","fees","selection","tags"];
const postFields = ["name","department","vacancies","criteria","qualifications","min_age","max_age","relaxation","experience","pay"];
const fieldLabels:Record<string,string> = {
  issuer:"Recruiting authority",advertisement:"Advertisement number",posted:"Issued",start:"Opens",deadline:"Closes",
  closes_ist:"Closing time in IST (HH:MM)",pdf:"Official notification URL",application:"Official application URL",website:"Official website",evidence:"Verification notes",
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

function fieldEvidence(text:string) {
  try {
    const doc=JSON.parse(text);
    return Object.entries(doc.field_evidence || {}).map(([k,v])=>k+" · "+String(v)).join("\n") || "No field locations recorded";
  } catch {return "Check JSON syntax"}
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
  const [locations,setLocations]=useState<Record<string,string>>();
  const [fileId,setFileId]=useState<number>();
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
    setFileId(undefined);setLocations(undefined);setReview(key);setText(JSON.stringify(value,null,2));setVerified(false);
  }
  if(!data)return <p role="status">{error || "Loading recruitment data…"}</p>;
  const allowed=data.sources.filter(s=>s.manual);
  const choices=data.sources.filter(s=>(s.name+" "+s.url+" "+s.status+" "+s.permission+" "+s.disposition).toLowerCase().includes(filter.toLowerCase()));
  const selected=Number(source || allowed[0]?.id);
  return <div className="grid gap-5 min-w-0">
    <section className="panel detail">
      <div className="flex gap-3 flex-wrap items-center justify-between">
        <h2>Private worker · {data.worker}</h2>
        <button className="btn primary" disabled={busy || data.worker!=="running" || !data.sources.some(s=>s.schedule || s.inbox)}
          onClick={()=>scan()}>Scan all eligible government sources</button>
      </div>
      <div className="flex flex-wrap gap-2 my-3">
        {["latest","notices","posts","unique_posts","vacancies","organizations"].map(k=><span className="tag" key={k}>{data.counts[k]||0} {k==="latest"?"active listings":k==="unique_posts"?"distinct post names":k==="posts"?"post entries":k}</span>)}
        {["queued","review","duplicate","failed"].map(k=><span className="tag" key={k}>{data.stages[k]||0} {k}</span>)}
      </div>
      <p>Scheduler · {data.scheduler ? data.busy ? "working" : "online" : "offline"} · {data.received_day} notices or changes received · {data.new_day} activated in 24 hours</p>
      <p>{data.indian_automated} Indian web schedules · {data.authorized} eligible web schedules including international · {allowed.length} manual sources</p>
      <p>Local PDF inbox · {data.pdf.available ? data.pdf.phase : "unavailable"} · {data.pdf.files} processed · {data.pdf.failures} failed this session</p>
      <p>Last check {stamp(data.pdf.last)} · Next check {data.scheduler && data.worker==="running" ? stamp(data.pdf.next) : "on hold"}</p>
      <details className="my-3"><summary className="cursor-pointer">India · state and territory coverage</summary>
        <div className="flex gap-2 flex-wrap my-2">{data.coverage.map(r=><Link className="tag" prefetch={false} key={r.name}
          href={"/government-jobs?country=IN&state="+encodeURIComponent(r.name)}>{r.name} · {r.listings}</Link>)}</div>
        <p>Central notices without a specified state are counted separately.</p>
      </details>
      <Link className="action block" href="/admin/blocks">Review blocked domains and affected listings →</Link>
      <p>Local files and scheduled web sources are checked separately. The original Goa review folder still works.</p>
      <Link className="action" href="/admin/automation">Manage automation and intervals →</Link>
      {error && <p role="alert">{error}</p>}{feedback && <p role="status">{feedback}</p>}
    </section>
    <FileWatcher allowed={allowed} load={(notice,id,sourceId)=>{
      view({...blank,...(notice as object)});setFileId(id);setSource(sourceId?String(sourceId):"");
      document.getElementById("notice-editor")?.scrollIntoView();
    }}/>
    <details className="panel detail">
      <summary className="cursor-pointer font-bold">Source registry · {data.registry} Indian references · {data.sources.length} total</summary>
      <div className="gov-links my-4">{Array.from(new Set(data.sources.map(s=>s.disposition))).map(tag=>
        <button className="btn" key={tag} onClick={()=>setFilter(tag)}>{tag} · {data.sources.filter(s=>s.disposition===tag).length}</button>)}
        <button className="action" onClick={()=>setFilter("")}>Reset</button></div>
      <p>Grant flags describe the recorded rights. Holds and blocks override them.</p>
      <input className="field my-3" placeholder="Filter sources" value={filter} onChange={e=>setFilter(e.target.value)}/>
      <div className="max-h-96 overflow-auto">
        {choices.map(s=><div className="py-3 border-b border-[var(--edge)]" key={s.id}>
          {textOnlySource(s.url) ? <strong>{s.name} · text only</strong> : <a className="action" href={s.url} target="_blank" rel="noopener noreferrer">{s.name} ↗</a>}
          <span> · {s.kind} · {s.status} · {s.permission} · {s.manual?"Verified manual import":s.schedule?"Eligible schedule":"No active grant"}</span>
          <p>{s.disposition} · Collection {s.collection?"yes":"no"} · Local display {s.local_display?"yes":"no"} · Republication {s.republication?"yes":"no"} · Commercial reuse {s.commercial?"yes":"no"}</p>
          {!textOnlySource(s.evidence) && s.evidence?.startsWith("https://") && <a className="action" href={s.evidence} target="_blank" rel="noopener noreferrer"> · Evidence ↗</a>}
          {s.reason && <p>{s.reason}</p>}
          {s.inbox && <button className="btn" disabled={busy || data.worker!=="running"} onClick={()=>scan(s.id)}>Scan local inbox now</button>}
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
            setLocations(result.extracted_evidence);
            if(result.match==="duplicate")return "Same PDF already indexed for job #"+result.job_id+". No import needed.";
            if(result.match==="changed")return "PDF changed for job #"+result.job_id+". Check for a corrigendum, extension or cancellation.";
            return "Preview ready · "+result.weak_pages.length+" weak pages · "+result.ocr_pages.length+" OCR pages. Verify each field.";
          });
        }}/>
        <button className="btn" onClick={()=>view(blank)}>New manual entry</button>
      </div>
      <h3 id="notice-editor" className="mt-4">Extracted notification preview</h3>
      <details className="my-3"><summary className="cursor-pointer">Field evidence · extracted page and line</summary>
        <pre className="text-xs whitespace-pre-wrap break-all">{fieldEvidence(locations?JSON.stringify({field_evidence:locations}):text)}</pre>
      </details>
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
          notice:JSON.parse(text),verified:true,source_id:selected,review_id:review,file_id:fileId})});
        setFileId(undefined);setVerified(false);setReview(undefined);return "Queued local verification #"+result.id;
      })}>Queue verified notice</button>
      {!fileId && !review && <button className="btn ml-2" disabled={!verified || busy || !allowed.some(s=>s.id===selected)}
        onClick={()=>void run(async()=>{
          const result=await request<{id:number}>(path+"/attest",{method:"POST",body:JSON.stringify({
            notice:JSON.parse(text),verified:true,source_id:selected})});
          setVerified(false);return "Verified receipt #"+result.id+" saved. Waiting for the matching PDF.";
        })}>Approve for future PDF delivery</button>}
      {error && <p role="alert">{error}</p>}{feedback && <p>{feedback}</p>}
    </section>
    <section className="panel detail"><h2>Verification history</h2>
      {data.history.map(r=><div key={r.id} className="my-2">
        <button className="action" onClick={()=>void run(async()=>{
          view(await request(path+"/review/"+r.id),["review","failed"].includes(r.stage)?r.id:undefined);
          setSource(String(r.source));return "Loaded notice #"+r.id;
        })}>#{r.id} {r.title || "View notice"}</button> · {stamp(r.created)} · {r.stage} {r.reason}</div>)}
      {!data.history.length && <p>No notices submitted yet.</p>}
      <h2>Closing dates</h2>
      {data.deadlines.map(d=><p key={d.id}>{d.deadline} · <Link className="action" href={"/jobs/"+d.id}>{d.title}</Link></p>)}
      <h2>Recent failed scans</h2>
      {data.failures.map(f=><p key={f.id}>{stamp(f.date)} · Source #{f.source} · {f.notes}</p>)}
      {!data.failures.length && <p>No failed scans recorded.</p>}
    </section>
  </div>;
}

type Impact = {visible:number; hidden:number; domains:{
  id:number;host:string;reason:string;blocked:string;matched:number;hidden:number;
  sources:{id:number;name:string;status:string;enabled:boolean;method:string;matched:number;hidden:number;
    grant?:{collection:boolean;storage:boolean;display:boolean;public:boolean;commercial:boolean;
      revoked?:string;expires?:string;robots:string;evidence:string;reuse:boolean}}[]
}[]};

export function BlockImpact(){
  const [data,setData]=useState<Impact>();
  const [error,setError]=useState("");
  useEffect(()=>{
    let active=true;
    const load=()=>request<Impact>(path+"/block-impact").then(result=>{
      if(active){setData(result);setError("")}
    }).catch(e=>{if(active)setError(e.message)});
    void load();
    const timer=window.setInterval(()=>{if(document.visibilityState==="visible")void load()},60000);
    return ()=>{active=false;window.clearInterval(timer)};
  },[]);
  if(error)return <p role="alert">{error}</p>;
  if(!data)return <p role="status">Checking local visibility…</p>;
  return <section className="panel detail my-4">
    <h2>Blocked domain impact</h2>
    <p>{data.visible} searchable · {data.hidden} otherwise eligible local listings hidden across all blocks</p>
    <p>Matched records include inactive jobs. Each estimate keeps all other blocks and access rules in place. Use the Unblock control below after reviewing the grant.</p>
    {data.domains.map(d=><details key={d.id} className="my-4">
      <summary className="cursor-pointer font-bold break-all">{d.host} · {d.hidden} hidden · {d.matched} matched</summary>
      <p className="break-words">Blocked {stamp(d.blocked)} · {d.reason}</p>
      <Affected id={d.id}/>
      {d.sources.map(s=><div className="my-3" key={s.id}>
        <b>#{s.id} {s.name}</b> · {s.hidden} hidden · {s.matched} matched · {s.enabled?s.status:"disabled"} · {s.method}
        {s.grant ? <p>Recorded grant · {s.grant.revoked?"revoked "+stamp(s.grant.revoked):s.grant.expires?"expires "+s.grant.expires:"no recorded expiry"}
          {" · robots "+s.grant.robots}
          {(["collection","storage","display","reuse","commercial","public"] as const).map(k=>
            <span key={k}> · {k} {s.grant?.[k]?"yes":"no"}</span>)}
          {!textOnlySource(s.grant.evidence) && s.grant.evidence.startsWith("https://") && <a target="_blank" rel="noopener noreferrer" className="action" href={s.grant.evidence}> · Evidence ↗</a>}
        </p>:<p>No grant recorded</p>}
      </div>)}
      {!d.sources.length && <p>No matching sources or jobs</p>}
    </details>)}
  </section>;
}

type Intake = {phase:string;last?:string;next?:string;oversized:number;warning?:string;items:{
  id:number;stage:string;action?:string;source?:string;source_id?:number;duplicates:number;archive?:string;reason?:string
}[]};
function FileWatcher({allowed,load}:{allowed:Source[];load:(data:unknown,id:number,source?:number)=>void}){
  const [data,setData]=useState<Intake>();
  const [message,setMessage]=useState("");
  useEffect(()=>{
    let active=true;
    const refresh=()=>request<Intake>(path+"/files").then(r=>{if(active)setData(r)}).catch(e=>{if(active)setMessage(e.message)});
    void refresh();
    const timer=window.setInterval(()=>{if(document.visibilityState==="visible")void refresh()},15000);
    return ()=>{active=false;window.clearInterval(timer)};
  },[]);
  return <section className="panel detail min-w-0">
    <h2>PDF inbox · {data?.phase || "checking"}</h2>
    <p>Place permitted PDFs in <code>data/government/inbox/</code>. The worker checks stable files every 15 seconds while running. Files over 6 MiB stay in place.</p>
    <p>Last check {stamp(data?.last)} · Oversized {data?.oversized||0} {data?.warning}</p>
    <details className="my-4"><summary className="cursor-pointer font-semibold">Register a verified original before delivery</summary>
      <p>Confirm the hash independently against a trusted first-party PDF. A receipt authorizes only the exact file. Incomplete or conflicting fields need review.</p>
      <form className="grid gap-3 my-3" onSubmit={async e=>{
        e.preventDefault();
        const f=e.currentTarget, form=new FormData(f);
        try{
          await request(path+"/original",{method:"POST",body:JSON.stringify({...Object.fromEntries(form),source_id:Number(form.get("source_id")),verified:true})});
          setMessage("Registered. Waiting for matching bytes.");f.reset();
        } catch(e){setMessage((e as Error).message)}
      }}>
        <select required name="source_id" aria-label="First-party PDF source" className="field">
          {allowed.filter(s=>s.inbox||s.permission==="explicit_written"||s.url.includes("gssc.goa.gov.in")).map(s=><option key={s.id} value={s.id}>{s.name}</option>)}
        </select>
        <input name="fingerprint" className="field" required pattern="[a-f0-9]{64}" placeholder="Verified SHA-256, lowercase"/>
        <input name="official" required type="url" className="field" placeholder="Original official PDF URL"/>
        <input name="evidence" required minLength={10} className="field" placeholder="Verification and attribution notes"/>
        <label><input required type="checkbox"/> I verified the official PDF and private reuse rights.</label>
        <button className="btn">Register original</button>
      </form>
    </details>
    {message && <p role="status">{message}</p>}
    <div className="max-h-72 overflow-auto">
      {data?.items.map(f=><div key={f.id} className="py-2 border-b break-words">
        <strong>#{f.id} · {f.source||"Issuer unconfirmed"}</strong> · {f.stage} · {f.action} · {f.duplicates} repeats
        <p>{f.reason}</p><p className="break-all">{f.archive}</p>
        {["review","failed"].includes(f.stage) && <button className="action" onClick={()=>void request(path+"/files/"+f.id).then(d=>load(d,f.id,f.source_id)).catch(e=>setMessage(e.message))}>Inspect extracted fields</button>}
      </div>)}
    </div>
  </section>;
}

function Affected({id}:{id:number}) {
  type Page={items:{id:number;source:string;state:string;checked?:string;deadline?:string;matched:string[];availability:string}[];more:boolean};
  const [data,setData]=useState<Page>();
  const [start,setStart]=useState(0);
  const [error,setError]=useState("");
  async function inspect(offset:number){
    try{setData(await request<Page>(path+"/block-impact/"+id+"?offset="+offset));setStart(offset);setError("")}
    catch(e){setError((e as Error).message)}
  }
  return <div className="my-3">
    <button className="btn" onClick={()=>data?setData(undefined):void inspect(0)}>{data?"Close records":"Inspect affected records"}</button>
    {error && <p role="alert">{error}</p>}
    {data && <><p>Local record IDs and quality checks only. Job text and application links stay hidden.</p>
      {data.items.map(i=><p key={i.id}>#{i.id} · {i.source} · {i.state} · {i.matched.join(", ")} · {i.availability} · Checked {stamp(i.checked)} · Deadline {i.deadline || "unknown"}</p>)}
      <button disabled={!start} className="btn" onClick={()=>void inspect(start-25)}>Previous</button>
      <button disabled={!data.more} className="btn" onClick={()=>void inspect(start+25)}>Next</button></>}
  </div>;
}
