"use client"
import Link from "next/link"
import {useEffect,useState} from "react"
import {Title,api,Data,Badge,jobs,Empty,useAction,time} from "../ui"
export default function Live(){
 const [events,add]=useState<Data[]>([]),[job,set]=useState<Data>(),[err,error]=useState(false)
 const {run,notice}=useAction()
 useEffect(()=>{
  let es:EventSource|undefined,closed=false
  run(async()=>{
   const id=new URLSearchParams(location.search).get("id")||(await api("calistirmalar"))[0]?.id
   if(!id)return
   const path="calistirmalar/"+id
   const j=await api(path);if(closed)return
   set(j);es=new EventSource("/api/"+path+"/olaylar")
   es.onopen=()=>{error(false);add([])}
   es.onmessage=e=>{const x=JSON.parse(e.data);add(a=>[...a,x])
    if(x.tur==="bitis"){es?.close();run(async()=>set(await api(path)))}
   }
   es.onerror=()=>error(true)
  })
  return ()=>{closed=true;es?.close()}
 },[])
 return <><Title title="Canlı izleme" sub="Ajanlar, araçlar ve Şefin kararları olay sırasıyla gösterilir."/>{notice}
 {!job?<Empty>İzlenecek çalışma bulunamadı.</Empty>:<section><div className="row spread"><div><h2>{jobs[job.tur]}</h2><p>{job.id}</p></div><Badge value={job.durum}/>
 {["sirada","calisiyor"].includes(job.durum)&&<button className="danger" onClick={()=>run(async()=>set(await api("calistirmalar/"+job.id+"/iptal",{})))}>İptal et</button>}
 <Link className="link" href={job.tur==="analiz"?"/analiz":job.tur==="profil-cikar"?"/profil":"/onay"}>Sonuçlara git ↗</Link></div>
 {err&&<p>Akışa yeniden bağlanılıyor…</p>}<ol className="timeline">{events.map((x,i)=><li key={i}><small>{time(x.zaman)} · {x.tur}</small><h3>{x.mesaj}</h3>{x.model&&<p>{x.saglayici} · {x.model}</p>}</li>)}</ol></section>}</>
}
