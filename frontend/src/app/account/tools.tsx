"use client";

import { useEffect, useState, type FormEvent } from "react";
import { request, title } from "@/lib/data";

type Submit = FormEvent<HTMLFormElement>;
type Counts = Record<string, number>;
const member = "/api/v1/member";
const office = member + "/office";
const submit = (path: string, data: unknown, method = "POST") =>
  request(office + path, {method, body:JSON.stringify(data)});

function totals(group: Counts) {
  return Object.entries(group).map(([label, n]) => title(label) + " " + n).join(" · ") || "No activity";
}

export function Practice({question}:{question:string}) {
  const [answer, setAnswer] = useState("");
  const words = answer.trim().split(/\s+/).filter(Boolean).length;
  return <label>{question}
    <textarea className="field" placeholder="Practice here. Answers are not saved."
      value={answer} onChange={e=>setAnswer(e.target.value)}/>
    {words>0 && <span className="muted">{words} words · About {Math.ceil(words*60/130)} seconds at 130 words/min.
      {words<30 ? " Explain the situation and your part in it." : words>260 ? " Focus on one example and its outcome." :
        /\d/.test(answer) ? " Check the evidence for each figure." : " Describe a concrete outcome."}</span>}
  </label>;
}

type EventRow = {action:string;at:string};
type Invite = {code:string;registrations:number};

export function CareerSecurity({onRotate,busy}:{onRotate:(e:Submit)=>void;busy:boolean}) {
  const [events,setEvents] = useState<EventRow[]>([]);
  const [invite,setInvite] = useState<Invite>();
  const [error,setError] = useState("");
  useEffect(()=>{
    request<EventRow[]>(member+"/activity").then(setEvents).catch(e=>setError(e.message));
  },[]);
  return <section className="panel">
    <h2>Account security</h2>
    <form onSubmit={onRotate}>
      <label>Current passphrase<input name="current" className="field" type="password" required minLength={12}
        maxLength={200} autoComplete="current-password"/></label>
      <label>New passphrase · at least 12 characters<input name="replacement" className="field" type="password"
        required minLength={12} maxLength={200} autoComplete="new-password"/></label>
      <button className="btn" disabled={busy}>Change passphrase and sign out everywhere</button>
    </form>
    <details><summary>Recent account activity</summary>
      {events.map((r,i)=><p key={i}>{title(r.action)} · {new Date(r.at+"Z").toLocaleString()}</p>)}
    </details>
    <h3>Local referrals</h3>
    <p>New accounts on this installation can enter your code during registration.</p>
    {invite ? <p><strong>{invite.code}</strong> · {invite.registrations} registrations</p> :
      <button className="btn" onClick={()=>void request<Invite>(member+"/invite",{method:"POST",body:"{}"})
        .then(setInvite).catch(e=>setError(e.message))}>Get my referral code</button>}
    {error && <p role="alert">{error}</p>}
  </section>;
}

type Range = {country:string;currency:string;period:string;sample:number;low:number;high:number};
export function Salary() {
  const [ranges,setRanges]=useState<Range[]>();
  const [error,setError]=useState("");
  function search(e:Submit) {
    e.preventDefault();
    setError(""); setRanges(undefined);
    const query=new URLSearchParams(new FormData(e.currentTarget) as unknown as Record<string,string>);
    void request<Range[]>(member+"/salary?"+query).then(setRanges).catch(e=>setError(e.message));
  }
  return <section className="panel">
    <h2>Advertised salaries</h2>
    <p>Median low and high offers from up to 3,000 recent matching listings. Each group needs three ranges in the same country, currency and pay period.</p>
    <form onSubmit={search}>
      <label>Role<input className="field" name="q" maxLength={100}/></label>
      <label>Country code<input className="field" name="country" maxLength={2} pattern="[A-Za-z]{2}"/></label>
      <button className="btn">Compare pay ranges</button>
    </form>
    {error && <p role="alert">{error}</p>}
    {ranges?.length===0 && <p role="status">Too few comparable offers for this search.</p>}
    {ranges?.map(r=><p key={r.country+r.currency+r.period}><strong>{r.country} · {r.currency} {r.low.toLocaleString()} – {r.high.toLocaleString()}</strong> per {r.period} · {r.sample} listings</p>)}
  </section>;
}

type Customer = {id:number;email:string;disabled:boolean;access:{plan:string};cases:{id:number;subject:string;stage:string}[];
  orders:{id:number;plan:string;amount:number;refunded:boolean}[]};
type Stats = {accounts:number;referrals:number;open_cases:number;refunded:number;events:Counts;plans:Counts;funnel:Counts;
  sandbox:{plan:string;count:number;paise:number}[];
  campaigns:{id:number;name:string;channel:string;content:string;stage:string;visits:number;conversions:number}[]};

export function Operations() {
  const [stats,setStats]=useState<Stats>();
  const [person,setPerson]=useState<Customer>();
  const [message,setMessage]=useState("");
  const [busy,setBusy]=useState(false);
  const [revision,refresh]=useState(0);
  useEffect(()=>{
    let active=true;
    request<Stats>(office+"/operations").then(s=>{if(active)setStats(s)}).catch(e=>{if(active)setMessage(e.message)});
    return ()=>{active=false};
  },[revision]);
  async function refund(memberId:number,order:number) {
    if(busy || !confirm("Refund this simulated order and recalculate local access?"))return;
    setBusy(true);setMessage("");
    try {
      setPerson(await request<Customer>(office+"/customer/"+memberId+"/refund/"+order,{method:"POST",body:"{}"}));
      refresh(n=>n+1);
      setMessage("Simulation refunded.");
    } catch(e){setMessage(e instanceof Error?e.message:"Unable to refund.")}
    finally{setBusy(false)}
  }
  async function save(e:Submit, key?:number) {
    e.preventDefault();
    if(busy)return;
    const form=e.currentTarget;
    const v=Object.fromEntries(new FormData(form));
    setBusy(true);setMessage("");
    try {
      if(key)await submit("/campaigns/"+key,{stage:v.stage,visits:Number(v.visits),conversions:Number(v.conversions)},"PUT");
      else {await submit("/campaigns",v);form.reset()}
      refresh(n=>n+1);setMessage("Saved locally.");
    }catch(e){setMessage(e instanceof Error?e.message:"Unable to save.")}
    finally{setBusy(false)}
  }
  return <section className="panel break-words">
    <h2>Operations</h2>
    <button className="action" onClick={()=>refresh(n=>n+1)}>Refresh totals</button>
    {message && <p role="status">{message}</p>}
    {stats && <>
      <p>{stats.accounts} accounts · {stats.referrals} referred · {stats.open_cases} unresolved cases</p>
      <p>Active plans · {totals(stats.plans)}</p>
      <p>Application tracker · {totals(stats.funnel)}</p>
      <p>Activity in 30 days · {totals(stats.events)}</p>
      <h3>Sandbox orders in 30 days</h3>
      <p>{stats.refunded} refunds in this period. Totals exclude refunded orders.</p>
      {stats.sandbox.map(s=><p key={s.plan}>{title(s.plan)} · {s.count} orders · ₹{s.paise/100} simulated</p>)}
    </>}
    <h3>Customer history</h3>
    <form onSubmit={e=>{
      e.preventDefault(); setPerson(undefined); setMessage("");
      const id=Number(new FormData(e.currentTarget).get("id"));
      void request<Customer>(office+"/customer/"+id).then(setPerson).catch(e=>setMessage(e.message));
    }}>
      <label>Account number<input className="field" type="number" min={1} name="id" required/></label>
      <button className="btn">View customer</button>
    </form>
    {person && <div><p>{person.email} · {person.disabled?"Disabled":title(person.access.plan)}</p>
      {person.cases.map(c=><p key={c.id}>Case #{c.id} · {c.subject} · {c.stage}</p>)}
      {person.orders.map(o=><p key={o.id}>Simulation #{o.id} · {o.plan} · ₹{o.amount/100} {o.refunded?"refunded":
        <button className="action" disabled={busy} onClick={()=>void refund(person.id,o.id)}>Refund simulation</button>}</p>)}
    </div>}
    <h3>Campaign drafts</h3>
    <p>Local planning and manual outcomes only. Nothing is sent.</p>
    <form onSubmit={e=>void save(e)}>
      <label>Campaign name<input className="field" name="name" required minLength={3} maxLength={110}/></label>
      <label>Channel<select className="field" name="channel">
        {["in_app","email","telegram","social"].map(c=><option key={c} value={c}>{title(c)}</option>)}
      </select></label>
      <label>Copy<textarea className="field" name="content" required minLength={5} maxLength={3000}/></label>
      <button className="btn" disabled={busy}>Save draft</button>
    </form>
    {stats?.campaigns.map(c=><details key={c.id}><summary>{c.name} · {title(c.channel)} · {title(c.stage)}</summary>
      <p className="whitespace-pre-wrap">{c.content}</p>
      <p>{c.visits ? (100*c.conversions/c.visits).toFixed(1)+"% conversion" : "No recorded visits"}</p>
      <form onSubmit={e=>void save(e,c.id)}>
        <label>Status<select className="field" name="stage" defaultValue={c.stage}>
          {["draft","reviewed","archived"].map(k=><option key={k} value={k}>{title(k)}</option>)}
        </select></label>
        {(["visits","conversions"] as const).map(k=><label key={k}>{title(k)}
          <input className="field" type="number" name={k} required min={0} max={10000000} defaultValue={c[k]}/></label>)}
        <button className="btn" disabled={busy}>Record review</button>
      </form>
    </details>)}
  </section>;
}
