"""İsteğe bağlı yedek Apify bağlayıcısı (LinkedIn / Kariyer.net aktörleri, APIFY_TOKEN .env'den okunur)."""
from __future__ import annotations

import json
import os
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

AKTOR_DESEN = re.compile(r"^[A-Za-z0-9_.-]{1,60}[~/][A-Za-z0-9_.-]{1,80}$")


def _alan(kayit: dict[str, Any], *adlar: str) -> str:
    for ad in adlar:
        v = kayit.get(ad)
        if isinstance(v, str) and v.strip():
            return v.strip()
        if isinstance(v, dict):
            ic = v.get("name") or v.get("title") or v.get("text")
            if isinstance(ic, str) and ic.strip():
                return ic.strip()
    return ""


def ayristir(ogeler: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sonuc = []
    for x in (ogeler or [])[:250]:
        if not isinstance(x, dict):
            continue
        sirket = _alan(x, "company", "companyName", "company_name", "employer", "sirket", "firma")
        pozisyon = _alan(x, "title", "position", "jobTitle", "job_title", "pozisyon", "baslik")
        url = _alan(x, "url", "jobUrl", "job_url", "applyUrl", "link", "detailUrl")
        konum = _alan(x, "location", "city", "sehir", "konum", "place") or "Türkiye"
        metin = _alan(x, "description", "descriptionText", "jobDescription", "summary", "metin") or pozisyon
        if not sirket or not pozisyon or not url.startswith(("http://", "https://")):
            continue
        sonuc.append(dict(
            sirket=sirket,
            pozisyon=pozisyon,
            sehir=konum,
            ulke="Türkiye",
            url=url,
            metin=metin[:16000],
            kaynak="apify",
        ))
    return sonuc


def ara(aktorler: list[str], tercihler: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        return [], ["Apify yedek kaynak etkin, ancak .env içinde APIFY_TOKEN tanımlı değil"]
    gecerli = [a.strip().replace("/", "~") for a in (aktorler or [])[:5] if isinstance(a, str) and AKTOR_DESEN.match(a.strip())]
    if not gecerli:
        return [], ["Apify için Profil → Arama tercihleri bölümünde en az bir aktör kimliği girin"]
    sehir = ((tercihler.get("sehirler") or ["Ankara"])[0] or "Ankara").strip()
    poz = tercihler.get("pozisyon")
    sorgu = "yazılım staj" if poz != "yeni_mezun" else "junior yazılım"
    girdi = json.dumps({"keyword": sorgu, "query": sorgu, "search": sorgu, "location": sehir, "maxItems": 25}).encode()
    sonuc, durumlar = [], []
    for aktor in gecerli:
        url = f"https://api.apify.com/v2/acts/{aktor}/run-sync-get-dataset-items?timeout=45&memory=512"
        istek = Request(url, data=girdi, method="POST", headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        })
        try:
            with urlopen(istek, timeout=55) as yanit:
                ham = yanit.read(4_000_000)
            ogeler = json.loads(ham.decode("utf-8", errors="replace"))
            if isinstance(ogeler, list):
                sonuc.extend(ayristir(ogeler))
        except (HTTPError, URLError, OSError, ValueError):
            durumlar.append(f"Apify aktörü ({aktor}) yanıt vermedi")
    return sonuc, durumlar
