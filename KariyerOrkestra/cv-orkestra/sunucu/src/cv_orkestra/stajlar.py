"""V1 staj arama kuralları ve herkese açık iş panosu bağlantısı."""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from . import ilanlar
from .ortak import KullaniciHatasi, sadelestir, sha256_metin

ALAN = re.compile(
    r"\b(?:yazilim|software|developer|gelistirici|backend|back end|frontend|front end|full ?stack|"
    r"programlama|bilisim|bilgisayar|computer science|game dev|oyun|web|mobil|mobile|android|ios|"
    r"devops|sre|cloud|bulut|siber|cybersecurity|cyber security|security engineering|qa|test otomasyon\w*|"
    r"quality assurance|veri|data|analytics|business intelligence|is zekasi|power platform|"
    r"yapay zeka|artificial intelligence|machine learning|ml|ai|"
    r"gomulu|embedded|firmware|robotik|robotics|developer experience|sap|erp|otomasyon)\b"
)
STAJ = re.compile(r"\b(?:staj\w*|intern|internship|trainee|work experience student)\b")
UZMAN = re.compile(r"\b(?:senior|staff engineer|principal|tech lead|lead developer|kidemli|uzman|yonetici|manager|director|sr)\b")
DENEYIM = re.compile(
    r"\b(?:en az|minimum|at least)\s+(?:[2-9]|[1-9]\d)\+?\s*(?:yil|years?)\b|"
    r"\b(?:[2-9]|[1-9]\d)\s+(?:yil|years?)\s+(?:deneyim|tecrube|of experience|experience)\b"
)
KISIT = re.compile(
    r"\b(?:yalnizca|sadece)\s+(?:t c|tc|turkiye cumhuriyeti|turk)\s+vatandas\w*|"
    r"\b(?:t c|tc|turkiye cumhuriyeti|turk)\s+vatandas\w*\s+(?:olmak|olmasi|olman|sarti|zorunlu|gerekl\w*)|"
    r"\b(?:turkish citizens? only|only turkish citizens?|turkish citizenship (?:is )?required|"
    r"must (?:be a turkish citizen|hold turkish citizenship)|"
    r"yabanci (?:uyruklu )?(?:aday|ogrenci)\w* kabul edilme[sz]|"
    r"(?:foreign|international) (?:students?|applicants?) (?:are )?not (?:eligible|accepted))\b"
)
ALAN_DISI_BASLIK = re.compile(
    r"\b(?:human resources|insan kaynaklari|muhasebe|accounting|pazarlama|marketing|sales|satis|"
    r"legal|hukuk|tedarik|procurement|logistics|lojistik)\b"
)
KABUL = re.compile(
    r"\b(?:yabanci (?:uyruklu )?(?:aday|ogrenci)\w* basvuru yapabilir|"
    r"yabanci (?:uyruklu )?(?:aday|ogrenci)\w* kabul (?:edilir|edilmektedir)|"
    r"(?:foreign|international) (?:students?|applicants?) (?:are welcome|are eligible|can apply)|"
    r"(?:turkish citizenship|vatandaslik) (?:is not required|zorunlu degil\w*))\b"
)
IZIN = re.compile(r"\b(?:work authori[sz]ation|work permit|calisma izni|visa sponsorship|vize sponsorlugu)\b")
YUMUSATMA = re.compile(r"\b(?:tercih|preferred|a plus|avantaj|zorunlu degil\w*|not required)\b")
TURKIYE = frozenset(
    """adana adiyaman afyon afyonkarahisar agri aksaray amasya ankara antalya ardahan artvin aydin
    balikesir bartin batman bayburt bilecik bingol bitlis bolu burdur bursa canakkale cankiri corum
    denizli diyarbakir duzce edirne elazig erzincan erzurum eskisehir gaziantep giresun gumushane
    hakkari hatay igdir isparta istanbul izmir kahramanmaras karabuk karaman kars kastamonu kayseri
    kilis kirikkale kirklareli kirsehir kocaeli konya kutahya malatya manisa mardin mersin mugla mus
    nevsehir nigde ordu osmaniye rize sakarya samsun sanliurfa siirt sinop sirnak sivas tekirdag
    tokat trabzon tunceli usak van yalova yozgat zonguldak turkey turkiye""".split()
)
LEVER_ANA_MAKINE = {"jobs.lever.co": "api.lever.co", "jobs.eu.lever.co": "api.eu.lever.co"}
LEVER_SAYFA = 100
LEVER_EN_COK = 500
TURKIYE_DIZIN_KODU = "dreamwork-tr"

AJAN_NOTU_SQL = """
CREATE TABLE IF NOT EXISTS web_ilan_ajan_notu (
    ilan_id INTEGER PRIMARY KEY REFERENCES ilan(id) ON DELETE CASCADE,
    metin_sha256 TEXT NOT NULL,
    kosul TEXT NOT NULL CHECK(kosul IN ('acik','kisit','teyit')),
    kanit TEXT NOT NULL
);
"""


def kelimeler(metin: str) -> str:
    metin = metin.lower().replace("i\u0307", "i").replace("c++", " cpp ").replace("c#", " csharp ")
    return sadelestir(metin).replace("-", " ")


def cumleler(metin: str) -> list[str]:
    return [bolum.strip() for bolum in re.split(r"(?<=[!?])\s+|(?<=[a-zçğıöşü]{2}\.)\s+|\n+", metin, flags=re.I)
            if bolum.strip()]


def kosul(metin: str) -> tuple[str, str]:
    bulgular = [(kelimeler(cumle), cumle[:350]) for cumle in cumleler(metin)]
    for cumle, kanit in bulgular:
        if KISIT.search(cumle) and not YUMUSATMA.search(cumle):
            return "kisit", kanit
    for cumle, kanit in bulgular:
        if IZIN.search(cumle):
            return "teyit", kanit
    for cumle, kanit in bulgular:
        if KABUL.search(cumle):
            return "acik", kanit
    return "teyit", ""


def yazilim_staji(ilan: dict) -> bool:
    baslik = kelimeler(ilan["pozisyon"])
    if UZMAN.search(baslik) or not (ilan.get("is_turu") == "staj" or STAJ.search(baslik)):
        return False
    metin = ilan.get("metin") or ""
    if any(DENEYIM.search(kelimeler(cumle)) and not YUMUSATMA.search(kelimeler(cumle))
           for cumle in cumleler(metin)):
        return False
    if ALAN.search(baslik):
        return True
    return not ALAN_DISI_BASLIK.search(baslik) and bool(ALAN.search(kelimeler(metin)))


def turkiye_ilani(ilan: dict) -> bool:
    sehir = set(kelimeler(ilan.get("sehir") or "").split())
    ulke = kelimeler(ilan.get("ulke") or "")
    return bool(sehir.intersection(TURKIYE) or ulke in {"tr", "turkey", "turkiye"})


def http_url(deger: str) -> str:
    if not deger:
        return ""
    try:
        adres = urlsplit(deger)
        if (adres.scheme in {"http", "https"} and adres.hostname and not adres.username
                and not adres.password and not any(harf.isspace() for harf in deger)):
            return deger
    except ValueError:
        pass
    raise KullaniciHatasi("Kaynak bağlantısı geçerli bir HTTP veya HTTPS adresi olmalı.")


def son_basvuru_tarihi(deger: str | None) -> str | None:
    if deger is None or deger == "":
        return None
    try:
        tarih = date.fromisoformat(deger).isoformat()
    except (ValueError, TypeError):
        tarih = None
    if tarih is None or tarih != deger:
        raise KullaniciHatasi("Son başvuru tarihi YYYY-AA-GG biçiminde geçerli bir tarih olmalı.")
    return tarih


def lever_kaynagi(pano: str) -> tuple[str, str]:
    try:
        adres = urlsplit(pano)
        site = adres.path.strip("/")
        sunucu = LEVER_ANA_MAKINE.get(adres.netloc.lower())
        if adres.scheme == "https" and sunucu and re.fullmatch(r"[A-Za-z0-9_-]{1,65}", site):
            return sunucu, site
    except ValueError:
        pass
    raise KullaniciHatasi("Lever şirket panosunun HTTPS bağlantısını girin.")


class _IlanMetni(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parcalar = []

    def handle_starttag(self, tag, attrs):
        if tag in {"li", "p", "br"}:
            self.parcalar.append("\n")

    def handle_data(self, data):
        self.parcalar.append(data)


def _lever_metin(ilan: dict) -> str:
    parcalar = [str(ilan.get(alan) or "") for alan in ("descriptionPlain", "additionalPlain")]
    for bolum in ilan.get("lists") or []:
        if not isinstance(bolum, dict):
            continue
        parser = _IlanMetni()
        parser.feed(str(bolum.get("content") or ""))
        parcalar.extend([str(bolum.get("text") or ""), "".join(parser.parcalar)])
    return "\n".join(parcalar).strip()


def lever_ilanlari(pano: str, sirket: str) -> tuple[list[dict], bool]:
    sunucu, site = lever_kaynagi(pano)
    sonuc = []
    for baslangic in range(0, LEVER_EN_COK, LEVER_SAYFA):
        sorgu = urlencode({"limit": LEVER_SAYFA, "skip": baslangic, "mode": "json"})
        istek = Request(f"https://{sunucu}/v0/postings/{site}?{sorgu}", headers={"Accept": "application/json"})
        with urlopen(istek, timeout=6) as yanit:
            veri = yanit.read(8_000_001)
        if len(veri) > 8_000_000:
            raise KullaniciHatasi("İlan kaynağının yanıtı beklenenden büyük.")
        sayfa = json.loads(veri)
        if not isinstance(sayfa, list):
            raise KullaniciHatasi("İlan kaynağı beklenen biçimde yanıt vermedi.")
        for ilan in sayfa:
            if not isinstance(ilan, dict) or not ilan.get("id") or not ilan.get("text"):
                continue
            alanlar = ilan.get("categories") or {}
            konumlar = alanlar.get("allLocations") or [alanlar.get("location") or ""]
            ekip = alanlar.get("team") or alanlar.get("department") or ""
            metin = _lever_metin(ilan)
            try:
                kaynak_url = http_url(str(ilan.get("hostedUrl") or ""))
                basvuru_url = http_url(str(ilan.get("applyUrl") or ""))
            except KullaniciHatasi:
                continue
            konum = ", ".join(konum for konum in konumlar if isinstance(konum, str))
            kayit = {
                "sirket": sirket, "pozisyon": str(ilan["text"]),
                "url": kaynak_url,
                "basvuru_adresi": basvuru_url,
                "basvuru_kanali": "form", "sehir": konum or None, "ulke": ilan.get("country"),
                "kaynak_site": f"lever:{site.lower()}", "kaynak_ilan_kimligi": str(ilan["id"]),
                "is_turu": "staj" if STAJ.search(kelimeler(str(alanlar.get("commitment") or ""))) else None,
                "metin": metin.strip() or f"{ilan['text']}\n{ekip}".strip(),
            }
            if turkiye_ilani(kayit) and yazilim_staji({**kayit, "metin": f"{ekip}\n{kayit['metin']}"}):
                sonuc.append({**kayit, "is_turu": "staj"})
        if len(sayfa) < LEVER_SAYFA:
            return sonuc, False
    return sonuc, True


def kaynaklari_ara(kaynaklar: list[tuple[str, str]]) -> tuple[list[dict], list[str], int]:
    bulunan, durumlar, erisilen = [], [], 0
    if not kaynaklar:
        return bulunan, durumlar, erisilen
    with ThreadPoolExecutor(max_workers=min(4, len(kaynaklar))) as havuz:
        isler = [(sirket, havuz.submit(lever_ilanlari, pano, sirket)) for pano, sirket in kaynaklar]
        for sirket, islem in isler:
            try:
                ilanlar, sinir = islem.result()
            except HTTPError as hata:
                durumlar.append(f"{sirket}: HTTP {hata.code}.")
            except (URLError, OSError, ValueError, KullaniciHatasi):
                durumlar.append(f"{sirket}: Kaynaktan ilan alınamadı.")
            else:
                erisilen += 1
                bulunan.extend(ilanlar)
                durumlar.append(f"{sirket}: {len(ilanlar)} uygun ilan" + (" (ilk 500 kayıt tarandı)." if sinir else "."))
    return bulunan, durumlar, erisilen


def kaydet(depo, adaylar: list[dict], tur: str, notlar: list[str]) -> int:
    arama_id = ilanlar.arastirma_baslat(depo, tur, {"konumlar": ["Ankara", "Türkiye"], "is_turu": "staj"})["arastirma_id"]
    adet = 0
    if adaylar:
        sonuc = ilanlar.ilanlari_kaydet(depo, arama_id, adaylar, son_tarihi_guncelle=True)
        adet = sum(ilan["yeni"] for ilan in sonuc["ilanlar"])
    ilanlar.arastirma_bitir(depo, arama_id, "## Yazılım stajı araştırması\n\n" + "\n".join(f"- {satir}" for satir in notlar))
    return adet


def liste(depo) -> list[dict]:
    tablo = depo.db.execute(
        "SELECT i.id,sirket,pozisyon,sehir,ulke,is_turu,url,metin,kaynak_site,son_basvuru_tarihi,"
        "  n.kosul AS ajan_kosul,n.kanit AS ajan_kanit,n.metin_sha256 AS ajan_sha "
        "FROM ilan i LEFT JOIN web_ilan_ajan_notu n ON n.ilan_id=i.id "
        "WHERE durum='aktif' AND (son_basvuru_tarihi IS NULL OR date(son_basvuru_tarihi) >= date('now','localtime'))"
    )
    sonuc = []
    for satir in tablo:
        ilan = dict(satir)
        # Dizin ilan açıklaması sunmaz. Konum veya kaynak adını yazılım alanı kanıtı sayma.
        siniflandirma = {**ilan, "metin": ""} if ilan["kaynak_site"] == TURKIYE_DIZIN_KODU else ilan
        if not (turkiye_ilani(ilan) and yazilim_staji(siniflandirma)):
            continue
        try:
            ilan["url"] = http_url(ilan["url"] or "")
        except KullaniciHatasi:
            ilan["url"] = ""
        ilan["kosul"], ilan["kanit"] = kosul(ilan["metin"])
        ilan["ankara"] = "ankara" in kelimeler(ilan["sehir"] or "").split()
        if ilan["ajan_sha"] != sha256_metin(ilan["metin"]):
            ilan["ajan_kosul"] = ilan["ajan_kanit"] = None
        sonuc.append(ilan)
    return sorted(sonuc, key=lambda ilan: (
        not ilan["ankara"],
        kelimeler(ilan["sirket"]), kelimeler(ilan["pozisyon"]), ilan["id"],
    ))


def arastirma_gorevi() -> str:
    from pathlib import Path

    return (Path(__file__).with_name("v1_rolleri") / "ilan-arastirma.md").read_text(encoding="utf-8")


def adaylari_aktar(depo, metin: str) -> tuple[int, int]:
    try:
        liste = json.loads(metin)
    except ValueError as hata:
        raise KullaniciHatasi("İlan listesi geçerli bir JSON dizisi olmalı.") from hata
    if not isinstance(liste, list) or not 1 <= len(liste) <= 35:
        raise KullaniciHatasi("Bir aktarımda 1 ile 35 arasında ilan verin.")
    alanlar = {"sirket": 160, "pozisyon": 160, "sehir": 160, "url": 2000, "metin": 5000}
    adaylar, elenen = [], 0
    for sira, kayit in enumerate(liste, start=1):
        if (not isinstance(kayit, dict) or not alanlar.keys() <= kayit.keys()
                or kayit.keys() - alanlar.keys() - {"son_basvuru_tarihi"}):
            raise KullaniciHatasi(f"{sira}. ilanın alanları görev dosyasındaki biçimde olmalı.")
        if any(not isinstance(kayit[alan], str) or not 0 < len(kayit[alan].strip()) <= sinir
               for alan, sinir in alanlar.items()):
            raise KullaniciHatasi(f"{sira}. ilanın zorunlu alanlarını ve uzunluklarını kontrol edin.")
        aday = {alan: kayit[alan].strip() for alan in alanlar}
        aday["url"] = http_url(aday["url"])
        aday["son_basvuru_tarihi"] = son_basvuru_tarihi(kayit.get("son_basvuru_tarihi"))
        if not (turkiye_ilani(aday) and yazilim_staji(aday)):
            elenen += 1
            continue
        adaylar.append({**aday, "is_turu": "staj"})
    if not adaylar:
        return 0, elenen
    return kaydet(depo, adaylar, "manuel", ["Dış araştırma aracıyla derlenen, kullanıcının içe aktardığı ilanlar."]), elenen


def degerlendirme_gorevi(ilan: dict) -> str:
    from pathlib import Path

    girdi = json.dumps({alan: ilan[alan] for alan in ("id", "sirket", "pozisyon", "metin")},
                       ensure_ascii=False, indent=2).replace(chr(96), r"\u0060")
    sinir = chr(96) * 3
    rol = (Path(__file__).with_name("v1_rolleri") / "ilan-degerlendirme.md").read_text(encoding="utf-8")
    return f"{rol}\n\nGirdi:\n\n{sinir}json\n{girdi}\n{sinir}\n"


def ajan_notu(depo, ilan: dict, yanit: str) -> None:
    try:
        veri = json.loads(yanit)
    except ValueError as hata:
        raise KullaniciHatasi("İlan değerlendirmesi geçerli JSON olmalı.") from hata
    if (not isinstance(veri, dict) or set(veri) != {"ilan_id", "durum", "kanit"} or veri["ilan_id"] != ilan["id"]
            or not isinstance(veri["durum"], str) or veri["durum"] not in {"acik", "kisit", "teyit"}
            or not isinstance(veri["kanit"], str) or len(veri["kanit"]) > 350):
        raise KullaniciHatasi("İlan değerlendirmesi beklenen ilan ve alanlarla eşleşmiyor.")
    kanit = veri["kanit"].strip()
    if (kanit and kanit not in ilan["metin"]) or (not kanit and veri["durum"] != "teyit"):
        raise KullaniciHatasi("Dayanak, ilan metninden değiştirilmeden alınmalı.")
    # Ajan görüşü, kaynakta açıkça görülen koşulu geçersiz kılmaz.
    with depo.islem() as db:
        db.execute("INSERT INTO web_ilan_ajan_notu(ilan_id,metin_sha256,kosul,kanit) VALUES (?,?,?,?) "
                   "ON CONFLICT(ilan_id) DO UPDATE SET metin_sha256=excluded.metin_sha256,"
                   "kosul=excluded.kosul,kanit=excluded.kanit",
                   (ilan["id"], sha256_metin(ilan["metin"]), veri["durum"], kanit))
