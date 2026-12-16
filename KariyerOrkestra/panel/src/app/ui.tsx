"use client"
import {useState} from "react"
export type Data=Record<string,any>
export async function request(path:string,data?:unknown) {
 const r=await fetch("/api/"+path,data===undefined?{cache:"no-store"}:{method:"POST",headers:{"Content-Type":"application/json","X-Ajans":"panel"},body:JSON.stringify(data)})
 if(!r.ok) throw new Error("İşlem tamamlanamadı. Girdileri ve bağlantıyı kontrol edin.")
 return r
}
export async function api(path:string,data?:unknown){return (await request(path,data)).json()}
export function useAction(){
 const [msg,setMsg]=useState(""),[busy,set]=useState(false)
 async function run(fn:()=>Promise<unknown>,ok=""){
  set(true);setMsg("")
  try{await fn();setMsg(ok)}catch(e){setMsg(e instanceof Error?e.message:"İşlem başarısız")}finally{set(false)}
 }
 return {run,busy,notice:msg?<div className="notice" role="status">{msg}</div>:null}
}
export function Title({title,sub}:{title:string,sub:string}){return <header><h1>{title}</h1><p>{sub}</p></header>}
export const labels:Data={tc_vatandasi:"T.C. vatandaşı",belirtilmedi:"Belirtilmedi",yabanci_ogrenci:"Yabancı öğrenci",calisma_izni_var:"Çalışma iznim var",yaz_staji:"Zorunlu yaz stajı",uzun_donem:"Uzun dönem staj",yeni_mezun:"Yeni mezun",turkce:"Türkçe",ingilizce:"İngilizce",ilana_gore_otomatik:"İlana göre",sade:"Sade",moderncv:"Modern CV",programlama_dili:"Programlama dili",cerceve:"Çerçeve",arac:"Araç",diger:"Diğer",veritabani:"Veritabanı",yuksek_lisans:"Yüksek lisans",onlisans:"Ön lisans",gonullu:"Gönüllü",yari_zamanli:"Yarı zamanlı",kisisel:"Kişisel"}
export function title(s:string){return labels[s]||s.replaceAll("_"," ").replaceAll("-"," ").replace(/^./,c=>c.toLocaleUpperCase("tr"))}
export function Select({name,value,options,set}:{name:string,value:string,options:string[],set:(v:string)=>void}){
 return <label>{name}<select value={value||""} onChange={e=>set(e.target.value)}><option value="">Seçin</option>{options.map(v=><option key={v} value={v}>{title(v)}</option>)}</select></label>
}
