import base64
import copy
import json
import re
import uuid
from pathlib import Path

from ortak import SEMA, json_oku, json_yaz, kilit, metin_yaz, sadelestir, simdi
from saglayicilar import taban
from saglayicilar.yoneticisi import sec
from .hafiza import ROOT, ONAY, yaz, not_ekle, tercih
from .olaylar import satir
from .kuyruk import sira, basla
from .yurutucu import yurut, http, CV

IZINLI_UZANTI = {".pdf", ".docx", ".txt", ".md", ".json", ".csv"}
MAKS_DOSYA = 5
MAKS_DOSYA_BAYT = 10 * 1024 * 1024
MAKS_TOPLAM_BAYT = 25 * 1024 * 1024
MAKS_DOSYA_KARAKTER = 20000
MAKS_TOPLAM_KARAKTER = 50000

LISTE_BOLUMLERI = ("egitim", "deneyim", "projeler", "beceriler", "diller", "sertifikalar")
ONEKLER = {"egitim": "egt", "deneyim": "dny", "projeler": "prj", "beceriler": "bcr", "diller": "dil", "sertifikalar": "srt"}
BOLUM_AD = {
    "kisisel": "Kişisel bilgiler", "egitim": "Eğitim", "deneyim": "Deneyim",
    "projeler": "Projeler", "beceriler": "Beceriler", "diller": "Diller", "sertifikalar": "Sertifikalar",
}
KISISEL_ALAN = {
    "ad_soyad": "Ad soyad", "eposta": "E-posta", "telefon": "Telefon",
    "sehir": "Şehir", "ulke": "Ülke",
}
BAGLANTI_ALAN = {"github": "GitHub URL", "linkedin": "LinkedIn", "web": "Portföy / web"}
KAYIT_ALANLARI = {
    "egitim": {"kurum", "bolum", "bolum_en", "derece", "baslangic", "bitis", "bitis_beklenen", "not_ortalamasi", "sehir"},
    "deneyim": {"kurum", "unvan", "unvan_en", "tur", "baslangic", "bitis", "sehir", "maddeler"},
    "projeler": {"ad", "ad_en", "tur", "aciklama", "github", "baslangic", "bitis", "tamamlanma", "maddeler"},
    "beceriler": {"ad", "ad_en", "kategori"},
    "diller": {"dil", "dil_en", "seviye", "seviye_en", "belge"},
    "sertifikalar": {"ad", "ad_en", "kurum", "tarih", "url"},
}
ALAN_AD = {
    "kurum": "Kurum", "bolum": "Bölüm", "derece": "Derece", "baslangic": "Başlangıç", "bitis": "Bitiş",
    "bitis_beklenen": "Beklenen mezuniyet", "not_ortalamasi": "Not ortalaması", "sehir": "Şehir",
    "unvan": "Unvan", "tur": "Tür", "maddeler": "Maddeler", "ad": "Ad", "aciklama": "Açıklama",
    "github": "GitHub", "tamamlanma": "Durum", "kategori": "Kategori", "dil": "Dil",
    "seviye": "Seviye", "belge": "Belge", "tarih": "Tarih", "url": "Bağlantı",
}
SECENEKLER = {
    ("egitim", "derece"): {"onlisans", "lisans", "yuksek_lisans", "doktora"},
    ("deneyim", "tur"): {"staj", "tam_zamanli", "yari_zamanli", "gonullu", "serbest"},
    ("projeler", "tur"): {"kisisel", "ekip", "ders", "staj"},
    ("projeler", "tamamlanma"): {"fikir", "gelistiriliyor", "calisiyor", "tamamlandi"},
    ("beceriler", "kategori"): {"programlama_dili", "cerceve", "veritabani", "arac", "diger"},
}
TERCIH_AD = {
    "vatandaslik": "Vatandaşlık ve çalışma izni", "pozisyon": "Pozisyon türü",
    "baslangic": "Başlangıç tarihi", "bitis": "Bitiş tarihi", "is_gunu": "İş günü",
    "sehirler": "Şehirler", "calisma": "Çalışma şekli", "roller": "Hedef roller",
    "istenmeyen": "İstenmeyen alanlar", "firmalar": "Hariç firmalar",
    "sektorler": "Hariç sektörler", "cv_dili": "CV dili", "sablon": "CV şablonu",
    "panolar": "Şirket kariyer panoları", "jobspy": "JobSpy (LinkedIn & Indeed)",
    "remotive": "Remotive", "apify": "Apify yedek kaynak", "apify_aktorler": "Apify aktörleri",
}
TERCIH_DIZI = {"sehirler", "calisma", "roller", "istenmeyen", "firmalar", "sektorler", "apify_aktorler"}
ONAY_SOZLERI = {"evet", "onaylıyorum", "onayliyorum", "onayla", "değiştir", "degistir", "tamam", "kabul", "olur"}
VAZGEC_SOZLERI = {"hayır", "hayir", "vazgeç", "vazgec", "iptal", "değiştirme", "degistirme", "kalsın", "kalsin"}


def _bos(v):
    return v is None or v == "" or v == [] or v == {}


def _bos_profil():
    return {"kisisel": {}, **{b: [] for b in LISTE_BOLUMLERI}}


def _url_temizle(val):
    if not isinstance(val, str):
        return None
    s = val.strip()
    if not s:
        return None
    if not re.match(r"(?i)^https?://", s):
        if re.match(r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(/.*)?$", s):
            s = "https://" + s
        else:
            return None
    return s if re.match(r"^https?://[^\s]+$", s) else None


def _norm(s):
    return sadelestir(str(s or ""))


def _etiket(kayit):
    return (kayit.get("ad") or kayit.get("dil") or
            " — ".join(str(x) for x in (kayit.get("kurum"), kayit.get("unvan") or kayit.get("bolum")) if x) or
            kayit.get("id", "Kayıt"))


def _deger_yaz(v):
    if isinstance(v, list):
        parcalar = []
        for x in v:
            if isinstance(x, dict) and "metin" in x:
                parcalar.append(str(x["metin"]))
            elif isinstance(x, list):
                parcalar.append(" | ".join(str(p) for p in x))
            else:
                parcalar.append(str(x))
        return ", ".join(parcalar)
    if isinstance(v, bool):
        return "Evet" if v else "Hayır"
    return str(v)


def _yeni_kimlik(bolum, mevcut_idleri, ad_ipucu=""):
    onek = ONEKLER[bolum]
    kok = sadelestir(ad_ipucu)[:24].strip("-") if ad_ipucu else ""
    if kok:
        aday = f"{onek}-{kok}"
        if aday not in mevcut_idleri and re.fullmatch(rf"^{onek}-[a-z0-9][a-z0-9-]*$", aday):
            mevcut_idleri.add(aday)
            return aday
    while True:
        aday = f"{onek}-{uuid.uuid4().hex[:8]}"
        if aday not in mevcut_idleri:
            mevcut_idleri.add(aday)
            return aday


def _maddeleri_normla(maddeler, kayit_id):
    sonuc = []
    if not isinstance(maddeler, list):
        return sonuc
    for idx, m in enumerate(maddeler, 1):
        metin = m.get("metin") if isinstance(m, dict) else (m if isinstance(m, str) else "")
        metin = str(metin or "").strip()
        if metin:
            sonuc.append({"id": f"{kayit_id}-m{idx}", "metin": metin})
    return sonuc


def _profil_yamasi_temizle(gelen):
    if not isinstance(gelen, dict):
        return {}
    temiz = {}
    if isinstance(gelen.get("kisisel"), dict):
        k = {}
        for alan in KISISEL_ALAN:
            v = gelen["kisisel"].get(alan)
            if isinstance(v, str) and v.strip():
                k[alan] = v.strip()
        bag = gelen["kisisel"].get("baglantilar")
        if isinstance(bag, dict):
            temiz_bag = {}
            for ba in BAGLANTI_ALAN:
                u = _url_temizle(bag.get(ba))
                if u:
                    temiz_bag[ba] = u
            if temiz_bag:
                k["baglantilar"] = temiz_bag
        # Şef bazen github/linkedin/web alanlarını doğrudan kisisel altına koyabilir
        for ba in BAGLANTI_ALAN:
            if ba in gelen["kisisel"] and ba not in k.get("baglantilar", {}):
                u = _url_temizle(gelen["kisisel"].get(ba))
                if u:
                    k.setdefault("baglantilar", {})[ba] = u
        if k:
            temiz["kisisel"] = k

    for bolum in LISTE_BOLUMLERI:
        ham_liste = gelen.get(bolum)
        if not isinstance(ham_liste, list):
            continue
        izinli = KAYIT_ALANLARI[bolum]
        liste = []
        for oge in ham_liste:
            if not isinstance(oge, dict):
                continue
            item = {}
            if isinstance(oge.get("id"), str) and re.fullmatch(rf"^{ONEKLER[bolum]}-[a-z0-9][a-z0-9-]*$", oge["id"]):
                item["id"] = oge["id"]
            for alan in izinli:
                v = oge.get(alan)
                if _bos(v):
                    continue
                if (bolum, alan) in SECENEKLER:
                    if v in SECENEKLER[(bolum, alan)]:
                        item[alan] = v
                elif alan in ("github", "url"):
                    u = _url_temizle(v)
                    if u:
                        item[alan] = u
                elif alan == "bitis_beklenen":
                    if isinstance(v, bool):
                        item[alan] = v
                elif alan == "not_ortalamasi":
                    if isinstance(v, (int, float)):
                        item[alan] = v
                    elif isinstance(v, str) and v.strip():
                        item[alan] = v.strip()
                elif alan == "maddeler":
                    if isinstance(v, list):
                        m_list = [
                            (m.get("metin") if isinstance(m, dict) else m)
                            for m in v
                            if (isinstance(m, dict) and str(m.get("metin") or "").strip()) or (isinstance(m, str) and m.strip())
                        ]
                        if m_list:
                            item["maddeler"] = [str(x).strip() for x in m_list]
                elif isinstance(v, str) and v.strip():
                    item[alan] = v.strip()
            if any(k != "id" for k in item):
                liste.append(item)
        if liste:
            temiz[bolum] = liste
    return temiz


def _tercih_yamasi_temizle(gelen):
    if not isinstance(gelen, dict):
        return {}
    temiz = {}
    for k, v in gelen.items():
        if k not in TERCIH_AD or v is None or v == "":
            continue
        if k in TERCIH_DIZI:
            if isinstance(v, str):
                v = [p.strip() for p in v.split(",") if p.strip()]
            elif isinstance(v, list):
                v = list(dict.fromkeys(str(p).strip() for p in v if str(p).strip()))
            else:
                continue
            if not v:
                continue
        elif k == "is_gunu":
            try:
                v = int(v)
            except (TypeError, ValueError):
                continue
        elif k in ("jobspy", "remotive", "apify"):
            if not isinstance(v, bool):
                continue
        # Tek alanı şema ile doğrula; geçersizse düşür
        if not list(SEMA["tercihler"].iter_errors({k: v})):
            temiz[k] = v
    return temiz


def _kayit_eslesir(bolum, eski, yeni):
    if yeni.get("id") and eski.get("id") == yeni.get("id"):
        return True
    if bolum == "egitim":
        ek, yk = _norm(eski.get("kurum")), _norm(yeni.get("kurum"))
        eb, yb = _norm(eski.get("bolum")), _norm(yeni.get("bolum"))
        return bool(ek and yk and ek == yk and (not eb or not yb or eb == yb))
    if bolum == "deneyim":
        ek, yk = _norm(eski.get("kurum")), _norm(yeni.get("kurum"))
        eu, yu = _norm(eski.get("unvan")), _norm(yeni.get("unvan"))
        return bool(ek and yk and ek == yk and (not eu or not yu or eu == yu))
    if bolum in ("projeler", "beceriler", "sertifikalar"):
        ea, ya = _norm(eski.get("ad")), _norm(yeni.get("ad"))
        return bool(ea and ya and ea == ya)
    if bolum == "diller":
        ed, yd = _norm(eski.get("dil")), _norm(yeni.get("dil"))
        return bool(ed and yd and ed == yd)
    return False


def _profil_birlestir(mevcut, yama, zorla=False):
    hedef = copy.deepcopy(mevcut) if mevcut else _bos_profil()
    hedef.setdefault("kisisel", {})
    for b in LISTE_BOLUMLERI:
        hedef.setdefault(b, [])
    mevcut_idleri = {o["id"] for b in LISTE_BOLUMLERI for o in hedef[b] if isinstance(o, dict) and o.get("id")}
    oto = []
    cakisan = []
    bekleyen_yama = {}

    if "kisisel" in yama:
        hk = hedef["kisisel"]
        for alan, val in yama["kisisel"].items():
            if alan == "baglantilar":
                hbag = hk.setdefault("baglantilar", {})
                for ba, bv in val.items():
                    eski = hbag.get(ba)
                    if _bos(eski) or zorla:
                        if eski != bv:
                            hbag[ba] = bv
                            oto.append(BAGLANTI_ALAN[ba])
                    elif eski != bv:
                        cakisan.append(dict(hedef="profil", alan=f"kisisel.baglantilar.{ba}",
                                            etiket=BAGLANTI_ALAN[ba], mevcut=eski, yeni=bv))
                        bekleyen_yama.setdefault("kisisel", {}).setdefault("baglantilar", {})[ba] = bv
            else:
                eski = hk.get(alan)
                if _bos(eski) or zorla:
                    if eski != val:
                        hk[alan] = val
                        oto.append(KISISEL_ALAN[alan])
                elif eski != val:
                    cakisan.append(dict(hedef="profil", alan=f"kisisel.{alan}",
                                        etiket=KISISEL_ALAN[alan], mevcut=eski, yeni=val))
                    bekleyen_yama.setdefault("kisisel", {})[alan] = val

    for bolum in LISTE_BOLUMLERI:
        for yeni_oge in yama.get(bolum) or []:
            eski = next((o for o in hedef[bolum] if _kayit_eslesir(bolum, o, yeni_oge)), None)
            if eski is None:
                kayit = {}
                ipucu = yeni_oge.get("ad") or yeni_oge.get("dil") or yeni_oge.get("kurum") or ""
                kid = yeni_oge.get("id")
                if not kid or kid in mevcut_idleri:
                    kid = _yeni_kimlik(bolum, mevcut_idleri, ipucu)
                else:
                    mevcut_idleri.add(kid)
                kayit["id"] = kid
                for k, v in yeni_oge.items():
                    if k == "id":
                        continue
                    kayit[k] = _maddeleri_normla(v, kid) if k == "maddeler" else v
                kayit["kaynak"] = "kullanici"
                hedef[bolum].append(kayit)
                oto.append(f"{BOLUM_AD[bolum]}: {_etiket(kayit)}")
            else:
                kid = eski["id"]
                bekleyen_oge = {"id": kid}
                for k, v in yeni_oge.items():
                    if k == "id":
                        continue
                    yeni_v = _maddeleri_normla(v, kid) if k == "maddeler" else v
                    eski_v = eski.get(k)
                    if k == "maddeler":
                        eski_metin = [m.get("metin", "").strip() for m in (eski_v or []) if isinstance(m, dict)]
                        yeni_metin = [m.get("metin", "").strip() for m in yeni_v]
                        ayni = eski_metin == yeni_metin
                    else:
                        ayni = eski_v == yeni_v
                    if ayni:
                        continue
                    if _bos(eski_v) or zorla:
                        eski[k] = yeni_v
                        oto.append(f"{BOLUM_AD[bolum]} ({_etiket(eski)}) · {ALAN_AD.get(k, k)}")
                    else:
                        cakisan.append(dict(
                            hedef="profil", alan=f"{bolum}.{kid}.{k}",
                            etiket=f"{BOLUM_AD[bolum]} ({_etiket(eski)}) · {ALAN_AD.get(k, k)}",
                            mevcut=_deger_yaz(eski_v), yeni=_deger_yaz(yeni_v),
                        ))
                        bekleyen_oge[k] = v
                if len(bekleyen_oge) > 1:
                    bekleyen_yama.setdefault(bolum, []).append(bekleyen_oge)

    return hedef, oto, cakisan, bekleyen_yama


def _tercih_birlestir(mevcut, yama, zorla=False):
    hedef = copy.deepcopy(mevcut) if mevcut else {}
    oto = []
    cakisan = []
    bekleyen_yama = {}
    for k, v in yama.items():
        eski = hedef.get(k)
        bos_mu = _bos(eski) or (k == "vatandaslik" and eski == "belirtilmedi")
        if eski == v:
            continue
        if bos_mu or zorla:
            hedef[k] = v
            oto.append(TERCIH_AD.get(k, k))
        else:
            cakisan.append(dict(
                hedef="tercihler", alan=k, etiket=TERCIH_AD.get(k, k),
                mevcut=_deger_yaz(eski), yeni=_deger_yaz(v),
            ))
            bekleyen_yama[k] = v
    return hedef, oto, cakisan, bekleyen_yama


def _profil_temizle_kaydetme(p):
    temiz = {"kisisel": {k: v for k, v in (p.get("kisisel") or {}).items() if k != "dogrulandi" and not _bos(v)}}
    for b in LISTE_BOLUMLERI:
        temiz[b] = [{k: v for k, v in o.items() if k != "dogrulandi"} for o in (p.get(b) or [])]
    return temiz


def _profil_ozeti(p):
    p = p or _bos_profil()
    dolu, eksik = [], []
    k = {a: v for a, v in (p.get("kisisel") or {}).items() if a != "dogrulandi" and not _bos(v)}
    (dolu if k else eksik).append(BOLUM_AD["kisisel"])
    for b in LISTE_BOLUMLERI:
        (dolu if (p.get(b) or []) else eksik).append(BOLUM_AD[b])
    return dolu, eksik


def _mesaj_durum_guncelle(id, onay_id, yeni_durum):
    path = ROOT / "sohbetler" / id / "mesajlar.jsonl"
    if not path.exists():
        return
    with kilit(path.with_suffix(".kilit")):
        satirlar = []
        for line in path.read_text().splitlines():
            obj = json.loads(line)
            bk = obj.get("bekleyen_degisiklik")
            if isinstance(bk, dict) and bk.get("id") == onay_id:
                bk["durum"] = yeni_durum
                SEMA["sohbet-mesaji"].validate(obj)
            satirlar.append(json.dumps(obj, ensure_ascii=False))
        metin_yaz(path, "\n".join(satirlar) + "\n")


def olustur():
    id = uuid.uuid4().hex
    kayit = dict(id=id, zaman=simdi(), baslik="Şefle sohbet")
    yaz("sohbet", ROOT / "sohbetler" / id / "sohbet.json", kayit)
    return kayit


def oku(id):
    if not id.isalnum() or not (ROOT / "sohbetler" / id / "sohbet.json").exists():
        raise ValueError()
    p = ROOT / "sohbetler" / id / "mesajlar.jsonl"
    return [json.loads(line) for line in p.read_text().splitlines()] if p.exists() else []


async def durum():
    try:
        pr = await http(CV + "/profil")
    except Exception:
        pr = {"profil": None, "taslak": None}
    aktif = pr.get("taslak") or pr.get("profil") or _bos_profil()
    dolu, eksik = _profil_ozeti(aktif)
    t = json_oku(ROOT / "tercihler.json") or {}
    tercih_dolu = sum(1 for k, v in t.items() if k in TERCIH_AD and not _bos(v) and not (k == "vatandaslik" and v == "belirtilmedi"))
    profil_durumu = "taslak" if pr.get("taslak") else ("onayli" if pr.get("profil") else "yok")
    return dict(
        profil_durumu=profil_durumu,
        taslak_var=bool(pr.get("taslak")),
        dolu_bolumler=dolu,
        eksik_bolumler=eksik,
        tercih_dolu=tercih_dolu,
    )


async def _dosyalari_cikar(dosyalar):
    if not dosyalar:
        return [], []
    if not isinstance(dosyalar, list) or len(dosyalar) > MAKS_DOSYA:
        raise ValueError(f"En fazla {MAKS_DOSYA} dosya yüklenebilir")
    toplam_bayt = 0
    toplam_karakter = 0
    meta = []
    icerikler = []
    for d in dosyalar:
        if not isinstance(d, dict) or not isinstance(d.get("ad"), str) or not isinstance(d.get("veri"), str):
            raise ValueError("Geçersiz dosya biçimi")
        ad = Path(d["ad"]).name
        ext = Path(ad).suffix.lower()
        if ext not in IZINLI_UZANTI:
            raise ValueError("Desteklenmeyen dosya türü")
        ham = base64.b64decode(d["veri"], validate=True)
        if len(ham) > MAKS_DOSYA_BAYT:
            raise ValueError("Dosya 10 MB sınırını aşıyor")
        toplam_bayt += len(ham)
        if toplam_bayt > MAKS_TOPLAM_BAYT:
            raise ValueError("Toplam dosya boyutu 25 MB sınırını aşıyor")
        meta.append({"ad": ad, "boyut": len(ham)})
        cikan = await http(CV + "/metin", {"ad": ad, "veri": d["veri"]})
        metin = (cikan.get("metin") or "").strip()
        kisaltildi = False
        if len(metin) > MAKS_DOSYA_KARAKTER:
            metin = metin[:MAKS_DOSYA_KARAKTER]
            kisaltildi = True
        kalan = MAKS_TOPLAM_KARAKTER - toplam_karakter
        if kalan <= 0:
            metin = ""
            kisaltildi = True
        elif len(metin) > kalan:
            metin = metin[:kalan]
            kisaltildi = True
        toplam_karakter += len(metin)
        icerikler.append({"ad": ad, "metin": metin, "karakter": len(metin), "kisaltildi": kisaltildi})
    return meta, icerikler


async def _bekleyen_uygula(id, karar, s=None):
    bekleyen_yol = ROOT / "sohbetler" / id / "bekleyen.json"
    bekleyen = json_oku(bekleyen_yol)
    if not bekleyen:
        raise ValueError("Bekleyen değişiklik yok")
    if karar not in ("onayla", "vazgec"):
        raise ValueError("Geçersiz onay kararı")
    path = ROOT / "sohbetler" / id / "mesajlar.jsonl"
    taslak_guncellendi = False
    if karar == "onayla":
        if bekleyen.get("profil"):
            pr = await http(CV + "/profil")
            aktif = pr.get("taslak") or pr.get("profil") or _bos_profil()
            yeni_p, _, _, _ = _profil_birlestir(aktif, bekleyen["profil"], zorla=True)
            await http(CV + "/taslak", _profil_temizle_kaydetme(yeni_p))
            taslak_guncellendi = True
        if bekleyen.get("tercihler"):
            t = json_oku(ROOT / "tercihler.json") or {}
            yeni_t, _, _, _ = _tercih_birlestir(t, bekleyen["tercihler"], zorla=True)
            SEMA["tercihler"].validate(yeni_t)
            tercih(yeni_t)
        _mesaj_durum_guncelle(id, bekleyen["id"], "onaylandi")
        bekleyen_yol.unlink(missing_ok=True)
        ozet = ", ".join(c["etiket"] for c in bekleyen.get("degisiklikler", []))
        metin = f"Onayladığın değişiklikler kaydedildi ({ozet})."
        if taslak_guncellendi:
            metin += "\nProfil değişiklikleri taslak olarak kaydedildi; Aday profili ekranından kontrol edip onaylayabilirsin."
    else:
        _mesaj_durum_guncelle(id, bekleyen["id"], "reddedildi")
        bekleyen_yol.unlink(missing_ok=True)
        metin = "Tamam, önceden kayıtlı bilgilerin korundu; hiçbir değişiklik yapılmadı."
    sonuc = dict(zaman=simdi(), rol="sef", metin=metin)
    if s:
        sonuc.update(saglayici=s["saglayici"], model=s["model"])
    if taslak_guncellendi:
        sonuc["taslak_guncellendi"] = True
    satir("sohbet-mesaji", path, sonuc)
    return sonuc


async def onay_isle(id, karar):
    if not id.isalnum() or not (ROOT / "sohbetler" / id / "sohbet.json").exists():
        raise ValueError()
    async with sira:
        return await _bekleyen_uygula(id, karar)


async def konus(id, soru="", dosyalar=None):
    soru = (soru or "").strip()
    if not soru and not dosyalar:
        raise ValueError("Mesaj veya dosya gerekli")
    async with sira:
        gecmis = oku(id)
        path = ROOT / "sohbetler" / id / "mesajlar.jsonl"
        dosya_meta, dosya_icerik = await _dosyalari_cikar(dosyalar or [])
        kullanici_metin = soru or "Yüklenen dosyalardaki bilgileri çıkarıp profilimi ve tercihlerimi doldur."
        kullanici_kayit = dict(zaman=simdi(), rol="kullanici", metin=kullanici_metin)
        if dosya_meta:
            kullanici_kayit["dosyalar"] = dosya_meta
        satir("sohbet-mesaji", path, kullanici_kayit)

        # Bekleyen çakışma varken kullanıcı doğrudan metinle onay/vazgeç dediyse anında uygula
        bekleyen_yol = ROOT / "sohbetler" / id / "bekleyen.json"
        if not dosya_meta and bekleyen_yol.exists():
            kucuk = re.sub(r"[.!?,]+$", "", soru.replace("İ", "i").replace("I", "ı").lower()).strip()
            if kucuk in ONAY_SOZLERI or kucuk.startswith("onaylıyorum"):
                return await _bekleyen_uygula(id, "onayla")
            if kucuk in VAZGEC_SOZLERI:
                return await _bekleyen_uygula(id, "vazgec")

        s = sec(json_oku(ROOT / "ayarlar.json"), "sef")
        t = json_oku(ROOT / "tercihler.json") or {}
        try:
            pr = await http(CV + "/profil")
        except Exception:
            pr = {"profil": None, "taslak": None}
        aktif_profil = pr.get("taslak") or pr.get("profil") or _bos_profil()
        dolu_bolum, eksik_bolum = _profil_ozeti(aktif_profil)
        profil_onayli = bool(pr.get("profil") and pr["profil"].get("durum") == "onayli")
        taslak_var = bool(pr.get("taslak"))

        veri = dict(
            soru=kullanici_metin,
            dosyalar=dosya_icerik,
            gecmis=gecmis[-16:],
            mevcut_profil=aktif_profil,
            tercihler=t,
            profil_ozeti=dict(onayli=profil_onayli, taslak_var=taslak_var, dolu=dolu_bolum, eksik=eksik_bolum),
            bekleyen=sum(p["durum"] == "bekliyor" for p in json_oku(ONAY)),
        )
        x = await taban.calistir("sef", s, veri)
        tur, metin = x.get("tur", "bilgi"), x.get("yanit", "")
        if not isinstance(metin, str) or not metin.strip():
            raise ValueError()

        profil_yama = _profil_yamasi_temizle(x.get("profil"))
        tercih_yama = _tercih_yamasi_temizle(x.get("tercihler"))
        oto_kaydedilen = []
        cakisanlar = []
        bekleyen_profil = {}
        bekleyen_tercih = {}
        taslak_guncellendi = False

        if profil_yama:
            yeni_p, p_oto, p_cakisan, bekleyen_profil = _profil_birlestir(aktif_profil, profil_yama, zorla=False)
            if p_oto:
                await http(CV + "/taslak", _profil_temizle_kaydetme(yeni_p))
                aktif_profil = yeni_p
                taslak_guncellendi = True
                oto_kaydedilen.extend(p_oto)
            cakisanlar.extend(p_cakisan)

        if tercih_yama:
            yeni_t, t_oto, t_cakisan, bekleyen_tercih = _tercih_birlestir(t, tercih_yama, zorla=False)
            if t_oto:
                SEMA["tercihler"].validate(yeni_t)
                tercih(yeni_t)
                t = yeni_t
                oto_kaydedilen.extend(t_oto)
            cakisanlar.extend(t_cakisan)

        ek_notlar = []
        if oto_kaydedilen:
            ek_notlar.append("Otomatik doldurulup kaydedilenler: " + ", ".join(oto_kaydedilen[:12]) + ("..." if len(oto_kaydedilen) > 12 else ""))
            if taslak_guncellendi:
                _, yeni_eksik = _profil_ozeti(aktif_profil)
                if yeni_eksik:
                    ek_notlar.append("Boş kalan (isteğe bağlı) bölümler: " + ", ".join(yeni_eksik))
                ek_notlar.append("Profil bilgileri taslak olarak kaydedildi; Aday profili ekranından inceleyip onaylayabilirsin.")

        bekleyen_kayit = None
        if cakisanlar:
            onay_id = uuid.uuid4().hex[:12]
            bekleyen_kayit = dict(id=onay_id, durum="bekliyor", degisiklikler=cakisanlar)
            json_yaz(bekleyen_yol, dict(id=onay_id, profil=bekleyen_profil, tercihler=bekleyen_tercih, degisiklikler=cakisanlar))
            not_ekle("aday-tercihleri", "çelişki · " + kullanici_metin)
            ek_notlar.append("Önceden kayıtlı bazı bilgilerle çelişen değişiklikler bulundu. Aşağıdan onaylarsan güncellenecek, vazgeçersen mevcut hâli korunacak.")

        if tur == "ekip":
            not_ekle("ekip-talepleri", kullanici_metin)
        elif tur == "belirsiz":
            not_ekle("hedefler", "doğrulanmamış · " + kullanici_metin)
        elif tur == "calistir" and x.get("akis") in ("kesif-ve-hazirlama", "analiz"):
            if x["akis"] == "kesif-ve-hazirlama" and not profil_onayli:
                dolu_son, eksik_son = _profil_ozeti(aktif_profil)
                if taslak_var or taslak_guncellendi or dolu_son:
                    taslak_guncellendi = True
                    ek_notlar.append(
                        "İlan keşfine başlamak için önce Aday profili ekranından bekleyen profil taslağını onaylaman gerekiyor. "
                        "Onayladıktan sonra bana tekrar 'staj/ilan bul' demen yeterli."
                    )
                else:
                    eksik_yazi = ", ".join(eksik_son) if eksik_son else "Kişisel bilgiler, Eğitim, Beceriler"
                    ek_notlar.append(
                        "İlan keşfine başlamadan önce onaylı bir profiline ihtiyacım var. "
                        "Buraya CV’ni/belgelerini yükleyebilir ya da kısaca kendini, bölümünü ve becerilerini yazabilirsin; "
                        f"taslağı hemen hazırlayayım (şu an boş bölümler: {eksik_yazi})."
                    )
            else:
                metin += " " + basla(yurut, {"tur": x["akis"]})["id"]

        if ek_notlar:
            metin = metin.rstrip() + "\n\n" + "\n".join(ek_notlar)

        sonuc = dict(zaman=simdi(), rol="sef", metin=metin, saglayici=s["saglayici"], model=s["model"])
        if taslak_guncellendi:
            sonuc["taslak_guncellendi"] = True
        if bekleyen_kayit:
            sonuc["bekleyen_degisiklik"] = bekleyen_kayit
        satir("sohbet-mesaji", path, sonuc)
        return sonuc
