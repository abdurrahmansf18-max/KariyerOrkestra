"use client"
import {useEffect,useState} from "react"
import {ArrowUpRight,Search,Plus,Inbox,Send,CalendarCheck} from "lucide-react"
import Link from "next/link"
import {Title,api,start,Badge,useAction,Data,Empty} from "./ui"
export default function Home(){
 const [rows,set]=useState<Data[]>([]),[model,show]=useState<Data>(),[prof,profile]=useState<Data>(),[open,form]=useState(false)
 const [provider,info]=useState<Data>()
 const {run,busy,notice}=useAction()
 useEffect(()=>{run(async()=>{
  const [a,b,c]=await Promise.all([api("onay"),api("profil"),api("ayarlar")])
  set(a);profile(b);show(c.varsayilan)
  const list=await api("saglayicilar");info(c.varsayilan?list.find((x:Data)=>x.id===c.varsayilan.saglayici):null)
 })},[])
 const count=(...states:string[])=>rows.filter(r=>states.includes(r.durum)).length
 const cards=[["Onay bekleyen",count("bekliyor"),Inbox,"/onay"],["Başvuruya hazır",count("hazir"),Send,"/basvurular"],["Görüşme ve teklif",count("gorusme","teklif"),CalendarCheck,"/analiz"]] as const
 return <><Title title="Genel bakış" sub="İlan keşfinden görüşmeye kadar tüm başvurularınız."/>
 <section className="hero"><div className="relative z-10"><small>İlan keşfi</small><h2>Yeni fırsatları araştırın</h2>
 <p>Tercihlerinize uygun ilanları bulun. CV ve başvuru metinlerini göndermeden önce inceleyin.</p>
 <div className="row mt-5">{prof?.profil?<button disabled={busy} onClick={()=>run(()=>start("kesif-ve-hazirlama"))}><Search size={18}/>İlan ara ve paket hazırla</button>:<Link className="button" href="/profil">Profili tamamla <ArrowUpRight size={17}/></Link>}
 <button className="outlineBtn" onClick={()=>form(!open)}><Plus size={17}/>İlan ekle</button></div></div></section>
 {notice}
 {open&&<section><h2>Tek ilan hazırla</h2>{!prof?.profil?<Link href="/profil">Önce profilinizi onaylayın.</Link>:<form onSubmit={e=>{e.preventDefault();const ilan=Object.fromEntries(new FormData(e.currentTarget));if(!ilan.son_tarih)delete ilan.son_tarih;run(()=>start("tek-ilan-hazirla",{ilan}))}}>
 <div className="fields">{Object.entries({firma:"Firma",baslik:"İlan başlığı",konum:"Konum",sektor:"Sektör",url:"Resmî bağlantı",son_tarih:"Son başvuru tarihi"}).map(([k,v])=><label key={k}>{v}<input required={k!=="sektor"&&k!=="son_tarih"} name={k} type={k==="url"?"url":k==="son_tarih"?"date":"text"}/></label>)}</div>
 <label>İlan metni<textarea rows={5} required name="metin"/></label><button className="primary mt-3" disabled={busy}>Paketi hazırla</button></form>}</section>}
 <div className="fields">{cards.map(([label,n,Icon,url])=><Link key={label} href={url} className="stat"><div className="row spread"><p>{label}</p><Icon size={19}/></div><strong>{n}</strong></Link>)}</div>
 <div className="cols"><section><div className="row spread"><h2>Son paketler</h2><Link href="/basvurular" className="link">Takibe git ↗</Link></div>
 {rows.length===0&&<Empty>Hazırlanan paketler burada görünecek.</Empty>}
 {rows.slice(-5).reverse().map(x=><Link key={x.id} href={x.durum==="bekliyor"?"/onay":"/basvurular"} className="entry row spread"><div><h3>{x.ilan.firma}</h3><p>{x.ilan.baslik}</p></div><Badge value={x.durum}/></Link>)}</section>
 <section><h2>Varsayılan sağlayıcı</h2><h3 className="mt-4">{provider?.ad||model?.saglayici||"Henüz seçilmedi"}</h3><p>{model?`${model.model} ${model.efor||""}`:"Ajanlar ve ayarlar bölümünden bir abonelik bağlayıp varsayılan sağlayıcıyı seçin."}</p>
 {provider?.kotalar.map((k:Data,i:number)=><p key={i}>{k.pencere} · %{k.kalan_yuzde} kaldı</p>)}
 <Link href="/ayarlar" className="link block mt-4">Ayarları yönet ↗</Link></section></div></>
}
