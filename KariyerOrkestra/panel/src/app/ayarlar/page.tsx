"use client"
import {useEffect,useState} from "react"
import {RefreshCw} from "lucide-react"
import {api,Data,Title,HelpTip,useAction} from "../ui"

const roles:Data={
 sef:"Şef",
 "profil-github":"Profil ve GitHub",
 "ilan-arastirici":"İlan araştırıcı",
 "uygunluk-denetcisi":"Uygunluk denetçisi",
 "cv-basvuru-yazari":"CV ve başvuru yazarı",
 "basvuru-analizcisi":"Başvuru analizcisi"
}

const recs:Record<string,[string,string]>={
 "":["Dengeli model · medium efor","Özel atama yapılmayan uzmanlar bu ayarı kullanır; günlük işlerde hız ve kota dengesi sağlar."],
 sef:["Güçlü model · medium–high efor","Sohbet, belge/CV ayrıştırma ve ekip yönlendirmesi yaptığı için orta-yüksek düşünme seviyesi daha tutarlı sonuç verir."],
 "profil-github":["Hızlı/dengeli model · low–medium efor","Yapılandırılmış bilgi çıkarma işi olduğu için düşük-orta efor kotayı yormadan temiz çalışır."],
 "ilan-arastirici":["Hızlı model · low efor","Birden çok ilanı süzdüğü için hızlı model ve düşük efor abonelik kotasını ciddi şekilde korur."],
 "uygunluk-denetcisi":["Dikkatli model · medium efor","İlan metnindeki koşul ve kanıt alıntılarını kaçırmamak için orta efor önerilir."],
 "cv-basvuru-yazari":["Yazım gücü yüksek model · medium–high efor","İlana özel kayıt seçimi ve başvuru metni kalitesi doğrudan dönüş oranını etkiler."],
 "basvuru-analizcisi":["Dengeli model · medium efor","Dönemlik analiz ve öneri üretir; sık çalışmadığı için orta efor yeterlidir."]
}

function renderPrompt(src:string){
 const parts=src.split(/(https?:\/\/[^\s]+)/g)
 return parts.map((p,i)=>/^https?:\/\//.test(p)?<a key={i} href={p} target="_blank" rel="noreferrer" className="link break-all">{p}</a>:<span key={i}>{p}</span>)
}

export default function Page(){
 const [list,set]=useState<Data[]>([]),[a,update]=useState<Data>(),[login,show]=useState(""),[prompt,text]=useState(""),[code,enter]=useState("")
 const {run,busy,notice}=useAction()
 async function refresh(){const [d,s]=await Promise.all([api("saglayicilar"),api("ayarlar")]);set(d);update(s)}
 useEffect(()=>{run(refresh)},[])
 useEffect(()=>{if(!login)return
 const t=setInterval(async()=>{const r=await api("saglayicilar/"+login+"/giris")
 if(!r.aktif){show("");text("");run(refresh)}else text(r.istem)},1800)
 return ()=>clearInterval(t)},[login])

 async function connect(id:string,opts:Data={}){await api("saglayicilar/"+id+"/giris",{kod:code,...opts});enter("");if(opts.iptal){show("");text("");await refresh()}else show(id)}

 function pick(key:string){
  if(!a)return null
  const v=key?a.roller[key]:a.varsayilan
  const d=list.find(i=>i.id===v?.saglayici)
  const m=d?.modeller.find((x:Data)=>x.id===v?.model)
  const [recText,recTip]=recs[key]||["",""]
  function change(s:Data|null){if(key)update({...a!,roller:{...a!.roller,[key]:s}});else update({...a!,varsayilan:s})}
  return <div className="entry" key={key}>
   <div className="row spread mb-2">
    <span className="field-label">{roles[key]||"Varsayılan sağlayıcı"}<HelpTip tip={recTip}/></span>
    {recText&&<span className="rec-pill">Öneri: {recText}</span>}
   </div>
   <div className="fields !my-2">
    <label>Sağlayıcı
     <select value={v?.saglayici||""} onChange={e=>{const p=list.find(x=>x.id===e.target.value),m=p?.modeller[0];change(p?{saglayici:p.id,model:m?.id||"default",efor:m?.varsayilan_efor||null}:null)}}>
      <option value="">{key?"Varsayılanı kullan":"Bağlı sağlayıcı seçin"}</option>
      {list.map(x=><option key={x.id} disabled={!x.bagli} value={x.id}>{x.ad}</option>)}
     </select>
    </label>
    {v&&d?.yetenekler.model_listesi?<label>Model<select value={v.model} onChange={e=>change({...v,model:e.target.value,efor:null})}>{d.modeller.map((m:Data)=><option key={m.id} value={m.id}>{m.ad}</option>)}</select></label>:v&&d?.id==="claude"?<label>Model adı<input value={v.model} onChange={e=>change({...v,model:e.target.value})}/></label>:null}
    {v&&!!m?.eforlar.length&&<label><span className="field-label">Düşünme seviyesi<HelpTip tip="Efor yükseldikçe kalite artar ama kota daha hızlı tükenir. Öneri etiketine bakarak kendi aboneliğine göre seçebilirsin."/></span><select value={v.efor||""} onChange={e=>change({...v,efor:e.target.value||null})}><option value="">Otomatik</option>{m.eforlar.map((x:string)=><option key={x}>{x}</option>)}</select></label>}
   </div>
  </div>
 }

 return <><Title title="Ajanlar ve ayarlar" sub="Gerçek abonelik bağlantılarınızı ve her uzmanın kullanacağı modeli yönetin."/>
 <button disabled={busy} onClick={()=>run(refresh)}><RefreshCw size={15}/>Bağlantıları yenile</button>
 <div className="fields">{list.map(x=><section className="!m-0 flex flex-col gap-3" key={x.id}>
 <h2>{x.ad}</h2><span className="badge self-start">{!x.kurulu?"Kurulu değil":x.bagli?"Bağlı":"Bağlı değil"}</span>
 <p>{x.hesap} {x.plan}</p>
 {x.kotalar.map((k:Data,i:number)=><div key={i}><span className="text-sm">{k.grup} · {k.pencere} · %{k.kalan_yuzde} kaldı</span><progress className="quota-bar" max={100} value={k.kalan_yuzde}/>{k.yenilenme&&<p className="text-xs">{new Date(k.yenilenme).toLocaleString("tr")}</p>}</div>)}
 {!x.kotalar.length&&<p>{x.bagli?"Bu sağlayıcı kota bilgisi döndürmüyor.":"Bağlandığında desteklenen kota ve modeller burada görünür."}</p>}
 {x.yetenekler.giris_turu!=="yok"&&<button className="mt-auto" disabled={busy||!!login} onClick={()=>run(()=>connect(x.id,{degistir:x.bagli}))}>{x.bagli?"Hesap değiştir":"Bağlan"}</button>}</section>)}</div>
 {login&&<section><h2>Sağlayıcı girişi</h2><p className="whitespace-pre-line">{prompt?renderPrompt(prompt):"Giriş bağlantısı hazırlanıyor…"}</p><label>Sağlayıcı isterse doğrulama kodu veya geri dönüş adresi<input type="password" value={code} onChange={e=>enter(e.target.value)}/></label><div className="row mt-3"><button className="primary" onClick={()=>run(()=>connect(login))}>Doğrula</button><button className="outlineBtn" onClick={()=>run(()=>connect(login,{iptal:true}))}>İptal</button></div></section>}
 {a?<section><h2>Rol bazlı model seçimi</h2><p>Her uzmanın yanında kotayı ve kaliteyi dengeleyen öneriler bulunur; son seçim tamamen kendi aboneliğine ve tercihine bağlıdır.</p>{pick("")}{Object.keys(roles).map(pick)}
 <label className="row check-row mt-4"><input type="checkbox" checked={a.zamanlama} onChange={e=>update({...a,zamanlama:e.target.checked})}/><span>n8n zamanlamasına izin ver</span></label><p className="mt-1">Günlük çalışma için n8n takvim akışının da etkin olması gerekir.</p>
 <button className="primary mt-4" disabled={busy} onClick={()=>run(()=>api("ayarlar",a),"Ayarlar kaydedildi.")}>Ayarları kaydet</button></section>:<p>Sağlayıcılar sorgulanıyor…</p>}{notice}</>
}
