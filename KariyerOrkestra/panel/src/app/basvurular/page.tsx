"use client"
import {useEffect,useState} from "react"
import {api,request,Title,Data,status,useAction,Empty} from "../ui"
export default function Track(){
 const [rows,set]=useState<Data[]>([]),[ids,pick]=useState<string[]>([])
 const {run,notice,busy}=useAction()
 async function load(){set((await api("onay")).filter((x:Data)=>!["bekliyor","reddedildi"].includes(x.durum)))}
 useEffect(()=>{run(load)},[])
 async function csv(){
  const url=URL.createObjectURL(await (await request("csv",{ids})).blob())
  const link=document.createElement("a");link.href=url;link.download="universite.csv";link.click();setTimeout(()=>URL.revokeObjectURL(url),2000)
 }
 return <><Title title="Başvurular" sub="Başvuruyu firmanın resmî sayfasında tamamlayın ve durumunu burada güncelleyin."/>
 <button disabled={busy||!ids.length} className="primary" onClick={()=>run(csv)}>Üniversite CSV indir ({ids.length})</button>{notice}
 {!rows.length&&<Empty>Henüz onaylı paket yok.</Empty>}
 {rows.map(p=><section key={p.id}><div className="row spread"><label className="row text-lg"><input type="checkbox" checked={ids.includes(p.id)} onChange={e=>pick(e.target.checked?[...ids,p.id]:ids.filter(x=>x!==p.id))}/>{p.ilan.firma} · {p.ilan.baslik}</label><span className="badge">{status[p.durum]}</span></div>
 <p className="my-4">{p.metin}</p><div className="row"><a download={p.pdf} className="button" href={"/api/pdf/"+p.id}>CV indir</a><button onClick={()=>run(()=>navigator.clipboard.writeText(p.metin),"Metin kopyalandı.")}>Metni kopyala</button><a className="link" href={p.ilan.url} target="_blank" rel="noreferrer">Resmî sayfayı aç ↗</a></div>
 {p.notlar?.map((x:string,i:number)=><blockquote key={i}>{x}</blockquote>)}
 <form onSubmit={e=>{e.preventDefault();const form=e.currentTarget;const data=Object.fromEntries(new FormData(form));run(async()=>{await api("onay/"+p.id,data);await load();(form.elements.namedItem("not") as HTMLInputElement).value=""},"Takip güncellendi.")}}>
 <div className="fields"><label>Durum<select name="durum" defaultValue={p.durum}>{["hazir","basvuruldu","asistana_iletildi","gorusme","teklif","olumsuz"].map(s=><option key={s} value={s}>{status[s]}</option>)}</select></label>
 <label>Takip tarihi<input type="date" name="takip" defaultValue={p.takip}/></label><label>Takip notu<input name="not"/></label></div>
 <button disabled={busy}>Takibi kaydet</button></form></section>)}</>
}
