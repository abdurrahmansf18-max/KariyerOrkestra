"use client"
import {useEffect,useRef,useState} from "react"
import Link from "next/link"
import {Paperclip,X,Send,Check,Ban,FileText,ArrowRight,Sparkles} from "lucide-react"
import {api,Title,Data,time,useAction} from "../ui"

const IZINLI=[".pdf",".docx",".txt",".md",".json",".csv"]
const MAKS_DOSYA=5
const MAKS_DOSYA_BAYT=10*1024*1024
const MAKS_TOPLAM_BAYT=25*1024*1024

function formatSize(n:number){return n>=1048576?(n/1048576).toFixed(1)+" MB":Math.max(1,Math.round(n/1024))+" KB"}

function readBase64(file:File){
 return new Promise<string>((yes,no)=>{
  const r=new FileReader()
  r.onload=()=>yes(String(r.result).split(",")[1]||"")
  r.onerror=no
  r.readAsDataURL(file)
 })
}

export default function Chat(){
 const [chats,list]=useState<Data[]>([]),[id,set]=useState(""),[rows,messages]=useState<Data[]>([])
 const [s,text]=useState(""),[files,setFiles]=useState<File[]>([]),[fileErr,setFileErr]=useState("")
 const [durum,setDurum]=useState<Data|null>(null),[noProvider,setNoProvider]=useState(false),[drag,setDrag]=useState(false)
 const inputRef=useRef<HTMLInputElement>(null)
 const {run,notice,busy}=useAction()

 async function loadStatus(){
  const [d,a]=await Promise.all([api("sohbetler/durum"),api("ayarlar")])
  setDurum(d)
  setNoProvider(!(a.roller?.sef||a.varsayilan)?.saglayici)
 }

 async function open(k:string){
  set(k)
  messages(k?await api("sohbetler/"+k):[])
 }

 useEffect(()=>{
  run(async()=>{
   const [c]=await Promise.all([api("sohbetler"),loadStatus()])
   const sorted=c.sort((a:Data,b:Data)=>b.zaman.localeCompare(a.zaman))
   list(sorted)
   await open(sorted[0]?.id||"")
  })
 },[])

 function addFiles(incoming:FileList|File[]){
  setFileErr("")
  const next=[...files]
  for(const f of Array.from(incoming)){
   const ext="."+(f.name.split(".").pop()||"").toLowerCase()
   if(!IZINLI.includes(ext)){setFileErr(`Desteklenmeyen dosya türü: ${f.name} (İzinli: PDF, DOCX, TXT, MD, JSON, CSV)`);continue}
   if(f.size>MAKS_DOSYA_BAYT){setFileErr(`${f.name} dosyası 10 MB sınırını aşıyor.`);continue}
   if(next.length>=MAKS_DOSYA){setFileErr(`Tek mesajda en fazla ${MAKS_DOSYA} dosya ekleyebilirsin.`);break}
   const total=next.reduce((sum,x)=>sum+x.size,0)+f.size
   if(total>MAKS_TOPLAM_BAYT){setFileErr("Toplam dosya boyutu 25 MB sınırını aşıyor.");break}
   if(!next.some(x=>x.name===f.name&&x.size===f.size)) next.push(f)
  }
  setFiles(next)
 }

 async function send(customText?:string){
  const metin=(customText!==undefined?customText:s).trim()
  if(!metin&&!files.length)return
  if(noProvider) throw Error("Önce Ajanlar ve ayarlar ekranından bir sağlayıcı bağlayıp seçin.")
  let k=id
  if(!k){const c=await api("sohbetler",{});k=c.id;list([c,...chats]);set(k)}
  const dosyalar=await Promise.all(files.map(async f=>({ad:f.name,veri:await readBase64(f)})))
  await api("sohbetler/"+k+"/mesajlar",{metin,dosyalar})
  text("");setFiles([]);setFileErr("")
  await Promise.all([open(k),loadStatus()])
 }

 async function karar(k:string,kararDegeri:"onayla"|"vazgec"){
  await api("sohbetler/"+k+"/onay",{karar:kararDegeri})
  await Promise.all([open(k),loadStatus()])
 }

 const starters=[
  "Eksik profil alanlarım neler? Neler ekleyebilirim?",
  "İstanbul veya uzaktan Python backend stajı arıyorum.",
  "Mevcut arama tercihlerimi özetle."
 ]

 return <><Title title="Şefle sohbet" sub="CV/belge yükle veya kendini anlat; Şef Profilim ve Tercihlerim alanlarını senin yerine taslak olarak doldursun."/>
 <div className="row spread mb-3">
  <select className="chat-select" aria-label="Sohbet geçmişi" value={id} onChange={e=>run(()=>open(e.target.value))}>
   <option value="">Yeni sohbet</option>
   {chats.map(c=><option key={c.id} value={c.id}>{c.baslik} · {time(c.zaman)}</option>)}
  </select>
  {durum&&<div className="row">
   <span className={"badge "+(durum.taslak_var?"bekliyor":"")}>{durum.taslak_var?"Taslak onay bekliyor":durum.profil_durumu==="onayli"?"Profil onaylı":"Profil boş"}</span>
   <Link href="/profil" className="button">Aday profili<ArrowRight size={15}/></Link>
  </div>}
 </div>

 {noProvider&&<div className="notice mb-3">Şef ile konuşmak için önce <Link href="/ayarlar" className="link">Ajanlar ve ayarlar</Link> sayfasından bir sağlayıcı bağlayıp varsayılan olarak seçin.</div>}

 <section className="min-h-[42vh]">
  {!rows.length&&<div className="welcome-box">
   <div className="row"><Sparkles size={18}/><strong>Başlamak için elindekileri buraya bırakabilirsin</strong></div>
   <p className="mt-2">CV, transkript, sertifika veya proje notlarını <strong>(PDF, DOCX, TXT, MD, JSON, CSV · en fazla 5 dosya, 10 MB)</strong> aşağıdan ekleyebilir ya da kendini ve aradığın işi kısaca yazabilirsin. Boş alanları <strong>taslak</strong> olarak kaydederim; zaten kayıtlı bir bilgi değişecekse önce sana sorarım.</p>
   {durum&&durum.eksik_bolumler?.length>0&&<p className="mt-2"><strong>Şu an boş olan (isteğe bağlı) profil bölümleri:</strong> {durum.eksik_bolumler.join(", ")}.</p>}
   <div className="row mt-4">
    <button type="button" onClick={()=>inputRef.current?.click()}><Paperclip size={15}/>CV veya belge yükle</button>
    {starters.map(q=><button type="button" key={q} disabled={busy||noProvider} onClick={()=>run(()=>send(q))}>{q}</button>)}
   </div>
  </div>}

  {rows.map((m,i)=><div key={i} className={"bubble "+m.rol}>
   <small>{m.rol==="sef"?("Şef"+(m.model?" · "+m.model:"")):"Siz"}</small>
   {m.dosyalar?.length>0&&<div className="file-chips my-2">{m.dosyalar.map((d:Data,j:number)=><span key={j} className="file-chip"><FileText size={13}/>{d.ad} · {formatSize(d.boyut)}</span>)}</div>}
   <p className="whitespace-pre-line">{m.metin}</p>
   {m.taslak_guncellendi&&<div className="mt-3"><Link href="/profil" className="link">Aday profili ekranında incele ve onayla →</Link></div>}
   {m.bekleyen_degisiklik&&<div className="conflict-box">
    <div className="row spread"><strong>Önceden kayıtlı bilgilerle çelişen değişiklikler</strong>
     {m.bekleyen_degisiklik.durum!=="bekliyor"&&<span className={"badge "+(m.bekleyen_degisiklik.durum==="reddedildi"?"reddedildi":"")}>{m.bekleyen_degisiklik.durum==="onaylandi"?"Onaylandı":"Vazgeçildi"}</span>}
    </div>
    <ul className="conflict-list">
     {m.bekleyen_degisiklik.degisiklikler.map((c:Data,j:number)=><li key={j}><strong>{c.etiket}:</strong> <span className="old-val">{String(c.mevcut)}</span> → <span className="new-val">{String(c.yeni)}</span></li>)}
    </ul>
    {m.bekleyen_degisiklik.durum==="bekliyor"&&<div className="row mt-3">
     <button type="button" className="primary" disabled={busy} onClick={()=>run(()=>karar(id,"onayla"))}><Check size={15}/>Değişiklikleri onayla</button>
     <button type="button" disabled={busy} onClick={()=>run(()=>karar(id,"vazgec"))}><Ban size={15}/>Vazgeç</button>
    </div>}
   </div>}
  </div>)}
 </section>

 <form className={"bar composer "+(drag?"is-drag":"")}
  onDragOver={e=>{e.preventDefault();setDrag(true)}}
  onDragLeave={()=>setDrag(false)}
  onDrop={e=>{e.preventDefault();setDrag(false);if(e.dataTransfer.files?.length)addFiles(e.dataTransfer.files)}}
  onSubmit={e=>{e.preventDefault();run(()=>send())}}>
  <input ref={inputRef} type="file" multiple accept={IZINLI.join(",")} hidden onChange={e=>{if(e.target.files?.length)addFiles(e.target.files);e.target.value=""}}/>
  {files.length>0&&<div className="file-chips mb-3">
   {files.map((f,i)=><span key={f.name+i} className="file-chip">
    <FileText size={14}/>{f.name} · {formatSize(f.size)}
    <button type="button" className="chip-x" aria-label="Dosyayı kaldır" onClick={()=>setFiles(files.filter((_,j)=>j!==i))}><X size={13}/></button>
   </span>)}
  </div>}
  {fileErr&&<div className="notice mb-2">{fileErr}</div>}
  <label>Mesajınız (veya dosya bırakın)
   <textarea value={s} onChange={e=>text(e.target.value)} rows={3} placeholder="Örn. Eklediğim CV’den profilimi doldur veya 'Ankara’da Python stajı arıyorum'…"/>
  </label>
  <div className="row spread mt-3">
   <button type="button" disabled={busy||files.length>=MAKS_DOSYA} onClick={()=>inputRef.current?.click()}>
    <Paperclip size={16}/>Dosya ekle ({files.length}/{MAKS_DOSYA})
   </button>
   <button disabled={(!s.trim()&&!files.length)||busy} className="primary">
    <Send size={15}/>{busy?"İşleniyor…":"Gönder"}
   </button>
  </div>
  {notice}
 </form></>
}
