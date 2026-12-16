"use client"
import {useEffect,useState} from "react"
import {api,Title,Data,start,useAction,Empty} from "../ui"
export default function Analysis(){
 const [rows,set]=useState<Data[]>([]),[groups,group]=useState<Data>({})
 const {run,busy,notice}=useAction()
 useEffect(()=>{run(async()=>{
  set(await api("analiz"))
  const g:Data={}
  for(const p of await api("onay")){
   if(["bekliyor","reddedildi","hazir"].includes(p.durum))continue
   const k=p.ilan.baslik+" · "+(p.ilan.sektor||p.ilan.firma)
   g[k]??=[0,0];g[k][1]++;if(["gorusme","teklif","olumsuz"].includes(p.durum))g[k][0]++
  }
  group(g)
 })},[])
 return <><Title title="Başvuru analizi" sub="Görüşme, teklif ve olumsuz yanıtlar dönüş hesabına katılır."/>
 <button className="primary" disabled={busy} onClick={()=>run(()=>start("analiz"))}>Yeni analiz çalıştır</button>{notice}
 {!!Object.keys(groups).length&&<section><h2>Rol ve sektöre göre dönüşler</h2>{Object.keys(groups).map(k=><div key={k} className="entry"><div className="row spread">{k}<strong>{groups[k].join(" / ")}</strong></div><progress className="accent-emerald-700 w-full" value={groups[k][0]} max={groups[k][1]}/></div>)}</section>}
 {!rows.length&&<Empty>Henüz analiz raporu yok.</Empty>}{rows.map((r,i)=><section key={i}><small>{r.tarih}</small><h2>{r.basvuru?"%"+Math.round(100*r.donus/r.basvuru)+" dönüş":"Başvuru yok"}</h2><p>{r.ozet}</p>{r.oneriler.map((x:string,j:number)=><blockquote key={j}>{x}</blockquote>)}</section>)}</>
}
