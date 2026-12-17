from datetime import date

from ortak import SEMA, KullaniciHatasi, sadelestir, sha256_metin, sun
from . import apify_kaynak, jobspy_kaynak, platformlar, stajlar, staj_dizin
from .csv_liste import csv_liste
from .ilanlar import kanonik_url, sirket_anahtari


def _uzaktan_uygun(ilan, t):
    if "uzaktan" not in (t.get("calisma") or []):
        return False
    konum = stajlar.kelimeler(ilan.get("konum") or "")
    return ilan.get("kaynak") == "remotive" and any(k in konum for k in ("worldwide", "anywhere", "emea", "europe", "turkey", "turkiye", "remote"))


def uygun(ilan, t):
    aday = dict(pozisyon=ilan["baslik"], sehir=ilan["konum"], metin=ilan["metin"])
    if not (stajlar.turkiye_ilani(aday) or _uzaktan_uygun(ilan, t)) or not stajlar.yazilim_staji(aday):
        return False
    if sirket_anahtari(ilan["firma"]) in map(sirket_anahtari, t.get("firmalar", [])):
        return False
    if ilan.get("sektor") and sadelestir(ilan["sektor"]) in map(sadelestir, t.get("sektorler", [])):
        return False
    if ilan.get("son_tarih") and ilan["son_tarih"] < date.today().isoformat():
        return False
    if t.get("pozisyon") == "yeni_mezun" and stajlar.STAJ.search(stajlar.kelimeler(ilan["baslik"])):
        return False
    if t.get("pozisyon") in ("yaz_staji", "uzun_donem") and not stajlar.STAJ.search(stajlar.kelimeler(ilan["baslik"])):
        return False
    return not any(sadelestir(x) in sadelestir(ilan["baslik"]) for x in t.get("istenmeyen", []))


def filtrele(adaylar, t, haric=()):
    sonuc = []
    gorulen = set(haric)
    for a in adaylar:
        url = kanonik_url(stajlar.http_url(a["url"]))
        if not url:
            raise ValueError()
        ilan = dict(a, id=sha256_metin(url)[:24])
        SEMA["ilan"].validate(ilan)
        if ilan["id"] in gorulen or not uygun(ilan, t):
            continue
        gorulen.add(ilan["id"])
        kosul, kanit = stajlar.kosul(ilan["metin"])
        note = dict(ilan_id=ilan["id"], kosul=kosul, kanit=kanit,
                    gerekce="İlan metninden alıntı" if kanit else "Firmadan teyit gerekli")
        SEMA["uygunluk-notu"].validate(note)
        sonuc.append(dict(ilan=ilan, uygunluk=note))
    sehirler = t.get("sehirler") or []
    if not sehirler:
        return sonuc
    return sorted(sonuc, key=lambda x: not any(sadelestir(c) in sadelestir(x["ilan"]["konum"])
                                               for c in sehirler))


def aktar(a, kaynak):
    return dict(firma=a["sirket"], baslik=a["pozisyon"], metin=a["metin"], kaynak=a.get("kaynak") or kaynak,
                konum=", ".join(filter(None, [a["sehir"], a["ulke"]])), url=a["url"])


def islem(method, path, data):
    if method != "POST":
        return
    if path == "/csv":
        rows = []
        for paket in data["paketler"]:
            a, n = paket["ilan"], paket["uygunluk"]
            rows.append(dict(sirket=a["firma"], pozisyon=a["baslik"], sehir=a["konum"],
                             kosul=n["kosul"], kanit=n["kanit"], url=a["url"],
                             son_basvuru_tarihi=a.get("son_tarih")))
        return csv_liste(rows)
    if path in ("/kesif", "/elle"):
        adaylar = [dict(x, kaynak="elle") for x in data.get("ilanlar", [])]
        durumlar = []
        if path == "/kesif":
            tum_panolar = list(data.get("lever", [])) + list(data.get("panolar", []))
            pano_ilanlari, pano_durum = platformlar.panolari_ara(tum_panolar)
            durumlar.extend(pano_durum)
            adaylar.extend(aktar(x, x.get("kaynak", "lever")) for x in pano_ilanlari if x.get("url"))
            if data.get("dreamwork", True):
                try:
                    adaylar.extend(aktar(x, "dreamwork") for x in staj_dizin.dizin_oku()[0])
                except KullaniciHatasi:
                    durumlar.append("Dreamwork dizini okunamadı")
            if data.get("remotive", False):
                rem_ilan, rem_durum = platformlar.remotive_ilanlari()
                durumlar.extend(rem_durum)
                adaylar.extend(aktar(x, "remotive") for x in rem_ilan if x.get("url"))
            if data.get("jobspy", False):
                js_ilan, js_durum = jobspy_kaynak.ara(data.get("tercihler", {}))
                durumlar.extend(js_durum)
                adaylar.extend(aktar(x, "jobspy") for x in js_ilan if x.get("url"))
            if data.get("apify", False):
                ap_ilan, ap_durum = apify_kaynak.ara(data.get("apify_aktorler", []), data.get("tercihler", {}))
                durumlar.extend(ap_durum)
                adaylar.extend(aktar(x, "apify") for x in ap_ilan if x.get("url"))
        return dict(sonuclar=filtrele(adaylar, data.get("tercihler", {}), data.get("haric", [])),
                    durumlar=durumlar)


if __name__ == "__main__":
    sun(islem)
