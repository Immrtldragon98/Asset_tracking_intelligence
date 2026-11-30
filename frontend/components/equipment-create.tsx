"use client";
import { useEffect, useState } from "react";
import { useWorkspaceUser } from "@/hooks/useWorkspaceUser";
import { fetchApi } from "@/lib/api";
export default function EquipmentCreate({ onCreated }: { onCreated: () => void }) {
 const { admin } = useWorkspaceUser();
 const [open,setOpen]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState("");
 const [assets,setAssets]=useState<any[]>([]),[lines,setLines]=useState<any[]>([]);
 useEffect(()=>{if(open){fetchApi("/assets/catalog").then(d=>setAssets(d.assets)).catch(()=>setError("Could not load equipment"));fetchApi("/dashboard/").then(setLines).catch(()=>setError("Could not load locations"));}},[open]);
 if (!admin) return null;
 async function save(e: React.FormEvent<HTMLFormElement>) {
  e.preventDefault(); if(busy)return;setBusy(true);setError("");
  const form=e.currentTarget;const values=Object.fromEntries(new FormData(form));
  try { const asset=await fetchApi("/assets/equipment",{method:"POST",body:JSON.stringify({...values,installation_date:values.installation_date||null,parent_id:values.parent_id?Number(values.parent_id):null})});setOpen(false);form.reset();onCreated(); }
  catch(e){setError(e instanceof Error?e.message:"Unable to add equipment");}finally{setBusy(false);}
 }
 return <section className="mechanical-panel p-4 mb-4"><button className="dsr-btn" onClick={()=>setOpen(!open)} aria-expanded={open}>{open?"Cancel":"Add equipment"}</button>{open&&<form onSubmit={save} className="mt-4 grid gap-3 sm:grid-cols-2">
 {[["asset_code","Unique equipment tag",80],["name","Equipment name",160],["asset_type","Equipment type (e.g. PUMP)",60],["location","Line / location (e.g. WRM4)",120],["area","Department / area",100],["manufacturer","Manufacturer (optional)",120],["model","Model (optional)",120]].map(([name,label,max])=><label key={String(name)} className="text-sm">{label}<input name={String(name)} maxLength={Number(max)} required={["asset_code","name","asset_type","location"].includes(String(name))} className="block w-full rounded border border-slate-500 bg-slate-900 p-2 text-white"/></label>)}
 <label>Existing line / location<select onChange={e=>{const input=document.querySelector<HTMLInputElement>('input[name="location"]');if(input)input.value=e.target.value;}} className="block w-full bg-slate-900 p-2"><option value="">Choose or enter location above</option>{lines.map(l=><option key={l.id} value={l.name}>{l.name}</option>)}</select></label>
 <label>Parent equipment (optional)<select name="parent_id" className="block w-full bg-slate-900 p-2"><option value="">Top-level equipment</option>{assets.map(a=><option key={a.id} value={a.id}>{a.asset_code} · {a.name}</option>)}</select></label>
 <label>Register<select name="module_code" className="block w-full bg-slate-900 p-2 text-white">{[["GENERAL","General equipment"],["CWIR","Casting machines"],["RMIR","Roughing mill"],["MIR","Motors"],["DIR","Drives"],["SSIR","Screw shafts"]].map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>
 <label>Installation date (optional)<input name="installation_date" type="date" className="block w-full bg-slate-900 p-2 text-white"/></label>
 <label>Notes (optional)<textarea name="notes" maxLength={4000} className="block w-full bg-slate-900 p-2 text-white"/></label>
 {error&&<p role="alert" className="text-red-400 sm:col-span-2">{error}</p>}<button disabled={busy} className="dsr-btn sm:col-span-2">{busy?"Saving…":"Save equipment"}</button></form>}</section>;
}
