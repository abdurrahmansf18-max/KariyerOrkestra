import asyncio
import json
import os
from datetime import date

import httpx
from jsonschema import ValidationError
from ortak import json_oku, SEMA
from saglayicilar import taban
from saglayicilar.yoneticisi import sec
from .hafiza import ROOT, H, ORNEK, RUN, ONAY, paket_ekle, yaz
from .kopru import cagir
from .olaylar import karar, olay, durum

CV = "http://cv-profil:8080"
ILAN = "http://ilan-servisi:8080"


async def http(url, data=None, raw=False):
    async with httpx.AsyncClient(timeout=100, trust_env=False) as c:
        r = await c.get(url) if data is None else await c.post(url, json=data)
        r.raise_for_status()
        return r.content if raw else r.json()


class Kusur(Exception):
    pass


class Motor:
    def __init__(self, id):
        self.id = id
        self.ayar = json_oku(ROOT/"ayarlar.json")
        self.t = json_oku(ROOT/"tercihler.json")
        self.tur = 1

    async def adim(self, ad, fn):
        denenen = set()
        while True:
            durum(self.id, "calisiyor", adim=ad)
            try:
                sonuc = await fn()
            except (Kusur, RuntimeError, ValueError, ValidationError, KeyError, TypeError, OSError,
                    httpx.HTTPError, asyncio.TimeoutError) as exc:
                eylem = "geri-gonder" if isinstance(exc, Kusur) else "yeniden-dene"
                neden = str(exc) if isinstance(exc, Kusur) else "Geçersiz çıktı veya geçici hizmet hatası"
                bitir = eylem in denenen or self.tur >= 3
                karar(self.id, ad, "dur" if bitir else eylem, neden, self.tur)
                if bitir:
                    raise
                denenen.add(eylem)
                self.tur += 1
                self.duzeltme = neden
            else:
                karar(self.id, ad, "devam", "Adım doğrulandı", self.tur)
                return sonuc

    async def ajan(self, rol, veri, kontrol):
        s = sec(self.ayar, rol)
        self.duzeltme = None

        async def gorev():
            olay(self.id, "adim", rol, rol=rol, saglayici=s["saglayici"], model=s["model"])
            x = await taban.calistir(rol, s, dict(veri, duzeltme=self.duzeltme))
            if not isinstance(x, dict):
                raise ValueError()
            return kontrol(x)
        return await self.adim(rol, gorev)

    async def arac(self, ad, url, data=None):
        return await self.adim(ad, lambda: http(url, data))

    async def paket(self, i, row, p):
        a, n = row["ilan"], row["uygunluk"]
        SEMA["ilan"].validate(a)
        SEMA["uygunluk-notu"].validate(n)
        def kanit(x):
            if (x["kosul"]!=n["kosul"] or x["kanit"]!=n["kanit"] or x["kanit"] not in a["metin"]
                    or (x["kosul"]!="teyit" and not x["kanit"])):
                raise Kusur("İlanın kanıtıyla uyumsuz koşul")
            SEMA["uygunluk-notu"].validate(dict(n, gerekce=x["gerekce"]))
            return dict(n, gerekce=x["gerekce"])
        notu = await self.ajan("uygunluk-denetcisi", dict(ilan=a, uygunluk=n, tercihler=self.t), kanit)
        if self.t.get("vatandaslik")=="yabanci_ogrenci" and notu["kosul"]=="kisit":
            karar(self.id, "uygunluk", "dur", "Kanıtlı kısıt nedeniyle ilan elendi", self.tur)
            return
        kayitlar = {k["id"]: k for bolum in ("egitim","deneyim","projeler","beceriler","diller","sertifikalar")
                    for k in p[bolum] if k.get("dogrulandi") is True}
        def secim(x):
            ids = x["kayitlar"]
            if not isinstance(ids,list) or not ids or not set(ids)<=kayitlar.keys() or len(set(ids))!=len(ids):
                raise Kusur("Sadece onaylı üst kayıt kimlikleri seçilebilir")
            if x["giris"] not in ("ilgi","basvuru"):
                raise ValueError()
            return ids, x["giris"]
        ids, giris = await self.ajan("cv-basvuru-yazari", dict(ilan=a, kimlikler=list(kayitlar),
            kayitlar=kayitlar, dersler=(H/"basvuru-dersleri.md").read_text()[-2000:]), secim)
        beceri = ", ".join(filter(None, (kayitlar[k].get("ad") for k in ids if k.startswith("bcr-"))))
        bas = "ilanınızla ilgileniyorum" if giris=="ilgi" else "ilanınıza başvuruyorum"
        metin = f'Merhaba, {a["baslik"]} {bas}.'
        if beceri:
            metin += f" İlgili becerilerim arasında {beceri} bulunuyor."
        metin += " Özgeçmişimi değerlendirmenize sunarım. Teşekkürler."
        dil = self.t.get("cv_dili") or "turkce"
        en = dil=="ingilizce" or (dil=="ilana_gore_otomatik" and " intern" in a["baslik"].lower())
        if en:
            beceriler = ", ".join(filter(None, (kayitlar[k].get("ad_en") or kayitlar[k].get("ad") for k in ids if k.startswith("bcr-"))))
            metin = f'Dear hiring team, I am applying for the {a["baslik"]} position.'
            if beceriler:
                metin += f" My relevant skills include {beceriler}."
            metin += " Please find my CV attached. Thank you for your consideration."
        req = dict(kayitlar=ids, profil_surumu=p["profil_surumu"], sablon=self.t.get("sablon") or "sade", dil="en" if en else "tr")
        async def hazirla():
            doc = await http(CV+"/derle", req)
            paket_ekle(dict(id=f"{self.id}-{i}", ilan=a, uygunluk=notu, profil_surumu=p["profil_surumu"],
                            kayitlar=ids, metin=metin, durum="bekliyor", pdf=doc["pdf"], sha256=doc["sha256"]))
            return {"durum":"bekliyor"}
        await self.adim("paket-hazirlama", lambda: cagir(self.id,"paket-hazirlama",hazirla,http))


    async def yurut(self, data):
        tur = data["tur"]
        liste = json_oku(ONAY)
        def sef(x):
            if not isinstance(x["yanit"],str) or not x["yanit"].strip():
                raise ValueError()
            return x["yanit"]
        neden = await self.ajan("sef", dict(gorev=tur, bekleyen=len(liste), tercihler=self.t), sef)
        karar(self.id, "sef", "devam", neden[:300], self.tur)
        if tur=="analiz":
            rows = [p for p in liste if p["durum"] not in ("bekliyor","reddedildi","hazir")]
            say = dict(basvuru=len(rows), donus=sum(p["durum"] in ("gorusme","teklif","olumsuz") for p in rows))
            def rapor(x):
                r = dict(**say, tarih=date.today().isoformat(), ozet=x["ozet"], oneriler=x["oneriler"])
                SEMA["analiz-raporu"].validate(r)
                return r
            x = await self.ajan("basvuru-analizcisi", dict(**say, gecmis=[
                dict(rol=p["ilan"]["baslik"], durum=p["durum"], notlar=p.get("notlar",[])) for p in liste]), rapor)
            yaz("analiz-raporu", ROOT/"analiz"/(self.id+".json"), x)
            return
        if tur=="profil-cikar":
            veri = {}
            if data.get("dosya"):
                veri["cv"] = await self.arac("metin", CV+"/metin", data["dosya"])
            if data.get("github"):
                veri["depolar"] = await self.arac("github", CV+"/github", {"kullanici":data["github"]})
            if sec(self.ayar, "profil-github")["saglayici"]=="sahte":
                veri["ornek"] = json_oku(ORNEK/"profil.json")
            veri["sema"] = SEMA["profil"].schema
            def taslak(x):
                p = x["profil"]
                p.update(sema_surumu=1, durum="taslak", taslak_surumu=1, profil_surumu=0)
                SEMA["profil"].validate(p)
                return p
            p = await self.ajan("profil-github", veri, taslak)
            await self.arac("taslak", CV+"/taslak", p)
            return
        p = (await self.arac("profil", CV+"/profil"))["profil"]
        if not p or p.get("durum")!="onayli":
            olay(self.id, "uyari", "Önce profilinizi onaylayın")
            raise ValueError()
        SEMA["profil"].validate(p)
        tek = tur=="tek-ilan-hazirla"
        req = dict(tercihler=self.t, ilanlar=[data["ilan"]] if tek else data.get("ilanlar", []),
                   haric=[] if tek else [x["ilan"]["id"] for x in liste],
                   dreamwork=data.get("dreamwork",True), lever=data.get("lever",self.t.get("lever",[])),
                   panolar=data.get("panolar",self.t.get("panolar",[])),
                   remotive=data.get("remotive",self.t.get("remotive",False)),
                   jobspy=data.get("jobspy",self.t.get("jobspy",False)),
                   apify=data.get("apify",self.t.get("apify",False)),
                   apify_aktorler=data.get("apify_aktorler",self.t.get("apify_aktorler",[])))
        async def kesif():
            return await http(ILAN+("/elle" if tek else "/kesif"), req)
        sonuc = await self.adim("ilan-kesfi", lambda: cagir(self.id,"ilan-kesfi",kesif,http))
        for mesaj in sonuc["durumlar"]:
            olay(self.id, "uyari", mesaj)
        rows = sonuc["sonuclar"]
        def filtre(x):
            if not isinstance(x["ilanlar"],list) or not set(x["ilanlar"])<={r["ilan"]["id"] for r in rows}:
                raise Kusur("Kaynak dışı ilan seçilemez")
            return x["ilanlar"]
        if tek and not rows:
            olay(self.id,"uyari","İlan filtrelerden geçmedi")
            return
        if rows:
            ids = await self.ajan("ilan-arastirici", dict(ilanlar=[x["ilan"] for x in rows], tercihler=self.t), filtre)
            for i,row in enumerate(rows,1):
                if row["ilan"]["id"] in ids:
                    await self.paket(i,row,p)
        else:
            olay(self.id, "uyari", "Kurallara uyan yeni ilan yok")


async def yurut(id, data):
    await Motor(id).yurut(data)
