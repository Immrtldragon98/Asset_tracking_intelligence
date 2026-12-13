"use client";
import { Suspense, useEffect, useRef, useState, type FormEvent } from "react";
import { useSearchParams } from "next/navigation";
import { API_BASE_URL, fetchApi } from "@/lib/api";
import { getToken, getUser } from "@/lib/auth";
type Person = {id:number; employee_code:string; full_name:string; username?:string; roles:string[]};
type Asset = {id:number; asset_code:string; name:string; location?:string};
type Problem = {id:number; asset_id:number; source:string; description:string; shift:string; shift_incharge:string; status:string; reported_at:string; schedule_id?:number; resolved_by?:string; corrective_action?:string; resolved_at?:string; verified_by?:string; downtime_minutes?:number|null; production_loss_tonnes?:number|null};
const tabs = ["Report", "Open problems", "Maintenance planner", "Shift verification", "Breakdown history"];
const date = (s:string) => new Date(s).toISOString();
function Workspace(){
 const params=useSearchParams();
 const [tab,setTab]=useState(0), [assets,setAssets]=useState<Asset[]>([]), [rows,setRows]=useState<Problem[]>([]);
 const [asset,setAsset]=useState(params.get("asset")||""), [line,setLine]=useState(""), [error,setError]=useState(""), [busy,setBusy]=useState(false), [loading,setLoading]=useState(true);
 const [people,setPeople]=useState<Person[]>([]);
 const [user,setUser]=useState<ReturnType<typeof getUser>>(null);
 const [selected,setSelected]=useState<number|null>(null);
 const authEpoch=useRef(0); const mounted=useRef(false);
 async function load(epoch=authEpoch.current){
  const token=getToken(); setLoading(true); setError("");
  try {
   if(!token) throw new Error("Sign in to access equipment problems.");
   const [catalog,response,personnel]=await Promise.all([fetchApi("/assets/catalog"),fetch(API_BASE_URL+"/equipment-problems",{headers:{Authorization:"Bearer "+token},cache:"no-store"}),fetch(API_BASE_URL+"/maintenance-personnel",{headers:{Authorization:"Bearer "+token},cache:"no-store"})]);
   if(!personnel.ok) throw new Error("Cannot load registered employees");
   const registered=await personnel.json();
   if(!response.ok) throw new Error("Cannot load problems ("+response.status+")");
   const problems=await response.json(); if(!mounted.current||epoch!==authEpoch.current||token!==getToken())return;
   setPeople(registered); setAssets(catalog.assets||[]); setRows(problems);
  } catch(e){if(mounted.current&&epoch===authEpoch.current&&token===getToken()){setRows([]);setError(e instanceof Error?e.message:String(e));}} finally{if(mounted.current&&epoch===authEpoch.current&&token===getToken())setLoading(false);}
 }
 useEffect(()=>{mounted.current=true;const refresh=()=>{const epoch=++authEpoch.current;setUser(getUser());setRows([]);setPeople([]);setAssets([]);setSelected(null);void load(epoch);};refresh();window.addEventListener("dsr-auth-change",refresh);return()=>{mounted.current=false;++authEpoch.current;window.removeEventListener("dsr-auth-change",refresh);};},[]);
 async function submit(e:FormEvent<HTMLFormElement>, endpoint:string, body:(f:FormData)=>unknown){
  e.preventDefault();
  const allowed=endpoint==="/equipment-problems"?canReport:endpoint.endsWith("/schedule")?canPlan:endpoint.endsWith("/resolve")?canResolve:endpoint.endsWith("/close")?canClose:false;
  const token=getToken();const actor=getUser()?.username;const epoch=authEpoch.current;
  if(busy||loading||!user||actor!==user.username||!token||!allowed)return;setBusy(true);setError("");
  try{await fetchApi(endpoint,{method:"POST",body:JSON.stringify(body(new FormData(e.currentTarget)))});if(!mounted.current||epoch!==authEpoch.current||token!==getToken()||actor!==getUser()?.username)return;setSelected(null);await load(epoch);if(tab===0&&mounted.current&&epoch===authEpoch.current&&token===getToken())setTab(1);}
  catch(e){if(mounted.current&&epoch===authEpoch.current&&token===getToken()&&actor===getUser()?.username)setError(e instanceof Error?e.message:String(e));}finally{if(mounted.current&&epoch===authEpoch.current&&token===getToken()&&actor===getUser()?.username)setBusy(false);}
 }
 const roles=user?.username?people.find(p=>p.username===user.username)?.roles||[]:[];
 const canReport=roles.some(r=>["SUPERVISOR","SHIFT_INCHARGE"].includes(r));
 const canPlan=user?.role==="ADMIN"||roles.includes("MAINTENANCE_ENGINEER");
 const canResolve=roles.some(r=>["SUPERVISOR","SHIFT_INCHARGE","MAINTENANCE_ENGINEER"].includes(r));
 const canClose=roles.some(r=>["SHIFT_INCHARGE","MAINTENANCE_ENGINEER"].includes(r));
 const personField=(name:string,title:string,incharge=false)=><label className="block">{title}<select className="input-class" name={name} required defaultValue=""><option value="">Select employee</option>{people.filter(p=>!incharge||(p.username&&p.roles.includes("SHIFT_INCHARGE"))).map(p=><option key={p.id} value={incharge?p.username:p.employee_code}>{p.full_name} · {p.employee_code}</option>)}</select></label>;
 const label=(id:number)=>{const a=assets.find(a=>a.id===id);return a?a.asset_code+" · "+a.name:"Asset #"+id;};
 const visible=rows.filter(p=>(!asset||p.asset_id===Number(asset))&&(!line||assets.find(a=>a.id===p.asset_id)?.location===line)&&(tab===1?p.status!=="CLOSED":tab===2?["OPEN","SCHEDULED"].includes(p.status):tab===3?p.status==="RESOLVED":tab===4?p.source==="BREAKDOWN":true));
 const field=(name:string,title:string,type="text")=><label className="block">{title}<input className="input-class" name={name} type={type} required/></label>;
 const area=(name:string,title:string)=><label className="block">{title}<textarea className="input-class" name={name} required rows={3}/></label>;
 const button=(title:string)=><button className="dsr-btn" disabled={busy||loading||!user}>{busy?"Saving…":title}</button>;
 return <main className="enterprise-page">
 <header className="enterprise-heading"><div><a href="/maintenance-personnel" className="underline">Maintenance personnel register</a><a href="/llf" className="underline block">Shift LLF and handover</a><h1>Equipment problem control</h1><p>Report, schedule, resolve and verify equipment problems.</p></div><button className="dsr-btn" onClick={()=>void load()} disabled={busy||loading}>Refresh</button></header>
 <nav className="workspace-tabs flex-wrap">{tabs.map((t,i)=><button key={t} aria-pressed={tab===i} onClick={()=>{setTab(i);setSelected(null);}}>{t}</button>)}</nav>
 {error&&<p role="alert" className="workspace-notice">{error}</p>}{loading&&<p role="status">Loading equipment and problems…</p>}
 <div className="workspace-toolbar"><label>Line / location<select className="input-class" value={line} onChange={e=>{setLine(e.target.value);setAsset("");}}><option value="">All locations</option>{Array.from(new Set(assets.map(a=>a.location).filter(Boolean))).map(l=><option key={l}>{l}</option>)}</select></label>
 <label>Equipment<select className="input-class" value={asset} onChange={e=>setAsset(e.target.value)}><option value="">All equipment</option>{assets.filter(a=>!line||a.location===line).map(a=><option key={a.id} value={a.id}>{label(a.id)}</option>)}</select></label></div>
 {tab===0&&<form className="space-y-3 max-w-xl" onSubmit={e=>void submit(e,"/equipment-problems",f=>({asset_id:Number(asset),source:f.get("source"),description:f.get("description"),shift:f.get("shift"),shift_incharge:f.get("shift_incharge")}))}>
 <label>Report type<select className="input-class" name="source"><option>BREAKDOWN</option><option>LLF</option><option>OBSERVATION</option></select></label>
 {area("description","Problem / LLF abnormality")}
 <label>Shift<select className="input-class" name="shift">{["A","B","C","G"].map(s=><option key={s}>{s}</option>)}</select></label>{personField("shift_incharge","Shift in-charge",true)}
 <button className="dsr-btn" disabled={!asset||busy||loading||!canReport}>Report problem</button></form>}
 {tab!==0&&<section className="space-y-3">{!loading&&!visible.length&&<p>No matching problems.</p>}{visible.map(p=><article key={p.id} className="border border-slate-700 rounded-lg p-4 space-y-2">
 <h2 className="font-semibold">#{p.id} · {label(p.asset_id)}</h2><p>{p.source} · {p.status} · Shift {p.shift}</p><p>{p.description}</p><p className="text-sm text-slate-400">Reported {new Date(p.reported_at).toLocaleString()} · In-charge: {p.shift_incharge} · Schedule: {p.schedule_id||"Not linked"}</p>
 {p.source==="BREAKDOWN"&&<p>Downtime: {p.downtime_minutes ?? "Not recorded"} min · Production loss: {p.production_loss_tonnes ?? "Not recorded"} t</p>}{p.resolved_by&&<p>Resolved by {p.resolved_by}: {p.corrective_action}</p>}{p.verified_by&&<p>Verified by {p.verified_by}</p>}
 {tab===2&&p.status==="OPEN"&&canPlan&&<button className="dsr-btn" onClick={()=>setSelected(p.id)}>Schedule work</button>}
 {tab===1&&canResolve&&(p.status==="SCHEDULED"||(p.status==="OPEN"&&p.source==="BREAKDOWN"))&&<button className="dsr-btn" onClick={()=>setSelected(p.id)}>Record resolution</button>}
 {tab===3&&<form onSubmit={e=>void submit(e,"/equipment-problems/"+p.id+"/close",()=>({}))}><button className="dsr-btn" disabled={busy||!canClose}>Verify and close</button></form>}
 {selected===p.id&&tab===2&&canPlan&&<form className="space-y-2" onSubmit={e=>void submit(e,"/equipment-problems/"+p.id+"/schedule",f=>({start_at:date(String(f.get("start"))),end_at:date(String(f.get("end"))),assigned_to:f.get("assigned"),work_scope:f.get("scope")}))}>{field("start","Planned start","datetime-local")}{field("end","Planned end","datetime-local")}{personField("assigned","Assigned person")}{area("scope","Work scope")}{button("Save schedule")}</form>}
 {selected===p.id&&tab===1&&canResolve&&<form className="space-y-2" onSubmit={e=>void submit(e,"/equipment-problems/"+p.id+"/resolve",f=>({resolved_at:date(String(f.get("resolved_at"))),resolved_by:f.get("resolved_by"),corrective_action:f.get("action"),...(p.source==="BREAKDOWN"?{downtime_minutes:Number(f.get("downtime")),production_loss_tonnes:Number(f.get("loss"))}:{})}))}>{field("resolved_at","Actual completion","datetime-local")}{personField("resolved_by","Person who solved problem")}{area("action","Corrective action")}{p.source==="BREAKDOWN"&&<><label>Downtime (minutes)<input className="input-class" name="downtime" type="number" min="0" step="1" required/></label><label>Production loss (tonnes)<input className="input-class" name="loss" type="number" min="0" step="any" required/></label></>}{button("Save resolution")}</form>}
 </article>)}</section>}
 </main>;
}
export default function Page(){return <Suspense fallback={<p>Opening problem control…</p>}><Workspace/></Suspense>;}
