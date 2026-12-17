"use client"
import {useState} from "react"
export type Data=Record<string,any>
export async function request(path:string,data?:unknown) {
 const r=await fetch("/api/"+path,data===undefined?{cache:"no-store"}:{method:"POST",headers:{"Content-Type":"application/json","X-Ajans":"panel"},body:JSON.stringify(data)})
 if(r.status===401){location.href="/giris";throw new Error("Oturum gerekli.")}
 if(!r.ok){
  let msg="İşlem tamamlanamadı. Girdileri ve bağlantıyı kontrol edin."
  try{const j=await r.clone().json();if(j?.hata)msg=j.hata}catch{}
  throw new Error(msg)
 }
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
export function HelpTip({tip}:{tip?:string}){
 if(!tip)return null
 return <span className="tip-wrap" tabIndex={0} role="button" aria-label={tip} onClick={e=>e.preventDefault()}>
  <span className="tip-icon" aria-hidden="true">?</span>
  <span className="tip-box" role="tooltip">{tip}</span>
 </span>
}
export const labels:Data={tc_vatandasi:"T.C. vatandaşı",belirtilmedi:"Belirtilmedi",yabanci_ogrenci:"Yabancı öğrenci",calisma_izni_var:"Çalışma iznim var",yaz_staji:"Zorunlu yaz stajı",uzun_donem:"Uzun dönem staj",yeni_mezun:"Yeni mezun",turkce:"Türkçe",ingilizce:"İngilizce",ilana_gore_otomatik:"İlana göre",sade:"Sade",moderncv:"Modern CV",programlama_dili:"Programlama dili",cerceve:"Çerçeve",arac:"Araç",diger:"Diğer",veritabani:"Veritabanı",yuksek_lisans:"Yüksek lisans",onlisans:"Ön lisans",gonullu:"Gönüllü",yari_zamanli:"Yarı zamanlı",kisisel:"Kişisel",tam_zamanli:"Tam zamanlı",serbest:"Serbest",ekip:"Ekip",ders:"Ders",staj:"Staj",fikir:"Fikir",gelistiriliyor:"Geliştiriliyor",calisiyor:"Çalışıyor",tamamlandi:"Tamamlandı",lisans:"Lisans",doktora:"Doktora"}
export function title(s:string){return labels[s]||s.replaceAll("_"," ").replaceAll("-"," ").replace(/^./,c=>c.toLocaleUpperCase("tr"))}
export function Select({name,value,options,set,tip}:{name:string,value:string,options:string[],set:(v:string)=>void,tip?:string}){
 return <label><span className="field-label">{name}<HelpTip tip={tip}/></span><select value={value||""} onChange={e=>set(e.target.value)}><option value="">Belirtilmedi</option>{options.map(v=><option key={v} value={v}>{title(v)}</option>)}</select></label>
}
export function time(s:string){return new Date(s).toLocaleString("tr-TR",{dateStyle:"medium",timeStyle:"short",timeZone:"Europe/Istanbul"})}
export const status:Data={bekliyor:"Onay bekliyor",hazir:"Hazır",reddedildi:"Reddedildi",basvuruldu:"Başvuruldu",asistana_iletildi:"Asistana iletildi",gorusme:"Görüşme",teklif:"Teklif",olumsuz:"Olumsuz",sirada:"Sırada",calisiyor:"Çalışıyor",tamamlandi:"Tamamlandı",iptal:"İptal edildi",hata:"Hata",acik:"Yabancı öğrencilere açık",kisit:"Kısıt var",teyit:"Teyit gerekli"}
export const jobs:Data={"kesif-ve-hazirlama":"İlan keşfi ve hazırlık","tek-ilan-hazirla":"Tek ilan hazırlığı","paket-revize":"Paket revizyonu","profil-cikar":"Profil çıkarma",analiz:"Başvuru analizi"}
export function Badge({value}:{value:string}){return <span className={"badge "+value}>{status[value]||value}</span>}
export async function start(tur:string,ek:Data={}){const r=await api("calistir",{tur,...ek});location.href="/canli?id="+r.id}
export function Empty({children}:{children:React.ReactNode}){return <p className="py-6 text-center">{children}</p>}
