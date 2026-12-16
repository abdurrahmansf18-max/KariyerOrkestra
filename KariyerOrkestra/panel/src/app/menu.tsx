"use client"
import Link from "next/link"
import {usePathname} from "next/navigation"
import {Orbit,LayoutDashboard,Radio,History,Inbox,MessagesSquare,BriefcaseBusiness,ChartColumn,UserRound,SlidersHorizontal,ShieldCheck,LogOut} from "lucide-react"
const links=[
  ["/","Genel bakış",LayoutDashboard],["/canli","Canlı izleme",Radio],["/calistirmalar","Çalıştırmalar",History],
  ["/onay","Onay kutusu",Inbox],["/basvurular","Başvurular",BriefcaseBusiness],["/sohbet","Şefle sohbet",MessagesSquare],
  ["/analiz","Analiz",ChartColumn],["/profil","Aday profili",UserRound],["/ayarlar","Ajanlar ve ayarlar",SlidersHorizontal]
] as const
export default function Menu(){
 const p=usePathname()
 if(p==="/giris")return null
 async function cikis(){await fetch("/api/oturum",{method:"DELETE"});location.href="/giris"}
 return <aside><div className="logo"><Orbit size={30}/>Kariyer Orkestra</div><nav>{links.map(([url,label,Icon],i)=>
 <div key={url}>{(i===0||i===3||i===7)&&<small>{i===0?"Çalışma alanı":i===3?"Başvuru yönetimi":"Yapılandırma"}</small>}
 <Link className={p===url?"current":""} href={url}><Icon size={18}/>{label}</Link></div>)}</nav>
 <div className="aside-foot"><footer><ShieldCheck size={18}/> Kullanıcı onayı gerekli</footer>
 <button type="button" className="logout-btn" onClick={cikis}><LogOut size={16}/>Çıkış yap</button></div></aside>
}
