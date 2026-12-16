"use client"
import {useEffect,useState} from "react"
import {Plus,Save,Check,FileUp} from "lucide-react"
import {Title,Data,api,Select,useAction} from "../ui"
const sections:Record<string,[string,string,string]>={
 egitim:["Eğitim","egt","kurum bolum bolum_en derece baslangic bitis not_ortalamasi sehir"],
 deneyim:["Deneyim","dny","kurum unvan unvan_en tur baslangic bitis sehir"],
 projeler:["Projeler","prj","ad ad_en tur aciklama github baslangic bitis tamamlanma"],
 beceriler:["Beceriler","bcr","ad ad_en kategori"],diller:["Diller","dil","dil_en seviye seviye_en belge"],
 sertifikalar:["Sertifikalar","srt","ad ad_en kurum tarih url"]}
const names:Data={ad_soyad:"Ad soyad",eposta:"E-posta",sehir:"Şehir",ulke:"Ülke",linkedin:"LinkedIn",github:"GitHub URL",web:"Portföy / web",bolum:"Bölüm",baslangic:"Başlangıç",bitis:"Bitiş",not_ortalamasi:"Not ortalaması",tur:"Tür",aciklama:"Açıklama",url:"Doğrulama bağlantısı",vatandaslik:"Vatandaşlık ve çalışma izni",pozisyon:"Pozisyon",is_gunu:"İş günü",sehirler:"Öncelikli şehirler",diger_sehirler:"Diğer şehirler",roller:"Hedef roller",istenmeyen:"İstenmeyen alanlar",firmalar:"Hariç firmalar",sektorler:"Hariç sektörler",cv_dili:"CV dili",sablon:"Şablon",asistan:"Asistan veya danışman"}
const options:Data={derece:"onlisans lisans yuksek_lisans doktora",deneyim:"staj tam_zamanli yari_zamanli gonullu serbest",projeler:"kisisel ekip ders staj",tamamlanma:"fikir gelistiriliyor calisiyor tamamlandi",kategori:"programlama_dili cerceve veritabani arac diger",vatandaslik:"belirtilmedi tc_vatandasi yabanci_ogrenci calisma_izni_var",pozisyon:"yaz_staji uzun_donem yeni_mezun",cv_dili:"turkce ingilizce ilana_gore_otomatik",sablon:"sade moderncv"}
function clean(x:any):any{
 if(Array.isArray(x))return x.map(clean)
 if(x&&typeof x==="object")return Object.fromEntries(Object.entries(x).filter(([k,v])=>v!==""&&k!=="dogrulandi").map(([k,v])=>[k,clean(v)]))
 return x
}
export default function Page(){
 const [pref,tab]=useState(false),[p,set]=useState<Data>({kisisel:{}}),[t,setT]=useState<Data>({}),[v,version]=useState(0)
 const [file,upload]=useState<File>(),[gh,git]=useState(""),[noProvider,setNoProvider]=useState(true),[ready,load]=useState(false)
 const {run,busy,notice}=useAction()
 async function refresh(){
  const [r,a,b]=await Promise.all([api("profil"),api("tercihler"),api("ayarlar")])
  set(r.taslak||r.profil||{kisisel:{}});version(r.taslak?.taslak_surumu||0);setT(a)
  setNoProvider(!(b.roller["profil-github"]||b.varsayilan)?.saglayici);load(true)
 }
 useEffect(()=>{run(refresh)},[])
 function change(){set({...p,durum:"taslak"});version(0)}
 function fields(keys:string,x:Data,section=""){
  return <div className="fields">{keys.split(" ").map(k=>{
   const key=k.replace(/_en$/,""),name=(names[key]||key[0].toUpperCase()+key.slice(1))+(k.endsWith("_en")?" (İngilizce)":"")
   const opt=options[k==="tur"?section:k]
   function update(val:any){x[k]=val;if(section==="pref")setT({...t});else change()}
   const kind=section==="pref"&&["baslangic","bitis"].includes(k)?"date":k==="is_gunu"?"number":k==="eposta"?"email":"text"
   return opt?<Select key={k} name={name} options={opt.split(" ")} value={x[k]} set={update}/>:<label key={k}>{name}<input type={kind} value={Array.isArray(x[k])?x[k].join(", "):x[k]??""} onChange={e=>update(e.target.value)}/></label>
  })}</div>
 }
 function check(label:string,x:Data,key:string,refresh:()=>void){return <label className="row"><input type="checkbox" checked={!!x[key]} onChange={e=>{x[key]=e.target.checked;refresh()}}/>{label}</label>}
 async function save(){
  if(pref){
   const x=clean(t)
   if(x.baslangic && x.bitis && x.bitis<x.baslangic) throw Error("Bitiş tarihi başlangıçtan önce olamaz.")
   if(typeof x.lever==="string") x.lever=x.lever.split("\n").filter(Boolean).map((r:string)=>r.split("|").map(v=>v.trim()))
   if(typeof x.panolar==="string") x.panolar=x.panolar.split("\n").filter(Boolean).map((r:string)=>r.split("|").map(v=>v.trim()))
   if(typeof x.apify_aktorler==="string") x.apify_aktorler=x.apify_aktorler.split("\n").map((v:string)=>v.trim()).filter(Boolean)
   for(const key of ["sehirler","diger_sehirler","roller","istenmeyen","firmalar","sektorler"])if(!Array.isArray(x[key]))x[key]=(x[key]||"").split(",").map((v:string)=>v.trim()).filter(Boolean)
   if(x.is_gunu)x.is_gunu=Number(x.is_gunu)
   setT(await api("tercihler",x))
  }else{
   const x:Data={kisisel:p.kisisel}
   for(const k of Object.keys(sections)) x[k]=(p[k]||[]).map((r:Data)=>r.maddeler?{...r,maddeler:r.maddeler.filter((m:Data)=>m.metin.trim())}:r)
   const r=await api("profil/taslak",clean(x));set(r.taslak||r.profil);version(r.taslak?.taslak_surumu||0)
  }
 }
 async function extract(){
  const data:Data={tur:"profil-cikar",github:gh}
  if(noProvider)throw Error("Kendi CV’niz için önce Ajanlar ve ayarlar bölümünden bir sağlayıcı bağlayıp seçin.")
  if(file){
   if(file.size>10000000) throw Error("En fazla 10 MB yükleyebilirsiniz.")
   const veri=await new Promise<string>((yes,no)=>{const r=new FileReader();r.onload=()=>yes(String(r.result).split(",")[1]);r.onerror=no;r.readAsDataURL(file)})
   data.dosya={ad:file.name,veri}
  }
  const r=await api("calistir",data);location.href="/canli?id="+r.id
 }
 const k=p.kisisel
 return <><Title title="Aday profili" sub="CV içeriğinizi gözden geçirin ve hangi ilanları arayacağınızı belirleyin."/>
 <div className="tabs">{["Profilim","Arama tercihleri ve kurallarım"].map((s,i)=><button key={s} className={+pref===i?"active":""} onClick={()=>tab(!!i)}>{s}</button>)}</div>
 {!ready?<p>Profil yükleniyor…</p>:pref?<section><h2>Arama ölçütleri</h2><p>Birden fazla değer için virgül kullanın.</p>
 {fields("vatandaslik pozisyon baslangic bitis is_gunu sehirler diger_sehirler roller istenmeyen",t,"pref")}
 <h3>Çalışma şekli</h3><div className="row my-4">{["uzaktan","hibrit","ofis"].map((a,i)=><label className="row" key={a}><input type="checkbox" checked={t.calisma?.includes(a)||false} onChange={e=>setT({...t,calisma:e.target.checked?[...t.calisma||[],a]:t.calisma.filter((b:string)=>b!==a)})}/>{["Uzaktan","Hibrit","Ofis"][i]}</label>)}</div>
 {fields("firmalar sektorler cv_dili sablon asistan",t,"pref")}<label className="mb-4">Şirket kariyer panoları (Lever · Greenhouse · Ashby · Workable) · Her satıra: URL | Firma<textarea rows={4} placeholder={"https://boards.greenhouse.io/firma | Firma\nhttps://jobs.lever.co/firma | Firma\nhttps://jobs.ashbyhq.com/firma | Firma\nhttps://apply.workable.com/firma | Firma"} value={Array.isArray(t.panolar)?t.panolar.map((r:string[])=>r.join(" | ")).join("\n"):t.panolar||""} onChange={e=>setT({...t,panolar:e.target.value})}/></label><div className="row my-3">{check("LinkedIn & Indeed açık arama (JobSpy — hesapsız)",t,"jobspy",()=>setT({...t}))}{check("Remotive (uzaktan yazılım staj/junior)",t,"remotive",()=>setT({...t}))}{check("Üniversite için CSV takibi",t,"csv",()=>setT({...t}))}</div><div className="entry">{check("Apify yedek kaynak (LinkedIn / Kariyer.net — .env içinde APIFY_TOKEN gerektirir)",t,"apify",()=>setT({...t}))}<label className="mt-3">Apify aktör kimlikleri (isteğe bağlı yedek · her satıra bir aktör)<textarea rows={2} placeholder="ornek-sahip~kariyer-net-scraper" value={Array.isArray(t.apify_aktorler)?t.apify_aktorler.join("\n"):t.apify_aktorler||""} onChange={e=>setT({...t,apify_aktorler:e.target.value})}/></label></div></section>:<>
 <section><h2>CV’den taslak çıkar</h2><p>{noProvider?"CV’den otomatik taslak çıkarmak için önce Ajanlar ve ayarlar ekranından bir sağlayıcı bağlayıp seçin.":"PDF, DOCX veya TXT dosyanızı ve açık GitHub depolarınızı kullanın."}</p>
 <div className="fields"><label>Kaynak CV<input type="file" accept=".pdf,.docx,.txt" onChange={e=>upload(e.target.files?.[0])}/></label><label>GitHub kullanıcı adı<input value={gh} onChange={e=>git(e.target.value)}/></label></div>
 <button disabled={busy||(!file&&!gh)} onClick={()=>run(extract)}><FileUp size={16}/>Taslak çıkar</button></section>
 <section><div className="row spread"><h2>Kişisel bilgiler</h2><span className="badge">{v?"Onay bekliyor":p.durum==="onayli"?"Onaylı sürüm "+p.profil_surumu:"Taslak"}</span></div>
 {fields("ad_soyad eposta telefon sehir ulke",k)}{fields("github linkedin web",k.baglantilar??={})}</section>
 {Object.entries(sections).map(([key,[label,prefix,keys]])=><section key={key}><div className="row spread"><h2>{label} · {p[key]?.length||0}</h2>
 <button onClick={()=>{(p[key]??=[]).push({id:prefix+"-"+Array.from(crypto.getRandomValues(new Uint32Array(3))).join("-")});change()}}><Plus size={16}/>{label} ekle</button></div>
 {(p[key]||[]).map((x:Data,i:number)=><div key={x.id} className="entry">{fields(keys,x,key)}
 {key==="egitim"&&check("Beklenen mezuniyet",x,"bitis_beklenen",change)}
 {key==="projeler"&&<div className="row my-3">Teknolojiler {(p.beceriler||[]).map((b:Data)=><label className="row" key={b.id}><input type="checkbox" checked={x.teknolojiler?.includes(b.id)||false} onChange={e=>{x.teknolojiler=e.target.checked?[...x.teknolojiler||[],b.id]:x.teknolojiler.filter((z:string)=>z!==b.id);change()}}/>{b.ad}</label>)}</div>}
 {["projeler","deneyim"].includes(key)&&<label>Maddeler · Her satıra bir madde<textarea rows={3} value={x.maddeler?.map((m:Data)=>m.metin).join("\n")||""} onChange={e=>{x.maddeler=e.target.value.split("\n").map((metin,j)=>({id:x.id+"-m"+(j+1),metin}));change()}}/></label>}
 <button className="danger mt-3" onClick={()=>{p[key].splice(i,1);change()}}>Kaydı kaldır</button></div>)}</section>)}</>}
 <div className="bar">{notice}<div className="row spread"><button className="primary" disabled={!ready||busy} onClick={()=>run(save,"Kaydedildi.")}><Save size={16}/>{pref?"Tercihleri kaydet":"Taslağı kaydet"}</button>
 {!pref&&<button disabled={!v||busy} onClick={()=>run(async()=>{await api("profil/onayla",{taslak_surumu:v});await refresh()},"Profil onaylandı.")}><Check size={17}/>Profili onayla</button>}</div></div></>
}
