"""Açık Türkiye staj dizini için salt okunur, dar kapsamlı kaynak bağlantısı."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from . import stajlar
from .ortak import KullaniciHatasi

KAYNAK = "https://github.com/dreamworkhq/Tech-Internships-2027/blob/main/international/turkiye.md"
API = "https://api.github.com/repos/dreamworkhq/Tech-Internships-2027/contents/data/international-listings.json"
KAYNAK_KODU = stajlar.TURKIYE_DIZIN_KODU
AZAMI_YANIT = 3_000_000


def _ilan(satir: dict, tarih: str) -> dict | None:
    if satir.get("locationCountryCode") != "TR":
        return None
    alanlar = ("id", "company", "title", "location", "url")
    if any(not isinstance(satir.get(alan), str) or not satir[alan].strip() for alan in alanlar):
        return None
    kimlik, firma, unvan, sehir, url = (satir[alan].strip() for alan in alanlar)
    if any(len(deger) > sinir for deger, sinir in zip((kimlik, firma, unvan, sehir, url), (100, 160, 200, 200, 2000))):
        return None
    try:
        adres = urlsplit(stajlar.http_url(url))
    except (ValueError, KullaniciHatasi):
        return None
    if (adres.scheme != "https" or adres.netloc != "www.dreamworkhq.com"
            or adres.path.rstrip("/") != f"/job/{kimlik}"):
        return None
    aday = {
        "kaynak_site": KAYNAK_KODU, "kaynak_ilan_kimligi": kimlik, "sirket": firma,
        "pozisyon": unvan, "sehir": sehir, "ulke": "TR", "url": adres._replace(query="", fragment="").geturl(),
        "is_turu": None, "basvuru_kanali": "bilinmiyor",
        "metin": (
            f"{unvan} · {firma} · {sehir}\n"
            f"Kaynak: Dreamwork Türkiye staj dizini ({tarih}). Dizin tam ilan metnini sunmuyor. "
            "Güncelliği, başvuru kanalını ve yabancı öğrenci koşulunu kaynak bağlantısından teyit edin."
        ),
    }
    if not stajlar.yazilim_staji({**aday, "metin": ""}):
        return None
    aday["is_turu"] = "staj"
    return aday


def dizin_oku() -> tuple[list[dict], str]:
    istek = Request(API, headers={"Accept": "application/vnd.github.raw+json", "User-Agent": "KariyerOrkestra-V1"})
    try:
        with urlopen(istek, timeout=12) as yanit:
            govde = yanit.read(AZAMI_YANIT + 1)
        if len(govde) > AZAMI_YANIT:
            raise ValueError("kaynak boyutu")
        veri = json.loads(govde)
        if (not isinstance(veri, dict) or veri.get("scope") != "international"
                or not isinstance(veri.get("listings"), list) or not isinstance(veri.get("generatedAt"), str)):
            raise ValueError("dizin şeması")
        guncelleme = datetime.fromisoformat(veri["generatedAt"])
        if guncelleme.tzinfo is None or not -timedelta(hours=12) <= datetime.now(timezone.utc) - guncelleme <= timedelta(days=7):
            raise KullaniciHatasi("Türkiye staj dizininin güncelliği doğrulanamadı.")
    except HTTPError as hata:
        raise KullaniciHatasi(f"Türkiye staj dizini HTTP {hata.code} döndürdü.") from None
    except (URLError, OSError, ValueError):
        raise KullaniciHatasi("Türkiye staj dizini okunamadı. Kaynak erişimini ve CA yapılandırmasını kontrol edin.") from None
    tarih = guncelleme.date().isoformat()
    ilanlar = []
    for satir in veri["listings"]:
        if isinstance(satir, dict) and (ilan := _ilan(satir, tarih)):
            ilanlar.append(ilan)
    return ilanlar, tarih


def ara(depo) -> str:
    ilanlar, tarih = dizin_oku()
    notlar = [
        f"Dreamwork Türkiye staj dizini · {tarih}",
        f"Dizinin Türkiye bölümünde başlığa göre {len(ilanlar)} yazılım stajı adayı.",
        f"Kaynak: {KAYNAK}",
    ]
    adet = stajlar.kaydet(depo, ilanlar, "anlik", notlar)
    return f"Türkiye staj dizini ({tarih}) okundu. {len(ilanlar)} aday bulundu, {adet} yeni ilan kaydedildi."
