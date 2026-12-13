"use client";
import {useEffect,useRef,useState,type FormEvent} from "react";
import {fetchApi} from "@/lib/api";
import {getToken,getUser} from "@/lib/auth";
type Asset={id:number;asset_code:string;name:string;location?:string;status?:string};
type Person={id:number;username?:string;full_name:string;roles:string[]};
type Window={shift:string;shift_date:string};
type Inspection={asset_id:number;shift:string;shift_date:string;condition:string};
type Problem={id:number;asset_id:number;description:string;status:string;shift:string};
export default function Page(){
 const [assets,A]=useState<Asset[]>([]),[people,P]=useState<Person[]>([]),[windows,W]=useState<Window[]>([]),[rows,R]=useState<Inspection[]>([]),[problems,H]=useState<Problem[]>([]);
 const [shift,S]=useState(""),[line,L]=useState(""),[asset,E]=useState(""),[error,X]=useState(""),[busy,B]=useState(false);
 const [username,U]=useState<string|undefined>(undefined);
 const authEpoch=useRef(0);
 const mounted=useRef(false);
 async function load(epoch=authEpoch.current){const token=getToken();try{if(!token)throw new Error("Sign in to access LLF.");const [a,p,i,h]=await Promise.all([fetchApi("/assets/catalog"),fetchApi("/maintenance-personnel"),fetchApi("/llf"),fetchApi("/llf/handover")]);if(!mounted.current||epoch!==authEpoch.current||token!==getToken())return;A(a.assets||[]);P(p);W(i.windows);R(i.inspections);H(h);S(old=>i.windows.some((w:Window)=>w.shift===old)?old:i.windows[0]?.shift||"");}catch(e){if(mounted.current&&epoch===authEpoch.current&&token===getToken())X(String(e));}}
 useEffect(()=>{mounted.current=true;const refresh=()=>{const epoch=++authEpoch.current;U(getUser()?.username);A([]);P([]);W([]);R([]);H([]);E("");X("");B(false);void load(epoch);};refresh();window.addEventListener("dsr-auth-change",refresh);return()=>{mounted.current=false;++authEpoch.current;window.removeEventListener("dsr-auth-change",refresh);};},[]);
 const canInspect=people.some(p=>p.username===username&&!!username&&p.roles.some(r=>["SUPERVISOR","SHIFT_INCHARGE"].includes(r)));
 const visible=assets.filter(a=>!line||a.location===line);
 const eligible=visible.filter(a=>a.status==="ACTIVE");
 const record=(id:number)=>rows.find(r=>r.asset_id===id&&r.shift===shift&&r.shift_date===windows.find(w=>w.shift===shift)?.shift_date);
 async function submit(e:FormEvent<HTMLFormElement>){e.preventDefault();if(busy||!canInspect||getUser()?.username!==username||!getToken()||!eligible.some(a=>a.id===Number(asset))||!shift||record(Number(asset)))return;const epoch=authEpoch.current;const token=getToken();const actor=getUser()?.username;if(!token||actor!==username)return;B(true);X("");const f=new FormData(e.currentTarget);try{await fetchApi("/llf",{method:"POST",body:JSON.stringify({asset_id:Number(asset),shift,condition:f.get("condition"),notes:f.get("notes"),shift_incharge:f.get("incharge")})});if(!mounted.current||epoch!==authEpoch.current||token!==getToken()||actor!==getUser()?.username)return;E("");await load(epoch);}catch(e){if(mounted.current&&epoch===authEpoch.current&&token===getToken()&&actor===getUser()?.username)X(String(e));}finally{if(mounted.current&&epoch===authEpoch.current&&token===getToken()&&actor===getUser()?.username)B(false);}}
 return <main className="enterprise-page space-y-4"><header className="enterprise-heading"><div><h1>Shift LLF inspection</h1><p>Inspect equipment and carry unresolved problems forward.</p><a className="underline" href="/equipment-problems">Problem control</a></div><button className="dsr-btn" onClick={()=>void load()}>Refresh</button></header>
 {error&&<p role="alert">{error}</p>}
 <label>Active shift<select className="input-class" value={shift} onChange={e=>{S(e.target.value);E("");}}>{windows.map(w=><option key={w.shift} value={w.shift}>{w.shift} · {w.shift_date}</option>)}</select></label>
 <label>Location<select className="input-class" value={line} onChange={e=>{L(e.target.value);E("");}}><option value="">All locations</option>{Array.from(new Set(assets.map(a=>a.location).filter(Boolean))).map(l=><option key={l}>{l}</option>)}</select></label>
 <h2>{eligible.filter(a=>record(a.id)).length} / {eligible.length} active registered assets inspected</h2>
 <section className="space-y-2">{!canInspect&&<p>Read only · registered supervisor or shift in-charge required.</p>}{eligible.map(a=><div key={a.id} className="flex justify-between border rounded p-2"><span>{a.asset_code} · {a.name}</span><button disabled={!canInspect||busy||!shift||!!record(a.id)} onClick={()=>E(String(a.id))}>{record(a.id)?.condition||"Inspect"}</button></div>)}</section>
 {asset&&canInspect&&<form onSubmit={submit} className="space-y-3"><h2>Inspect {assets.find(a=>a.id===Number(asset))?.name}</h2><label>Condition<select name="condition" className="input-class"><option>NORMAL</option><option>ABNORMAL</option></select></label><label>Notes<textarea name="notes" className="input-class"/></label><label>Shift in-charge<select name="incharge" className="input-class" required><option value="">Select</option>{people.filter(p=>p.username&&p.roles.includes("SHIFT_INCHARGE")).map(p=><option key={p.id} value={p.username}>{p.full_name}</option>)}</select></label><button className="dsr-btn" disabled={busy}>{busy?"Saving…":"Save inspection"}</button></form>}
 <h2>Unresolved problems · handover</h2>{problems.filter(p=>visible.some(a=>a.id===p.asset_id)).map(p=><article key={p.id} className="border rounded p-3">#{p.id} · {p.status} · Reported shift {p.shift}<p>{p.description}</p></article>)}</main>;
}
