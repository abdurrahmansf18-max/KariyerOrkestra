"use client"
import {useEffect,useState} from "react"
import {Check,X,NotebookPen,RefreshCw} from "lucide-react"
import {api,start,Title,Data,Badge,Empty,useAction} from "../ui"

export default function Kutu(){
 const [rows,set]=useState<Data[]>([]),[idx,select]=useState(0),[note,n]=useState("")
 const {busy,run,notice}=useAction()
 async function load(){set((await api("onay")).filter((x:Data)=>x.durum==="bekliyor"));select(0);n("")}
 useEffect(()=>{run(load)},[])
 const p=rows[idx],a=p?.ilan,u=p?.uygunluk
 function act(durum?:string){run(async()=>{await api("onay/"+p.id,{durum,not:note.trim()});await load()},durum==="hazir"?"Paket hazır. Başvurulara eklendi.":durum?"Paket reddedildi.":"Not kaydedildi.")}
 return <><Title title={"Onay kutusu · "+rows.length} sub="Karar vermeden önce ilan kanıtını, metni ve CV’yi karşılaştırın."/>{notice}
 {!p?<section><Empty>Bekleyen paket yok.</Empty></section>:<>
 <select aria-label="İlan seç" value={idx} onChange={e=>{select(+e.target.value);n("")}}>{rows.map((x,i)=><option key={x.id} value={i}>{x.ilan.firma} · {x.ilan.baslik}</option>)}</select>
 <div className="cols review"><section><small>{a.firma}</small><h2>{a.baslik}</h2><p>{a.konum} · Son tarih {a.son_tarih||"belirtilmedi"}</p>
 <div className="my-5"><Badge value={u.kosul}/><blockquote>{u.kanit||"İlanda açık bir ifade yok."}</blockquote><p>{u.gerekce}</p></div>
 <details><summary>İlan metni</summary><p className="whitespace-pre-line">{a.metin}</p></details>
 <a className="link" href={a.url} target="_blank" rel="noreferrer">Resmî ilanı aç ↗</a>
 <h3 className="mt-6">Başvuru metni</h3><p className="whitespace-pre-line">{p.metin}</p>
 {p.notlar?.map((s:string,i:number)=><blockquote key={i}>{s}</blockquote>)}
 <label className="mt-6">Karar veya revizyon notu<textarea rows={3} placeholder="Örn. 'Python projesini üste al, metni daha kısa yaz' ya da ret gerekçesi…" value={note} onChange={e=>n(e.target.value)}/></label></section>
 <section><div className="row spread mb-3"><div className="row"><h2>CV önizlemesi</h2>{p.sayfa_sayisi&&<span className={"badge "+(p.sayfa_sayisi>1?"teyit":"")}>{p.sayfa_sayisi} sayfa</span>}</div><a className="link" rel="noreferrer" target="_blank" href={"/api/pdf/"+p.id}>PDF’yi aç ↗</a></div><iframe title="CV önizlemesi" src={"/api/pdf/"+p.id+"#toolbar=0"} className="w-full h-[65vh] rounded-lg"/></section></div>
 <div className="row bar spread"><div className="row"><button disabled={busy||!note.trim()} onClick={()=>act()}><NotebookPen size={17}/>Not bırak</button>
 <button disabled={busy||!note.trim()} onClick={()=>run(()=>start("paket-revize",{paket_id:p.id,not:note.trim()}))}><RefreshCw size={16}/>Notla revize et</button></div>
 <div className="row"><button className="danger" disabled={busy} onClick={()=>act("reddedildi")}><X size={17}/>Reddet</button><button className="primary" disabled={busy} onClick={()=>act("hazir")}><Check size={17}/>Onayla</button></div></div></>}</>
}
