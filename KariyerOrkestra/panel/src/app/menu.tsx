"use client"
import {useEffect,useState} from "react"
import Link from "next/link"
import {usePathname} from "next/navigation"
import {
 Orbit,LayoutDashboard,Radio,History,Inbox,MessagesSquare,BriefcaseBusiness,
 ChartColumn,UserRound,SlidersHorizontal,ShieldCheck,LogOut,PanelLeftClose,PanelLeftOpen,
 Menu as MenuIcon,X,Sun,Moon
} from "lucide-react"

const links=[
 ["/","Genel bakış",LayoutDashboard],["/canli","Canlı izleme",Radio],["/calistirmalar","Çalıştırmalar",History],
 ["/onay","Onay kutusu",Inbox],["/basvurular","Başvurular",BriefcaseBusiness],["/sohbet","Şefle sohbet",MessagesSquare],
 ["/analiz","Analiz",ChartColumn],["/profil","Aday profili",UserRound],["/ayarlar","Ajanlar ve ayarlar",SlidersHorizontal]
] as const

export default function Menu(){
 const p=usePathname()
 const [collapsed,setCollapsed]=useState(false)
 const [mobileOpen,setMobileOpen]=useState(false)
 const [theme,setTheme]=useState<"dark"|"light">("dark")

 useEffect(()=>{
  try{
   const saved=localStorage.getItem("ko_nav_collapsed")==="1"
   setCollapsed(saved)
   document.body.classList.toggle("nav-collapsed",saved)
   const t=localStorage.getItem("ko_theme")==="light"?"light":"dark"
   setTheme(t)
   document.documentElement.dataset.theme=t
  }catch{}
 },[])

 useEffect(()=>{setMobileOpen(false)},[p])

 if(p==="/giris")return null

 function toggleDesktop(){
  const next=!collapsed
  setCollapsed(next)
  document.body.classList.toggle("nav-collapsed",next)
  try{localStorage.setItem("ko_nav_collapsed",next?"1":"0")}catch{}
 }

 function toggleTheme(){
  const next=theme==="dark"?"light":"dark"
  setTheme(next)
  document.documentElement.dataset.theme=next
  try{localStorage.setItem("ko_theme",next)}catch{}
 }

 async function cikis(){await fetch("/api/oturum",{method:"DELETE"});location.href="/giris"}

 return <aside className={(collapsed?"is-collapsed ":"")+(mobileOpen?"mobile-open":"")}>
  <div className="aside-head">
   <Link href="/" className="logo" title="Kariyer Orkestra">
    <Orbit size={28}/><span className="nav-label">Kariyer Orkestra</span>
   </Link>
   <button type="button" className="nav-toggle desktop-only" onClick={toggleDesktop} aria-label={collapsed?"Yan paneli aç":"Yan paneli daralt"} title={collapsed?"Yan paneli aç":"Yan paneli daralt"}>
    {collapsed?<PanelLeftOpen size={18}/>:<PanelLeftClose size={18}/>}
   </button>
   <button type="button" className="nav-toggle mobile-only" onClick={()=>setMobileOpen(!mobileOpen)} aria-label={mobileOpen?"Menüyü kapat":"Menüyü aç"} aria-expanded={mobileOpen}>
    {mobileOpen?<X size={20}/>:<MenuIcon size={20}/>}
   </button>
  </div>
  <nav>
   {links.map(([url,label,Icon],i)=><div key={url}>
    {(i===0||i===3||i===7)&&<small className="nav-label">{i===0?"Çalışma alanı":i===3?"Başvuru yönetimi":"Yapılandırma"}</small>}
    <Link className={p===url?"current":""} href={url} title={label}>
     <Icon size={18}/><span className="nav-label">{label}</span>
    </Link>
   </div>)}
  </nav>
  <div className="aside-foot">
   <footer title="Kullanıcı onayı gerekli"><ShieldCheck size={18}/><span className="nav-label">Kullanıcı onayı gerekli</span></footer>
   <button type="button" className="theme-btn" onClick={toggleTheme} title={theme==="dark"?"Aydınlık moda geç":"Koyu moda geç"} aria-label={theme==="dark"?"Aydınlık moda geç":"Koyu moda geç"}>
    {theme==="dark"?<Sun size={16}/>:<Moon size={16}/>}
    <span className="nav-label">{theme==="dark"?"Aydınlık mod":"Koyu mod"}</span>
   </button>
   <button type="button" className="logout-btn" onClick={cikis} title="Çıkış yap"><LogOut size={16}/><span className="nav-label">Çıkış yap</span></button>
  </div>
 </aside>
}
