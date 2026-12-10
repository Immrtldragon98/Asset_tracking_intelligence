"use client";
import {useEffect,useState,type FormEvent} from "react";
import {API_BASE_URL,fetchApi} from "@/lib/api";
import {getToken,getUser} from "@/lib/auth";
type Person={id:number;employee_code:string;full_name:string;username?:string;roles:string[];active:boolean};
const roles=["SUPERVISOR","SHIFT_INCHARGE","MAINTENANCE_ENGINEER","TECHNICIAN"];
export default function PersonnelPage(){
 const [people,setPeople]=useState<Person[]>([]),[error,setError]=useState(""),[busy,setBusy]=useState(false),[admin,setAdmin]=useState(false);
 const [editing,setEditing]=useState<Person|null>(null);
 async function load(){
  const token=getToken();setAdmin(getUser()?.role==="ADMIN");setPeople([]);
  if(!token){setError("Sign in to view personnel");return;}
  try{const response=await fetch(API_BASE_URL+"/maintenance-personnel"+(getUser()?.role==="ADMIN"?"/admin":""),{headers:{Authorization:"Bearer "+token},cache:"no-store"});if(!response.ok)throw new Error("Unable to load employees");const data=await response.json();if(getToken()===token)setPeople(data);}catch(e){setError(String(e));}
 }
 useEffect(()=>{void load();const refresh=()=>void load();window.addEventListener("dsr-auth-change",refresh);return()=>window.removeEventListener("dsr-auth-change",refresh);},[]);
 async function save(e:FormEvent<HTMLFormElement>){
  e.preventDefault();if(busy)return;const form=e.currentTarget,f=new FormData(form);setBusy(true);setError("");
  try{await fetchApi("/maintenance-personnel"+(editing?"/"+editing.id:""),{method:editing?"PUT":"POST",body:JSON.stringify({employee_code:f.get("code"),full_name:f.get("name"),username:String(f.get("username")||"").trim()||null,roles:f.getAll("roles"),active:f.get("active")==="on"})});form.reset();setEditing(null);await load();}catch(e){setError(String(e));}finally{setBusy(false);}
 }
 return <main className="space-y-4 p-4"><h1 className="text-xl font-semibold">Maintenance personnel</h1><p>Register employees and assign operational permissions. Privileged roles require an existing login.</p>{error&&<p role="alert">{error}</p>}
 {admin&&<form key={editing?.id||"new"} onSubmit={save} className="space-y-3 max-w-xl"><label className="block">Employee code<input name="code" defaultValue={editing?.employee_code||""} readOnly={!!editing} required maxLength={60} className="input-class"/></label><label className="block">Full name<input name="name" defaultValue={editing?.full_name||""} required maxLength={160} className="input-class"/></label><label className="block">Existing login username<input name="username" defaultValue={editing?.username||""} maxLength={50} className="input-class"/></label><fieldset><legend>Operational roles</legend>{roles.map(r=><label className="block" key={r}><input type="checkbox" name="roles" value={r} defaultChecked={editing?.roles.includes(r)||false}/> {r.replaceAll("_"," ")}</label>)}</fieldset><label><input type="checkbox" name="active" defaultChecked={editing?.active??true}/> Active employee</label><button className="dsr-btn" disabled={busy}>{busy?"Saving…":editing?"Save changes":"Register employee"}</button>{editing&&<button type="button" onClick={()=>setEditing(null)}>Cancel edit</button>}</form>}
 <section className="space-y-2"><h2>Registered employees ({people.length})</h2>{people.map(p=><article key={p.id} className="border rounded-lg p-3"><strong>{p.full_name}</strong><p>{p.employee_code} · {p.username||"No linked login"}</p><p>{p.roles.join(", ")||"No operational roles"}</p><p>{p.active?"Active":"Inactive"}</p>{admin&&<button className="dsr-btn" onClick={()=>setEditing(p)}>Edit employee</button>}</article>)}</section></main>
}
