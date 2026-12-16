"""Sadece boş kabul birimlerinde çalışır."""
import base64
import os
from pathlib import Path
import httpx
from sozlesme.dogrula import main, ROOT

c=httpx.Client(base_url="http://127.0.0.1:8080",trust_env=False,timeout=120)
def api(url, data=None):
    r=c.get(url) if data is None else c.post(url,json=data)
    r.raise_for_status()
    return r.json()

def calis(tur,**data):
    id=api("/calistir",dict(tur=tur,**data))["id"]
    path="/calistirmalar/"+id
    olay=c.get(path+"/olaylar")
    assert "bitis" in olay.text and api(path)["durum"]=="tamamlandi",olay.text
    print(tur, id, "OK")

if __name__=="__main__":
    if os.getenv("IZOLE_KABUL")!="1" or api("/profil")["profil"] or api("/onay"):
        raise SystemExit("Boş kabul ortamı gerekli")
    a=api("/ayarlar")
    assert a["varsayilan"]["saglayici"]=="sahte" and not a["roller"].get("sef")
    calis("profil-cikar",dosya=dict(ad="sentetik.txt",veri=base64.b64encode(b"Python").decode()))
    p=api("/profil")
    assert not p["profil"]
    api("/profil/onayla",dict(taslak_surumu=p["taslak"]["taslak_surumu"]))
    ilan=dict(baslik="Software Intern",konum="Ankara",firma="=Deneme",url="https://example.org/1",
              metin="International students are eligible.")
    calis("tek-ilan-hazirla",ilan=ilan)
    calis("kesif-ve-hazirlama",ilanlar=[dict(ilan,url="https://example.org/2")],dreamwork=False)
    for job in api("/calistirmalar"):
        if job["tur"] in ("kesif-ve-hazirlama","tek-ilan-hazirla") and job["durum"]=="tamamlandi":
            events = c.get("/calistirmalar/"+job["id"]+"/olaylar").text
            assert "ilan-kesfi tamamlandı" in events and "paket-hazirlama tamamlandı" in events
    rows=api("/onay")
    assert len(rows)==2 and all(x["durum"]=="bekliyor" for x in rows)
    id=rows[0]["id"]
    assert c.get("/pdf/"+id).content.startswith(b"%PDF")
    assert c.post("/onay/"+id,json={"durum":"basvuruldu"}).status_code==422
    api("/onay/"+id,dict(durum="hazir"))
    api("/onay/"+id,dict(durum="gorusme"))
    api("/onay/"+rows[1]["id"],dict(durum="reddedildi",**{"not":"Deneme notu"}))
    assert b"'=Deneme" in c.post("/csv",json={"ids":[id]}).content
    calis("analiz")
    assert api("/analiz")[0]["donus"]==1
    s="/sohbetler/"+api("/sohbetler",{})["id"]
    for msg in ["Ankara öncelikli olsun","yeni ajan ekle"]:
        api(s+"/mesajlar",{"metin":msg})
    assert len(api(s))==4 and api("/tercihler")["sehirler"]==["Ankara"]
    assert "yeni ajan" in Path("/veri/hafiza/ekip-talepleri.md").read_text()
    print("sohbet OK")
    main(["/veri"])
