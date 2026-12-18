"use client"
import {useEffect,useRef,useState} from "react"
import Link from "next/link"
import {Plus,Save,Check,MessagesSquare,ArrowRight,FileDown,Camera,Trash2,UserRound} from "lucide-react"
import {Title,Data,api,Select,HelpTip,useAction} from "../ui"

const sections:Record<string,[string,string,string]>={
 egitim:["Eğitim","egt","kurum bolum derece baslangic bitis not_ortalamasi sehir"],
 deneyim:["Deneyim","dny","kurum unvan tur baslangic bitis sehir"],
 projeler:["Projeler","prj","ad tur aciklama github baslangic bitis tamamlanma"],
 beceriler:["Beceriler","bcr","ad kategori"],
 diller:["Diller","dil","dil seviye belge"],
 sertifikalar:["Sertifikalar","srt","ad kurum tarih url"]
}

const names:Data={
 ad_soyad:"Ad soyad",eposta:"E-posta",telefon:"Telefon",sehir:"Şehir",ulke:"Ülke",
 linkedin:"LinkedIn",github:"GitHub URL",web:"Portföy / web",
 kurum:"Kurum",bolum:"Bölüm",derece:"Derece",baslangic:"Başlangıç",bitis:"Bitiş",
 not_ortalamasi:"Not ortalaması",unvan:"Unvan",tur:"Tür",ad:"Ad",aciklama:"Açıklama",
 tamamlanma:"Durum",kategori:"Kategori",dil:"Dil",seviye:"Seviye",belge:"Belge / sınav",
 tarih:"Tarih",url:"Doğrulama bağlantısı",
 vatandaslik:"Vatandaşlık ve çalışma izni",pozisyon:"Pozisyon türü",is_gunu:"İş günü",
 sehirler:"Şehirler",roller:"Hedef roller",istenmeyen:"İstenmeyen alanlar",
 firmalar:"Hariç firmalar",sektorler:"Hariç sektörler",cv_dili:"CV dili",sablon:"CV şablonu"
}

const tips:Data={
 ad_soyad:"CV başlığında görünecek adın ve soyadın. İsteğe bağlıdır.",
 eposta:"İletişim için e-posta adresin. İsteğe bağlıdır.",
 telefon:"CV’de görünmesini istediğin telefon numaran.",
 sehir:"Yaşadığın şehir (ör. İstanbul, Ankara).",
 ulke:"Yaşadığın ülke (ör. Türkiye).",
 github:"Açık GitHub profil bağlantın (https://github.com/...).",
 linkedin:"LinkedIn profil bağlantın (https://linkedin.com/in/...).",
 web:"Kişisel site veya portföy bağlantın.",
 kurum:"Üniversite, şirket veya kurumu yaz.",
 bolum:"Okuduğun veya mezun olduğun bölüm adı.",
 derece:"Eğitim düzeyi (ön lisans, lisans, yüksek lisans, doktora).",
 baslangic:"Başlangıç tarihi (profilde ör. 2023-09; tercihlerde takvimden seç).",
 bitis:"Bitiş tarihi. Devam ediyorsa boş bırakabilirsin.",
 not_ortalamasi:"İsteğe bağlı GNO / ortalama (ör. 3.45 / 4.00).",
 unvan:"Çalıştığın pozisyon veya unvan (ör. Backend Stajyeri).",
 tur:"Deneyim veya projenin türü.",
 ad:"Proje, beceri veya sertifika adı.",
 aciklama:"Projenin ne yaptığını anlatan kısa açıklama.",
 tamamlanma:"Projenin güncel aşaması.",
 kategori:"Becerinin CV’de hangi başlık altında gruplanacağı.",
 dil:"Bildiğin yabancı veya ana dil (ör. İngilizce, Türkçe).",
 seviye:"Dil seviyesi (ör. B2, İleri, Ana dil).",
 belge:"Varsa sınav veya sertifika puanı (ör. IELTS 7.0).",
 tarih:"Sertifikanın alındığı tarih (ör. 2025-06).",
 url:"Sertifika doğrulama bağlantısı (https://...).",
 vatandaslik:"Yabancı öğrenci kısıtı olan ilanları doğru süzmek için kullanılır. Boş bırakılabilir.",
 pozisyon:"Hangi tür ilanların aranacağını belirler (yaz stajı, uzun dönem staj veya yeni mezun).",
 is_gunu:"Zorunlu stajın varsa toplam iş günü sayısı (ör. 20 veya 30).",
 sehirler:"Öncelikli görmek istediğin şehirleri virgülle yaz (ör. Ankara, İstanbul). Boşsa tüm şehirler gelir.",
 calisma:"Tercih ettiğin çalışma biçimlerini işaretle. Uzaktan seçiliyse Remotive ilanları da dahil edilir.",
 roller:"Aramak istediğin alan ve teknolojileri virgülle yaz (ör. Python, Backend, Yapay Zeka).",
 istenmeyen:"Başlığında bu kelimeler geçen ilanlar otomatik elenir (ör. satış, çağrı merkezi).",
 firmalar:"Listeye almak istemediğin şirket adlarını virgülle yaz; arama sırasında dışarıda bırakılır.",
 sektorler:"Başvurmak istemediğin sektörleri virgülle yaz; uygun ilan filtresinden çıkarılır.",
 cv_dili:"Üretilecek CV’nin dili. 'İlana göre' seçilirse ilan başlığına göre Türkçe veya İngilizce hazırlanır.",
 sablon:"PDF çıktısı için kullanılacak LaTeX CV tasarımı (Sade veya Modern CV).",
 panolar:"Takip etmek istediğin şirketlerin Lever, Greenhouse, Ashby veya Workable kariyer sayfaları. Her satıra: URL | Firma.",
 jobspy:"Hesap veya çerez gerektirmeden LinkedIn ve Indeed açık ilanlarında arama yapar.",
 remotive:"Uzaktan çalışmaya uygun uluslararası yazılım staj ve junior ilanlarını tarar.",
 apify:"İsteğe bağlı yedek kaynak. Kullanmak için sunucu .env dosyasında APIFY_TOKEN tanımlı olmalıdır.",
 apify_aktorler:"Apify kullanıyorsan çalıştırılacak aktör kimliklerini her satıra bir tane olacak şekilde yaz."
}

const options:Data={
 derece:"onlisans lisans yuksek_lisans doktora",
 deneyim:"staj tam_zamanli yari_zamanli gonullu serbest",
 projeler:"kisisel ekip ders staj",
 tamamlanma:"fikir gelistiriliyor calisiyor tamamlandi",
 kategori:"programlama_dili cerceve veritabani arac diger",
 vatandaslik:"belirtilmedi tc_vatandasi yabanci_ogrenci calisma_izni_var",
 pozisyon:"yaz_staji uzun_donem yeni_mezun",
 cv_dili:"turkce ingilizce ilana_gore_otomatik",
 sablon:"sade moderncv"
}

function clean(x:any):any{
 if(Array.isArray(x))return x.map(clean)
 if(x&&typeof x==="object")return Object.fromEntries(Object.entries(x).filter(([k,v])=>v!==""&&v!==undefined&&k!=="dogrulandi").map(([k,v])=>[k,clean(v)]))
 return x
}

export default function Page(){
 const [pref,tab]=useState(false),[p,set]=useState<Data>({kisisel:{}}),[t,setT]=useState<Data>({}),[v,version]=useState(0),[approved,setApproved]=useState(false),[hasPhoto,setHasPhoto]=useState(false),[photoTick,setPhotoTick]=useState(0),[ready,load]=useState(false)
 const photoRef=useRef<HTMLInputElement>(null)
 const {run,busy,notice}=useAction()

 async function refresh(){
  const [r,a]=await Promise.all([api("profil"),api("tercihler")])
  set(r.taslak||r.profil||{kisisel:{}})
  version(r.taslak?.taslak_surumu||0)
  setApproved(r.profil?.durum==="onayli")
  setHasPhoto(!!r.fotograf)
  setPhotoTick(Date.now())
  setT(a||{})
  load(true)
 }

 async function uploadPhoto(file?:File){
  if(!file)return
  if(file.size>10*1024*1024) throw Error("Fotoğraf en fazla 10 MB olabilir.")
  const veri=await new Promise<string>((yes,no)=>{const r=new FileReader();r.onload=()=>yes(String(r.result).split(",")[1]||"");r.onerror=no;r.readAsDataURL(file)})
  await api("profil/fotograf",{ad:file.name,veri})
  setHasPhoto(true);setPhotoTick(Date.now())
 }

 async function removePhoto(){
  await api("profil/fotograf-sil",{})
  setHasPhoto(false)
 }

 async function togglePhotoInCv(val:boolean){
  const next={...clean(t),fotograf_goster:val}
  delete next.diger_sehirler;delete next.asistan;delete next.csv
  setT(await api("tercihler",next))
 }
 useEffect(()=>{run(refresh)},[])

 function change(){set({...p,durum:"taslak"});version(0)}

 function fields(keys:string,x:Data,section=""){
  return <div className="fields">{keys.split(" ").map(k=>{
   const name=names[k]||k[0].toUpperCase()+k.slice(1)
   const opt=options[k==="tur"?section:k]
   const tip=tips[k]
   function update(val:any){x[k]=val;if(section==="pref")setT({...t});else change()}
   const kind=section==="pref"&&["baslangic","bitis"].includes(k)?"date":k==="is_gunu"?"number":k==="eposta"?"email":"text"
   return opt
    ?<Select key={k} name={name} tip={tip} options={opt.split(" ")} value={x[k]} set={update}/>
    :<label key={k}><span className="field-label">{name}<HelpTip tip={tip}/></span><input type={kind} value={Array.isArray(x[k])?x[k].join(", "):x[k]??""} onChange={e=>update(e.target.value)}/></label>
  })}</div>
 }

 function check(label:string,x:Data,key:string,onChange:()=>void,tip?:string){
  return <label className="row check-row"><input type="checkbox" checked={!!x[key]} onChange={e=>{x[key]=e.target.checked;onChange()}}/><span>{label}</span><HelpTip tip={tip}/></label>
 }

 async function save(){
  if(pref){
   const x=clean(t)
   delete x.diger_sehirler;delete x.asistan;delete x.csv
   if(x.baslangic&&x.bitis&&x.bitis<x.baslangic) throw Error("Bitiş tarihi başlangıçtan önce olamaz.")
   if(typeof x.lever==="string") x.lever=x.lever.split("\n").filter(Boolean).map((r:string)=>r.split("|").map(w=>w.trim()))
   if(typeof x.panolar==="string") x.panolar=x.panolar.split("\n").filter(Boolean).map((r:string)=>r.split("|").map(w=>w.trim()))
   if(typeof x.apify_aktorler==="string") x.apify_aktorler=x.apify_aktorler.split("\n").map((w:string)=>w.trim()).filter(Boolean)
   for(const key of ["sehirler","roller","istenmeyen","firmalar","sektorler"]){
    if(x[key]!==undefined&&!Array.isArray(x[key])) x[key]=String(x[key]).split(",").map((w:string)=>w.trim()).filter(Boolean)
    if(Array.isArray(x[key])&&!x[key].length) delete x[key]
   }
   if(x.calisma&&!x.calisma.length) delete x.calisma
   if(x.is_gunu!==undefined&&x.is_gunu!=="") x.is_gunu=Number(x.is_gunu)
   setT(await api("tercihler",x))
  }else{
   const x:Data={kisisel:p.kisisel||{}}
   for(const k of Object.keys(sections)) x[k]=(p[k]||[]).map((r:Data)=>r.maddeler?{...r,maddeler:r.maddeler.filter((m:Data)=>m.metin?.trim())}:r)
   const r=await api("profil/taslak",clean(x))
   set(r.taslak||r.profil||{kisisel:{}})
   version(r.taslak?.taslak_surumu||0)
  }
 }

 const k=p.kisisel||{}
 const emptySections=Object.entries(sections).filter(([key])=>!(p[key]||[]).length).map(([,[label]])=>label)

 return <><Title title="Aday profili" sub="Tüm alanlar isteğe bağlıdır. Bilgilerini buradan elle düzenleyebilir veya Şef’e dosya/mesaj vererek otomatik doldurtabilirsin."/>
 <div className="tabs">{["Profilim","Arama tercihleri ve kurallarım"].map((s,i)=><button key={s} className={+pref===i?"active":""} onClick={()=>tab(!!i)}>{s}</button>)}</div>
 {!ready?<p>Profil yükleniyor…</p>:pref?<>
  <section>
   <h2>Arama ölçütleri</h2>
   <p>Tüm kutular isteğe bağlıdır; boş bıraktığın ölçütler varsayılan davranışla çalışır. Birden fazla değer için virgül kullan.</p>
   {fields("vatandaslik pozisyon baslangic bitis is_gunu sehirler roller istenmeyen",t,"pref")}
   <div className="mt-4">
    <span className="field-label">Çalışma şekli<HelpTip tip={tips.calisma}/></span>
    <div className="row my-3">{["uzaktan","hibrit","ofis"].map((a,i)=><label className="row check-row" key={a}><input type="checkbox" checked={t.calisma?.includes(a)||false} onChange={e=>setT({...t,calisma:e.target.checked?[...(t.calisma||[]),a]:(t.calisma||[]).filter((b:string)=>b!==a)})}/><span>{["Uzaktan","Hibrit","Ofis"][i]}</span></label>)}</div>
   </div>
  </section>
  <section>
   <h2>Hariç tutma ve CV ayarı</h2>
   {fields("firmalar sektorler cv_dili sablon",t,"pref")}
   <div className="mt-3">
    <label className="row check-row">
     <input type="checkbox" checked={t.fotograf_goster!==false} onChange={e=>setT({...t,fotograf_goster:e.target.checked})}/>
     <span>CV PDF’inde profil fotoğrafını göster</span>
     <HelpTip tip="Kapalıysa yüklü fotoğrafın olsa bile CV’ler fotoğrafsız (ATS dostu) üretilir."/>
    </label>
   </div>
  </section>
  <section>
   <h2>İlan kaynakları</h2>
   <p>Hangi platformlardan ilan taranacağını seçebilirsin.</p>
   <div className="row my-4">
    {check("LinkedIn & Indeed açık arama (JobSpy — hesapsız)",t,"jobspy",()=>setT({...t}),tips.jobspy)}
    {check("Remotive (uzaktan yazılım staj/junior)",t,"remotive",()=>setT({...t}),tips.remotive)}
   </div>
   <label className="mb-4">
    <span className="field-label">Şirket kariyer panoları (Lever · Greenhouse · Ashby · Workable)<HelpTip tip={tips.panolar}/></span>
    <textarea rows={4} placeholder={"https://boards.greenhouse.io/firma | Firma\nhttps://jobs.lever.co/firma | Firma\nhttps://jobs.ashbyhq.com/firma | Firma\nhttps://apply.workable.com/firma | Firma"} value={Array.isArray(t.panolar)?t.panolar.map((r:string[])=>r.join(" | ")).join("\n"):t.panolar||""} onChange={e=>setT({...t,panolar:e.target.value})}/>
   </label>
   <div className="entry">
    {check("Apify yedek kaynak (LinkedIn / Kariyer.net — .env içinde APIFY_TOKEN gerektirir)",t,"apify",()=>setT({...t}),tips.apify)}
    <label className="mt-3">
     <span className="field-label">Apify aktör kimlikleri (isteğe bağlı yedek)<HelpTip tip={tips.apify_aktorler}/></span>
     <textarea rows={2} placeholder="ornek-sahip~kariyer-net-scraper" value={Array.isArray(t.apify_aktorler)?t.apify_aktorler.join("\n"):t.apify_aktorler||""} onChange={e=>setT({...t,apify_aktorler:e.target.value})}/>
    </label>
   </div>
  </section>
 </>:<>
  <section className="callout-row">
   <div>
    <div className="row">
     <h2>Şef ile otomatik doldur</h2>
     <span className="badge">{v?"Taslak onay bekliyor":p.durum==="onayli"?"Onaylı sürüm "+p.profil_surumu:"Taslak"}</span>
    </div>
    <p className="mt-1">CV, transkript, sertifika veya proje notlarını Şef’e yükle ya da sohbetle anlat; Şef eşleşen alanları taslağa otomatik doldursun. {emptySections.length?`Henüz boş (isteğe bağlı) bölümler: ${emptySections.join(", ")}.`:"Tüm bölümlerde en az bir kayıt var."}</p>
   </div>
   <Link href="/sohbet" className="button primary"><MessagesSquare size={16}/>Şefle sohbete git<ArrowRight size={15}/></Link>
  </section>

  <section>
   <div className="row spread"><h2>Kişisel bilgiler</h2><small>İsteğe bağlı</small></div>
   <div className="photo-bar">
    <div className="photo-box">
     {hasPhoto?<img src={"/api/profil/fotograf?t="+photoTick} alt="Profil fotoğrafı"/>:<UserRound size={28}/>}
    </div>
    <div className="photo-meta">
     <span className="field-label">Profil fotoğrafı<HelpTip tip="İsteğe bağlıdır (JPG, PNG, WebP · maks. 10 MB). Aşağıdaki kutudan CV PDF’inde görünüp görünmeyeceğini açıp kapatabilirsin."/></span>
     <div className="row mt-2">
      <input ref={photoRef} type="file" accept=".jpg,.jpeg,.png,.webp" hidden onChange={e=>{const f=e.target.files?.[0];e.target.value="";if(f)run(()=>uploadPhoto(f),"Profil fotoğrafı kaydedildi.")}}/>
      <button type="button" disabled={busy} onClick={()=>photoRef.current?.click()}><Camera size={15}/>{hasPhoto?"Fotoğrafı değiştir":"Fotoğraf yükle"}</button>
      {hasPhoto&&<button type="button" className="danger" disabled={busy} onClick={()=>run(removePhoto,"Fotoğraf kaldırıldı.")}><Trash2 size={15}/>Kaldır</button>}
     </div>
     {hasPhoto&&<label className="row check-row mt-2">
      <input type="checkbox" disabled={busy} checked={t.fotograf_goster!==false} onChange={e=>run(()=>togglePhotoInCv(e.target.checked),e.target.checked?"CV’de fotoğraf gösterilecek.":"CV’ler fotoğrafsız hazırlanacak.")}/>
      <span>CV PDF’inde fotoğrafı göster</span>
     </label>}
    </div>
   </div>
   {fields("ad_soyad eposta telefon sehir ulke",k)}
   {fields("github linkedin web",k.baglantilar??={})}
  </section>

  {Object.entries(sections).map(([key,[label,prefix,keys]])=><section key={key}>
   <div className="row spread">
    <h2>{label} · {p[key]?.length||0}</h2>
    <button onClick={()=>{(p[key]??=[]).push({id:prefix+"-"+Array.from(crypto.getRandomValues(new Uint32Array(3))).join("-")});change()}}><Plus size={16}/>{label} ekle</button>
   </div>
   {!(p[key]||[]).length&&<p className="mt-2">Henüz kayıt yok (isteğe bağlı).</p>}
   {(p[key]||[]).map((x:Data,i:number)=><div key={x.id} className="entry">
    {fields(keys,x,key)}
    {key==="egitim"&&check("Beklenen mezuniyet",x,"bitis_beklenen",change,"Bitiş tarihi henüz gelmediyse işaretle.")}
    {key==="projeler"&&(p.beceriler||[]).length>0&&<div className="row my-3"><span className="field-label">Teknolojiler</span>{(p.beceriler||[]).filter((b:Data)=>b.ad).map((b:Data)=><label className="row check-row" key={b.id}><input type="checkbox" checked={x.teknolojiler?.includes(b.id)||false} onChange={e=>{x.teknolojiler=e.target.checked?[...(x.teknolojiler||[]),b.id]:(x.teknolojiler||[]).filter((z:string)=>z!==b.id);change()}}/><span>{b.ad}</span></label>)}</div>}
    {["projeler","deneyim"].includes(key)&&<label><span className="field-label">Maddeler · Her satıra bir madde<HelpTip tip="CV’de madde işareti olarak yer alacak başarı ve sorumluluklar."/></span><textarea rows={3} value={x.maddeler?.map((m:Data)=>m.metin).join("\n")||""} onChange={e=>{x.maddeler=e.target.value.split("\n").map((metin,j)=>({id:x.id+"-m"+(j+1),metin}));change()}}/></label>}
    <button className="danger mt-3" onClick={()=>{p[key].splice(i,1);change()}}>Kaydı kaldır</button>
   </div>)}
  </section>)}
 </>}
 <div className="bar">{notice}<div className="row spread">
  <button className="primary" disabled={!ready||busy} onClick={()=>run(save,"Kaydedildi.")}><Save size={16}/>{pref?"Tercihleri kaydet":"Taslağı kaydet"}</button>
  {!pref&&<div className="row">
   {approved&&<a className="button" target="_blank" rel="noreferrer" href="/api/profil/cv" title="İlana bağlı olmadan tüm onaylı profilinden genel CV PDF’i indir"><FileDown size={16}/>Genel CV (PDF)</a>}
   <button disabled={!v||busy} onClick={()=>run(async()=>{await api("profil/onayla",{taslak_surumu:v});await refresh()},"Profil onaylandı.")}><Check size={17}/>Profili onayla</button>
  </div>}
 </div></div></>
}
