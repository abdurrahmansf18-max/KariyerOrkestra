"use client"
import {useEffect,useRef,useState} from "react"
import Link from "next/link"
import {Paperclip,X,Send,Check,Ban,FileText,ArrowRight,Sparkles,FileDown,Radio,Rocket} from "lucide-react"
import {api,Title,Data,time,useAction} from "../ui"

const IZINLI=[".pdf",".docx",".txt",".md",".json",".csv",".jpg",".jpeg",".png",".webp"]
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
   if(!IZINLI.includes(ext)){setFileErr(`Desteklenmeyen dosya türü: ${f.name} (İzinli: PDF, DOCX, TXT, MD, JSON, CSV, JPG, PNG, WebP)`);continue}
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

 async function devam(k:string,taslakSurumu:number,hedef:"cv"|"cv_ve_ilan"){
  await api("sohbetler/"+k+"/devam",{taslak_surumu:taslakSurumu,hedef})
  await Promise.all([open(k),loadStatus()])
 }

 const starters=[
  "GitHub’ıma bak, projelerimi çıkarıp CV hazırla ve uygun ilanları bul.",
  "Ankara veya uzaktan Python backend stajı arıyorum.",
  "Profilimdeki eksikler neler?"
 ]

 return <><Title title="Şefle sohbet" sub="CV/belge ve GitHub linkini ver; Şef projelerini tarayıp profili, gerçek CV PDF’ini ve ilan keşfini dinamik olarak yönetsin."/>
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
   <div className="row"><Sparkles size={18}/><strong>Elindekileri buraya bırak, gerisini Şef yönetsin</strong></div>
   <p className="mt-2">CV’ni, belgelerini, <strong>profil fotoğrafını (JPG, PNG, WebP)</strong> ve <strong>GitHub bağlantını</strong> paylaş <strong>(en fazla 5 dosya, 10 MB)</strong>; depolarını otomatik inceleyip profil taslağını, tercihlerini, gerçek <strong>CV PDF</strong>’ini ve <strong>ilan aramasını</strong> birlikte başlatalım.</p>
   {durum&&durum.eksik_bolumler?.length>0&&<p className="mt-2"><strong>Şu an boş olan (isteğe bağlı) profil bölümleri:</strong> {durum.eksik_bolumler.join(", ")}.</p>}
   <div className="row mt-4">
    <button type="button" onClick={()=>inputRef.current?.click()}><Paperclip size={15}/>CV veya belge yükle</button>
    {starters.map(q=><button type="button" key={q} disabled={busy||noProvider} onClick={()=>run(()=>send(q))}>{q}</button>)}
   </div>
  </div>}

  {rows.map((m,i)=>{
   const aktifTaslak=!!(m.taslak_surumu&&durum?.taslak_var&&durum.taslak_surumu===m.taslak_surumu)
   const cvUrl=m.cv_pdf?"/api/profil/cv/"+String(m.cv_pdf.dosya).replace(/\.pdf$/,""):""
   return <div key={i} className={"bubble "+m.rol}>
    <small>{m.rol==="sef"?("Şef"+(m.model?" · "+m.model:"")):"Siz"}</small>
    {m.dosyalar?.length>0&&<div className="file-chips my-2">{m.dosyalar.map((d:Data,j:number)=><span key={j} className="file-chip"><FileText size={13}/>{d.ad} · {formatSize(d.boyut)}</span>)}</div>}
    <p className="whitespace-pre-line">{m.metin}</p>

    {m.cv_pdf&&<div className="chat-action-card">
     <div className="row spread">
      <div className="row"><FileText size={17}/><strong>Hazır CV (PDF)</strong><span className={"badge "+(m.cv_pdf.sayfa_sayisi>1?"teyit":"")}>{m.cv_pdf.sayfa_sayisi} sayfa · {m.cv_pdf.dil.toUpperCase()}</span></div>
      <div className="row">
       <a className="button primary" href={cvUrl} target="_blank" rel="noreferrer"><FileDown size={15}/>PDF’yi aç / indir</a>
      </div>
     </div>
    </div>}

    {m.calistirma&&<div className="chat-action-card">
     <div className="row spread">
      <div className="row"><Radio size={17}/><strong>Çalıştırma aktif: {m.calistirma.id}</strong></div>
      <div className="row">
       <Link href={"/canli?id="+m.calistirma.id} className="button primary"><Radio size={15}/>Canlı izle</Link>
       <Link href="/onay" className="button">Onay kutusu<ArrowRight size={14}/></Link>
      </div>
     </div>
    </div>}

    {aktifTaslak&&<div className="chat-action-card">
     <div className="row">
      <button type="button" className="primary" disabled={busy} onClick={()=>run(()=>devam(id,m.taslak_surumu,"cv_ve_ilan"))}>
       <Rocket size={15}/>Taslağı onayla, CV hazırla ve ilan ara
      </button>
      <button type="button" disabled={busy} onClick={()=>run(()=>devam(id,m.taslak_surumu,"cv"))}>
       <Check size={15}/>Onayla ve CV PDF oluştur
      </button>
      <Link href="/profil" className="link">Aday profilinde incele →</Link>
     </div>
    </div>}

    {!aktifTaslak&&m.taslak_guncellendi&&<div className="mt-3"><Link href="/profil" className="link">Aday profili ekranını aç →</Link></div>}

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
   </div>
  })}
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
   <textarea value={s} onChange={e=>text(e.target.value)} rows={3} placeholder="Örn. GitHub’ıma bakıp CV’mi hazırla ve Ankara’da bana uygun yazılım stajlarını bul…"/>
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
