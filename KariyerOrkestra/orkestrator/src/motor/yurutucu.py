import asyncio
import json
import os
from datetime import date

import httpx
from jsonschema import ValidationError
from ortak import json_oku, SEMA
from saglayicilar import taban
from saglayicilar.yoneticisi import sec
from .hafiza import ROOT, H, ORNEK, RUN, ONAY, oku_hafiza, paket_ekle, paket_guncelle, yaz
from .kopru import cagir
from .olaylar import karar, olay, durum

CV = "http://cv-profil:8080"
ILAN = "http://ilan-servisi:8080"
BOLUMLER = ("egitim", "deneyim", "projeler", "beceriler", "diller", "sertifikalar")


async def http(url, data=None, raw=False):
    async with httpx.AsyncClient(timeout=100, trust_env=False) as c:
        r = await c.get(url) if data is None else await c.post(url, json=data)
        r.raise_for_status()
        return r.content if raw else r.json()


class Kusur(Exception):
    pass


def _profil_ozeti(p):
    """İlan araştırıcı için onaylı profilin kısa ve uydurmasız özeti."""
    return {
        "egitim": [f"{e.get('kurum','')} · {e.get('bolum','')} ({e.get('derece','')})".strip(" ·()")
                   for e in (p.get("egitim") or []) if e.get("dogrulandi") is True],
        "beceriler": [b.get("ad") for b in (p.get("beceriler") or []) if b.get("dogrulandi") is True and b.get("ad")],
        "projeler": [f"{x.get('ad','')}: {x.get('aciklama','')}"[:120].strip(": ")
                     for x in (p.get("projeler") or []) if x.get("dogrulandi") is True],
        "deneyim": [f"{d.get('kurum','')} · {d.get('unvan','')}".strip(" ·")
                    for d in (p.get("deneyim") or []) if d.get("dogrulandi") is True],
    }


def _yedek_basvuru_metni(a, kayitlar, ids, giris, en):
    if en:
        beceriler = ", ".join(filter(None, (kayitlar[k].get("ad_en") or kayitlar[k].get("ad") for k in ids if k.startswith("bcr-"))))
        metin = f'Dear {a["firma"]} hiring team, I am applying for the {a["baslik"]} position.'
        if beceriler:
            metin += f" My relevant skills include {beceriler}."
        return metin + " Please find my CV attached. Thank you for your consideration."
    beceri = ", ".join(filter(None, (kayitlar[k].get("ad") for k in ids if k.startswith("bcr-"))))
    bas = "ilanınızla ilgileniyorum" if giris == "ilgi" else "ilanınıza başvuruyorum"
    metin = f'Merhaba, {a["firma"]} bünyesindeki {a["baslik"]} {bas}.'
    if beceri:
        metin += f" İlgili becerilerim arasında {beceri} bulunuyor."
    return metin + " Özgeçmişimi değerlendirmenize sunarım. Teşekkürler."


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

    async def ajan(self, rol, veri, kontrol, ilk_duzeltme=None):
        s = sec(self.ayar, rol)
        self.duzeltme = ilk_duzeltme

        async def gorev():
            olay(self.id, "adim", rol, rol=rol, saglayici=s["saglayici"], model=s["model"])
            x = await taban.calistir(rol, s, dict(veri, duzeltme=self.duzeltme))
            if not isinstance(x, dict):
                raise ValueError()
            return kontrol(x)
        return await self.adim(rol, gorev)

    async def arac(self, ad, url, data=None):
        return await self.adim(ad, lambda: http(url, data))

    async def _cv_ve_paket_hazirla(self, a, notu, p, paket_id, revize_notu=None, guncelle=False):
        kayitlar = {k["id"]: k for bolum in BOLUMLER for k in p[bolum] if k.get("dogrulandi") is True}
        tum_kimlikler = set(kayitlar.keys())
        for k in kayitlar.values():
            for m in k.get("maddeler") or []:
                if isinstance(m, dict) and m.get("id"):
                    tum_kimlikler.add(m["id"])

        dil_tercih = self.t.get("cv_dili") or "turkce"
        en = dil_tercih == "ingilizce" or (dil_tercih == "ilana_gore_otomatik" and any(
            w in a["baslik"].lower() for w in (" intern", "engineer", "developer", "junior", "backend", "frontend")
        ))
        dil_kod = "en" if en else "tr"
        hafiza = oku_hafiza()

        def secim(x):
            ids = x["kayitlar"]
            if not isinstance(ids, list) or not ids or not set(ids) <= kayitlar.keys() or len(set(ids)) != len(ids):
                raise Kusur("Sadece onaylı üst kayıt kimlikleri seçilebilir")
            giris = x.get("giris", "basvuru")
            if giris not in ("ilgi", "basvuru"):
                raise ValueError()
            ozet = None
            ham_ozet = x.get("ozet")
            if isinstance(ham_ozet, dict) and str(ham_ozet.get("metin") or "").strip():
                kaynaklar = ham_ozet.get("kaynaklar")
                if not isinstance(kaynaklar, list) or not kaynaklar or not set(kaynaklar) <= tum_kimlikler:
                    raise Kusur("CV özeti yalnızca onaylı profil kimliklerine dayanabilir")
                ozet = {"metin": str(ham_ozet["metin"]).strip(), "kaynaklar": list(dict.fromkeys(kaynaklar))}
            ozel_maddeler = {}
            ham_maddeler = x.get("maddeler")
            if isinstance(ham_maddeler, dict):
                for kid, mlist in ham_maddeler.items():
                    if kid not in ids or not isinstance(mlist, list):
                        raise Kusur("Madde uyarlaması yalnızca seçili kayıtlar için yapılabilir")
                    temiz = []
                    for m in mlist:
                        if not isinstance(m, dict) or not str(m.get("metin") or "").strip():
                            continue
                        mk = m.get("kaynaklar")
                        if not isinstance(mk, list) or not mk or not set(mk) <= tum_kimlikler:
                            raise Kusur(f"{kid} maddesi yalnızca onaylı kimliklere dayanabilir")
                        temiz.append({"metin": str(m["metin"]).strip(), "kaynaklar": list(dict.fromkeys(mk))})
                    if temiz:
                        ozel_maddeler[kid] = temiz
            metin = str(x.get("basvuru_metni") or "").strip() or _yedek_basvuru_metni(a, kayitlar, ids, giris, en)
            return ids, ozet, ozel_maddeler, metin

        girdi = dict(
            ilan=a, dil=dil_kod, kimlikler=list(kayitlar), tum_kimlikler=sorted(tum_kimlikler),
            kayitlar=kayitlar, tercihler=self.t, dersler=hafiza["basvuru_dersleri"],
            aday_tercihleri=hafiza["aday_tercihleri"], revize_notu=revize_notu,
        )
        ids, ozet, ozel_maddeler, metin = await self.ajan("cv-basvuru-yazari", girdi, secim)

        def istek(i_ids, i_ozet, i_maddeler):
            req = dict(kayitlar=i_ids, profil_surumu=p["profil_surumu"],
                       sablon=self.t.get("sablon") or "sade", dil=dil_kod,
                       fotograf_goster=self.t.get("fotograf_goster", True))
            if i_ozet:
                req["ozet"] = i_ozet
            if i_maddeler:
                req["maddeler"] = i_maddeler
            return req

        # 1 sayfa taşma denetimi: CV > 1 sayfa çıkarsa yazara tek bir kısaltma turu verilir
        doc = await self.arac("cv-derle", CV + "/derle", istek(ids, ozet, ozel_maddeler))
        if doc.get("sayfa_sayisi", 1) > 1:
            neden = (f"Derlenen CV {doc['sayfa_sayisi']} sayfaya taştı; tek sayfaya (1 sayfa) sığması için "
                     "özeti ve maddeleri kısaltıp ilana en az ilgili 1-2 kaydı çıkar.")
            karar(self.id, "cv-sayfa-denetimi", "geri-gonder", neden, self.tur)
            olay(self.id, "uyari", f"CV {doc['sayfa_sayisi']} sayfa çıktı; tek sayfaya kısaltılıyor")
            ids, ozet, ozel_maddeler, metin = await self.ajan("cv-basvuru-yazari", girdi, secim, ilk_duzeltme=neden)
            doc = await self.arac("cv-derle", CV + "/derle", istek(ids, ozet, ozel_maddeler))
            if doc.get("sayfa_sayisi", 1) > 1:
                olay(self.id, "uyari", f"CV kısaltma sonrası {doc['sayfa_sayisi']} sayfa olarak hazırlandı")

        async def hazirla():
            paket_verisi = dict(
                id=paket_id, ilan=a, uygunluk=notu, profil_surumu=p["profil_surumu"],
                kayitlar=ids, metin=metin, durum="bekliyor", pdf=doc["pdf"], sha256=doc["sha256"],
                sayfa_sayisi=doc.get("sayfa_sayisi", 1),
            )
            if guncelle:
                paket_guncelle(paket_id, paket_verisi, revize_notu=revize_notu)
            else:
                paket_ekle(paket_verisi)
            return {"durum": "bekliyor", "sayfa_sayisi": paket_verisi["sayfa_sayisi"]}

        if guncelle:
            await self.adim("paket-revize", hazirla)
        else:
            await self.adim("paket-hazirlama", lambda: cagir(self.id, "paket-hazirlama", hazirla, http))

    async def paket(self, i, row, p):
        a, n = row["ilan"], row["uygunluk"]
        SEMA["ilan"].validate(a)
        SEMA["uygunluk-notu"].validate(n)
        hafiza = oku_hafiza()

        def kanit(x):
            if (x["kosul"] != n["kosul"] or x["kanit"] != n["kanit"] or x["kanit"] not in a["metin"]
                    or (x["kosul"] != "teyit" and not x["kanit"])):
                raise Kusur("İlanın kanıtıyla uyumsuz koşul")
            SEMA["uygunluk-notu"].validate(dict(n, gerekce=x["gerekce"]))
            return dict(n, gerekce=x["gerekce"])

        notu = await self.ajan("uygunluk-denetcisi", dict(ilan=a, uygunluk=n, tercihler=self.t, hafiza=hafiza), kanit)
        if self.t.get("vatandaslik") == "yabanci_ogrenci" and notu["kosul"] == "kisit":
            karar(self.id, "uygunluk", "dur", "Kanıtlı kısıt nedeniyle ilan elendi", self.tur)
            return
        await self._cv_ve_paket_hazirla(a, notu, p, f"{self.id}-{i}")

    async def yurut(self, data):
        tur = data["tur"]
        liste = json_oku(ONAY)

        def sef(x):
            if not isinstance(x["yanit"], str) or not x["yanit"].strip():
                raise ValueError()
            return x["yanit"]

        neden = await self.ajan("sef", dict(gorev=tur, bekleyen=len(liste), tercihler=self.t), sef)
        karar(self.id, "sef", "devam", neden[:300], self.tur)
        if tur == "analiz":
            rows = [p for p in liste if p["durum"] not in ("bekliyor", "reddedildi", "hazir")]
            say = dict(basvuru=len(rows), donus=sum(p["durum"] in ("gorusme", "teklif", "olumsuz") for p in rows))
            hafiza = oku_hafiza()

            def rapor(x):
                r = dict(**say, tarih=date.today().isoformat(), ozet=x["ozet"], oneriler=x["oneriler"])
                SEMA["analiz-raporu"].validate(r)
                return r

            x = await self.ajan("basvuru-analizcisi", dict(
                **say, tercihler=self.t, dersler=hafiza["basvuru_dersleri"],
                gecmis=[dict(firma=p["ilan"]["firma"], rol=p["ilan"]["baslik"],
                             konum=p["ilan"]["konum"], kaynak=p["ilan"]["kaynak"],
                             durum=p["durum"], notlar=p.get("notlar", [])) for p in liste],
            ), rapor)
            yaz("analiz-raporu", ROOT/"analiz"/(self.id+".json"), x)
            return
        if tur == "profil-cikar":
            veri = {}
            if data.get("dosya"):
                veri["cv"] = await self.arac("metin", CV+"/metin", data["dosya"])
            if data.get("github"):
                veri["depolar"] = await self.arac("github", CV+"/github", {"kullanici": data["github"]})
            if sec(self.ayar, "profil-github")["saglayici"] == "sahte":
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
        if not p or p.get("durum") != "onayli":
            olay(self.id, "uyari", "Önce profilinizi onaylayın")
            raise ValueError()
        SEMA["profil"].validate(p)
        if tur == "paket-revize":
            hedef = next((x for x in liste if x["id"] == data.get("paket_id") and x["durum"] == "bekliyor"), None)
            if not hedef:
                olay(self.id, "uyari", "Revize edilecek bekleyen paket bulunamadı")
                raise ValueError()
            revize_notu = str(data.get("not") or "").strip()
            if not revize_notu:
                raise ValueError()
            await self._cv_ve_paket_hazirla(hedef["ilan"], hedef["uygunluk"], p, hedef["id"],
                                            revize_notu=revize_notu, guncelle=True)
            return
        tek = tur == "tek-ilan-hazirla"
        req = dict(tercihler=self.t, ilanlar=[data["ilan"]] if tek else data.get("ilanlar", []),
                   haric=[] if tek else [x["ilan"]["id"] for x in liste],
                   dreamwork=data.get("dreamwork", True), lever=data.get("lever", self.t.get("lever", [])),
                   panolar=data.get("panolar", self.t.get("panolar", [])),
                   remotive=data.get("remotive", self.t.get("remotive", False)),
                   jobspy=data.get("jobspy", self.t.get("jobspy", False)),
                   apify=data.get("apify", self.t.get("apify", False)),
                   apify_aktorler=data.get("apify_aktorler", self.t.get("apify_aktorler", [])))

        async def kesif():
            return await http(ILAN+("/elle" if tek else "/kesif"), req)

        sonuc = await self.adim("ilan-kesfi", lambda: cagir(self.id, "ilan-kesfi", kesif, http))
        for mesaj in sonuc["durumlar"]:
            olay(self.id, "uyari", mesaj)
        rows = sonuc["sonuclar"]

        def filtre(x):
            if not isinstance(x["ilanlar"], list) or not set(x["ilanlar"]) <= {r["ilan"]["id"] for r in rows}:
                raise Kusur("Kaynak dışı ilan seçilemez")
            return list(dict.fromkeys(x["ilanlar"]))

        if tek and not rows:
            olay(self.id, "uyari", "İlan filtrelerden geçmedi")
            return
        if rows:
            hafiza = oku_hafiza()
            ids = await self.ajan("ilan-arastirici", dict(
                ilanlar=[x["ilan"] for x in rows], tercihler=self.t,
                profil_ozeti=_profil_ozeti(p), hafiza=hafiza,
            ), filtre)
            sirali = {r["ilan"]["id"]: r for r in rows}
            for i, ilan_id in enumerate(ids, 1):
                if ilan_id in sirali:
                    await self.paket(i, sirali[ilan_id], p)
        else:
            olay(self.id, "uyari", "Kurallara uyan yeni ilan yok")


async def yurut(id, data):
    await Motor(id).yurut(data)
