"use client"
import {useEffect,useState} from "react"
import {api,Title,Data,time,useAction,Empty} from "../ui"
export default function Chat(){
 const [chats,list]=useState<Data[]>([]),[id,set]=useState(""),[rows,messages]=useState<Data[]>([]),[s,text]=useState("")
 const {run,notice,busy}=useAction()
 async function open(k:string){set(k);messages(k?await api("sohbetler/"+k):[])}
 useEffect(()=>{run(async()=>{const c=(await api("sohbetler")).sort((a:Data,b:Data)=>b.zaman.localeCompare(a.zaman));list(c);await open(c[0]?.id||"")})},[])
 async function send(){
  let k=id
  if(!k){const c=await api("sohbetler",{});k=c.id;list([c,...chats]);set(k)}
  await api("sohbetler/"+k+"/mesajlar",{metin:s});text("");await open(k)
 }
 return <><Title title="Şefle sohbet" sub="Tercihlerinizi belirtin, bekleyen paketleri sorun veya bir çalışma başlatın."/>
 <select aria-label="Sohbet geçmişi" value={id} onChange={e=>run(()=>open(e.target.value))}><option value="">Yeni sohbet</option>{chats.map(c=><option key={c.id} value={c.id}>{c.baslik} · {time(c.zaman)}</option>)}</select>
 <section className="min-h-[42vh]">{!rows.length&&<Empty>Örneğin “Ankara öncelikli olsun” yazabilirsiniz.</Empty>}
 {rows.map((m,i)=><div key={i} className={"bubble "+m.rol}><small>{m.rol==="sef"?"Şef · "+m.model:"Siz"}</small><p className="whitespace-pre-line">{m.metin}</p></div>)}</section>
 <form className="bar" onSubmit={e=>{e.preventDefault();run(send)}}><label>Mesajınız<textarea value={s} onChange={e=>text(e.target.value)} rows={3}/></label>
 <button disabled={!s.trim()||busy} className="primary ml-auto mt-3">{busy?"Bekleyin…":"Gönder"}</button>{notice}</form></>
}
