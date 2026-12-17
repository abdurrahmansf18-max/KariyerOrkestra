import os
import json
from pathlib import Path
from ortak import SEMA, json_oku, json_yaz, kilit, metin_yaz, simdi

ROOT = Path(os.getenv("VERI", "/veri"))
H = ROOT / "hafiza"
RUN = ROOT / "calistirmalar"
ONAY = ROOT / "onay-listesi.json"
ROL = Path("/app/ajans")
ORNEK = Path("/app/sozlesme/ornekler")


def yaz(tur, yol, veri):
    SEMA[tur].validate(veri)
    json_yaz(yol, veri)


def baslat():
    os.umask(0o077)
    for p in (H, RUN, ROOT/"oturumlar", ROOT/"sohbetler", ROOT/"analiz"):
        p.mkdir(mode=0o700, parents=True, exist_ok=True)
        p.chmod(0o700)
    for p in (ROL/"hafiza-sablonu").glob("*.md"):
        if not (H/p.name).exists():
            metin_yaz(H/p.name, p.read_text())
    for n in ["ayarlar", "tercihler"]:
        path = ROOT/f"{n}.json"
        if not path.exists():
            veri = json_oku(ORNEK/path.name)
            if n == "tercihler":
                veri = {} if os.getenv("IZOLE_KABUL") != "1" else dict(veri, roller=[], sehirler=[], vatandaslik="belirtilmedi")
            elif n == "ayarlar" and os.getenv("IZOLE_KABUL") != "1":
                veri = dict(varsayilan=None, roller={}, zamanlama=False)
            yaz(n, path, veri)
        elif n == "ayarlar" and os.getenv("IZOLE_KABUL") != "1":
            mevcut = json_oku(path)
            degisti = False
            if (mevcut.get("varsayilan") or {}).get("saglayici") == "sahte":
                mevcut["varsayilan"] = None
                degisti = True
            for rol, secim in list((mevcut.get("roller") or {}).items()):
                if (secim or {}).get("saglayici") == "sahte":
                    mevcut["roller"][rol] = None
                    degisti = True
            if degisti:
                yaz("ayarlar", path, mevcut)
    if not ONAY.exists():
        yaz("onay-listesi", ONAY, [])


def not_ekle(ad, metin):
    path = H/f"{ad}.md"
    with kilit(path.with_suffix(".kilit")):
        mevcut = path.read_text() if path.exists() else f"# {ad}\n"
        metin_yaz(path, mevcut + f"\n- {simdi()} {metin.strip()}\n")


def oku_hafiza(sinir=1500):
    """Yaşayan hafıza dosyalarının son kayıtlarını ajanlara aktarmak için okur."""
    adlar = {
        "aday_tercihleri": "aday-tercihleri.md",
        "elenen_firmalar": "elenen-firmalar.md",
        "basvuru_dersleri": "basvuru-dersleri.md",
        "hedefler": "hedefler.md",
    }
    sonuc = {}
    for anahtar, dosya in adlar.items():
        p = H / dosya
        sonuc[anahtar] = p.read_text()[-sinir:].strip() if p.exists() else ""
    return sonuc


def tercih(veri):
    with kilit(ROOT/"tercihler.kilit"):
        yaz("tercihler", ROOT/"tercihler.json", veri)
        not_ekle("aday-tercihleri", json.dumps(veri, ensure_ascii=False))
        not_ekle("elenen-firmalar", ", ".join(veri.get("firmalar") or []) or "Liste boş")


def paket_ekle(paket):
    with kilit(ONAY.with_suffix(".kilit")):
        liste = json_oku(ONAY)
        if any(x["id"]==paket["id"] for x in liste):
            return
        if paket["durum"] != "bekliyor":
            raise ValueError()
        yaz("onay-listesi", ONAY, liste+[paket])


def paket_guncelle(id, yeni, revize_notu=None):
    with kilit(ONAY.with_suffix(".kilit")):
        liste = json_oku(ONAY)
        p = next((x for x in liste if x["id"]==id), None)
        if not p or p["durum"] != "bekliyor":
            raise ValueError()
        for k in ("profil_surumu", "kayitlar", "metin", "pdf", "sha256", "sayfa_sayisi"):
            if k in yeni and yeni[k] is not None:
                p[k] = yeni[k]
        if revize_notu:
            p.setdefault("notlar", []).append("Revizyon: " + revize_notu.strip())
        yaz("onay-listesi", ONAY, liste)
        if revize_notu:
            not_ekle("basvuru-dersleri", f"REVİZYON · {p['ilan']['firma']} · {p['ilan']['baslik']} · {revize_notu.strip()}")
        return p


def degistir(id, data):
    with kilit(ONAY.with_suffix(".kilit")):
        liste = json_oku(ONAY)
        p = next((x for x in liste if x["id"]==id), None)
        if not p:
            raise ValueError()
        yeni = data.get("durum")
        if yeni:
            if p["durum"]=="bekliyor":
                if yeni not in ("hazir","reddedildi"):
                    raise ValueError()
            elif p["durum"]=="reddedildi" or yeni in ("bekliyor","reddedildi"):
                raise ValueError()
            p["durum"] = yeni
        if data.get("takip"):
            p["takip"] = data["takip"]
        if data.get("not"):
            p.setdefault("notlar", []).append(data["not"])
        yaz("onay-listesi", ONAY, liste)
        if yeni == "reddedildi":
            neden = (data.get("not") or "Kullanıcı tarafından reddedildi").strip()
            not_ekle("basvuru-dersleri", f"RED · {p['ilan']['firma']} · {p['ilan']['baslik']} · {neden}")
        elif data.get("not"):
            not_ekle("basvuru-dersleri", f"{p['ilan']['firma']} · {p['ilan']['baslik']} · {data['not'].strip()}")
        return p
