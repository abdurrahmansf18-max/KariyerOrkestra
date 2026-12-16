from datetime import date

from ortak import SEMA, KullaniciHatasi, sadelestir, sha256_metin, sun
from . import stajlar, staj_dizin
from .csv_liste import csv_liste
from .ilanlar import kanonik_url, sirket_anahtari


def uygun(ilan, t):
    aday = dict(pozisyon=ilan["baslik"], sehir=ilan["konum"], metin=ilan["metin"])
    if not stajlar.turkiye_ilani(aday) or not stajlar.yazilim_staji(aday):
        return False
    if sirket_anahtari(ilan["firma"]) in map(sirket_anahtari, t.get("firmalar", [])):
        return False
    if ilan.get("sektor") and sadelestir(ilan["sektor"]) in map(sadelestir, t.get("sektorler", [])):
        return False
    if ilan.get("son_tarih") and ilan["son_tarih"] < date.today().isoformat():
        return False
    if t.get("pozisyon")=="yeni_mezun" and stajlar.STAJ.search(stajlar.kelimeler(ilan["baslik"])):
        return False
    if t.get("pozisyon") in ("yaz_staji","uzun_donem") and not stajlar.STAJ.search(stajlar.kelimeler(ilan["baslik"])):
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
    return sorted(sonuc, key=lambda x: not any(sadelestir(c) in sadelestir(x["ilan"]["konum"])
                                               for c in t.get("sehirler", ["Ankara"])))


def aktar(a, kaynak):
    return dict(firma=a["sirket"], baslik=a["pozisyon"], metin=a["metin"], kaynak=kaynak,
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
            lever, durumlar, _ = stajlar.kaynaklari_ara(data.get("lever", [])[:20])
            adaylar.extend(aktar(x, "lever") for x in lever if x["url"])
            if data.get("dreamwork", True):
                try:
                    adaylar.extend(aktar(x, "dreamwork") for x in staj_dizin.dizin_oku()[0])
                except KullaniciHatasi:
                    durumlar.append("Dreamwork dizini okunamadı")
        return dict(sonuclar=filtrele(adaylar, data.get("tercihler", {}), data.get("haric", [])),
                    durumlar=durumlar)


if __name__ == "__main__":
    sun(islem)
