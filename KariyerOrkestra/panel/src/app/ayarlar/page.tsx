"use client"
import {useEffect,useState} from "react"
import {RefreshCw} from "lucide-react"
import {api,Data,Title,useAction} from "../ui"
const roles:Data={sef:"Şef","profil-github":"Profil ve GitHub","ilan-arastirici":"İlan araştırıcı","uygunluk-denetcisi":"Uygunluk denetçisi","cv-basvuru-yazari":"CV ve başvuru yazarı","basvuru-analizcisi":"Başvuru analizcisi"}
export default function Page(){
 const [list,set]=useState<Data[]>([]),[a,update]=useState<Data>(),[login,show]=useState(""),[prompt,text]=useState(""),[code,enter]=useState("")
 const {run,busy,notice}=useAction()
 async function refresh(){const [d,s]=await Promise.all([api("saglayicilar"),api("ayarlar")]);set(d);update(s)}
 useEffect(()=>{run(refresh)},[])
 useEffect(()=>{if(!login)return
 const t=setInterval(async()=>{const r=await api("saglayicilar/"+login+"/giris")
 if(!r.aktif){show("");text("");run(refresh)}else text(r.istem)},1800)
 return ()=>clearInterval(t)},[login])
 async function connect(id:string){await api("saglayicilar/"+id+"/giris",{kod:code});enter("");show(id)}
 function pick(key:string){
  if(!a)return null
  const v=key?a.roller[key]:a.varsayilan
  const d=list.find(i=>i.id===v?.saglayici)
  const m=d?.modeller.find((x:Data)=>x.id===v.model)
  function change(s:Data|null){if(key)update({...a!,roller:{...a!.roller,[key]:s}});else update({...a!,varsayilan:s})}
  return <div className="fields entry" key={key}><label>{roles[key]||"Varsayılan sağlayıcı"}
  <select value={v?.saglayici||""} onChange={e=>{const p=list.find(x=>x.id===e.target.value),m=p?.modeller[0];change(p?{saglayici:p.id,model:m?.id||"default",efor:m?.varsayilan_efor||null}:null)}}>
  {key&&<option value="">Varsayılanı kullan</option>}{list.map(x=><option key={x.id} disabled={!x.bagli} value={x.id}>{x.ad}</option>)}</select></label>
  {d?.yetenekler.model_listesi?<label>Model<select value={v.model} onChange={e=>change({...v,model:e.target.value,efor:null})}>{d.modeller.map((m:Data)=><option key={m.id} value={m.id}>{m.ad}</option>)}</select></label>:d?.id==="claude"?<label>Model adı<input value={v.model} onChange={e=>change({...v,model:e.target.value})}/></label>:null}
  {!!m?.eforlar.length&&<label>Düşünme seviyesi<select value={v.efor||""} onChange={e=>change({...v,efor:e.target.value||null})}><option value="">Otomatik</option>{m.eforlar.map((x:string)=><option key={x}>{x}</option>)}</select></label>}</div>
 }
 return <><Title title="Ajanlar ve ayarlar" sub="Hesap bağlantılarını ve her uzmanın kullanacağı modeli yönetin."/>
 <button disabled={busy} onClick={()=>run(refresh)}><RefreshCw size={15}/>Bağlantıları yenile</button>
 <div className="fields">{list.map(x=><section className="!m-0 flex flex-col gap-3" key={x.id}>
 <h2>{x.ad}</h2><span className="badge self-start">{!x.kurulu?"Kurulu değil":x.bagli?"Bağlı":"Bağlı değil"}</span>
 <p>{x.hesap} {x.plan}</p>
 {x.kotalar.map((k:Data,i:number)=><div key={i}>{k.grup} · {k.pencere} · %{k.kalan_yuzde} kaldı<progress className="w-full accent-emerald-700" max={100} value={k.kalan_yuzde}/>{k.yenilenme&&<p>{new Date(k.yenilenme).toLocaleString("tr")}</p>}</div>)}
 {!x.kotalar.length&&<p>{x.id==="sahte"?"Örnek veri kullanır, token harcamaz.":"Kota bilgisi mevcut değil."}</p>}
 {x.yetenekler.giris_turu!=="yok"&&<button className="mt-auto" disabled={busy||!!login} onClick={()=>run(()=>connect(x.id))}>{x.bagli?"Hesap değiştir":"Bağlan"}</button>}</section>)}</div>
 {login&&<section><h2>Sağlayıcı girişi</h2><p className="whitespace-pre-line">{prompt||"Giriş bağlantısı hazırlanıyor…"}</p><label>Sağlayıcı isterse doğrulama kodu<input type="password" value={code} onChange={e=>enter(e.target.value)}/></label><button onClick={()=>run(()=>connect(login))}>Doğrula</button></section>}
 {a?<section><h2>Rol bazlı model seçimi</h2>{pick("")}{Object.keys(roles).map(pick)}
 <label className="row"><input type="checkbox" checked={a.zamanlama} onChange={e=>update({...a,zamanlama:e.target.checked})}/>n8n zamanlamasına izin ver</label><p>Günlük çalışma için n8n takvim akışının da etkin olması gerekir.</p>
 <button className="primary mt-4" disabled={busy} onClick={()=>run(()=>api("ayarlar",a),"Ayarlar kaydedildi.")}>Ayarları kaydet</button></section>:<p>Sağlayıcılar sorgulanıyor…</p>}{notice}</>
}
