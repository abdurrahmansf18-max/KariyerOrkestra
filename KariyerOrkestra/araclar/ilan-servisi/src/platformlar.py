"""Resmî salt okunur açık ilan panosu bağlayıcıları (Lever, Greenhouse, Ashby, Workable, Remotive)."""
from __future__ import annotations

import json
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from ortak import KullaniciHatasi
from . import stajlar

SLUG = re.compile(r"^[A-Za-z0-9_.-]{1,80}$")
AJAN = {"User-Agent": "KariyerOrkestra/2.0 (salt-okunur-ilan-kesfi)", "Accept": "application/json"}


def _duz_metin(html_metin: str) -> str:
    if not html_metin:
        return ""
    ayristirici = stajlar._IlanMetni()
    ayristirici.feed(html_metin)
    return "\n".join(s.strip() for s in "".join(ayristirici.parcalar).splitlines() if s.strip())[:16000]


def _json_al(url: str, timeout: int = 18) -> Any:
    istek = Request(url, headers=AJAN)
    with urlopen(istek, timeout=timeout) as yanit:
        ham = yanit.read(4_000_000)
    return json.loads(ham.decode("utf-8", errors="replace"))


def pano_coz(pano_url: str) -> tuple[str, str]:
    adres = urlsplit((pano_url or "").strip())
    host = adres.netloc.lower()
    slug = adres.path.strip("/")
    if adres.scheme != "https" or not SLUG.match(slug):
        raise KullaniciHatasi("Geçerli bir HTTPS kariyer panosu bağlantısı girin.")
    if host in {"jobs.lever.co", "jobs.eu.lever.co"}:
        return "lever", pano_url.strip()
    if host in {"boards.greenhouse.io", "job-boards.greenhouse.io", "job-boards.eu.greenhouse.io"}:
        return "greenhouse", slug
    if host == "jobs.ashbyhq.com":
        return "ashby", slug
    if host == "apply.workable.com":
        return "workable", slug
    raise KullaniciHatasi("Desteklenen panolar: Lever, Greenhouse, Ashby, Workable.")


def greenhouse_ayristir(veri: dict[str, Any], sirket: str) -> list[dict[str, Any]]:
    sonuc = []
    for j in (veri.get("jobs") or [])[:400]:
        baslik = (j.get("title") or "").strip()
        url = (j.get("absolute_url") or "").strip()
        if not baslik or not url:
            continue
        konum = ((j.get("location") or {}).get("name") or "").strip()
        metin = _duz_metin(j.get("content") or "") or baslik
        sonuc.append(dict(sirket=sirket, pozisyon=baslik, sehir=konum, ulke="", url=url, metin=metin, kaynak="greenhouse"))
    return sonuc


def ashby_ayristir(veri: dict[str, Any], sirket: str) -> list[dict[str, Any]]:
    sonuc = []
    for j in (veri.get("jobs") or [])[:400]:
        baslik = (j.get("title") or "").strip()
        url = (j.get("jobUrl") or j.get("applyUrl") or "").strip()
        if not baslik or not url:
            continue
        konum = (j.get("location") or "").strip()
        if j.get("isRemote") and "remote" not in konum.lower():
            konum = f"{konum} (Remote)".strip()
        metin = (j.get("descriptionPlain") or _duz_metin(j.get("descriptionHtml") or "") or baslik)[:16000]
        sonuc.append(dict(sirket=sirket, pozisyon=baslik, sehir=konum, ulke="", url=url, metin=metin, kaynak="ashby"))
    return sonuc


def workable_ayristir(veri: dict[str, Any], sirket: str) -> list[dict[str, Any]]:
    sonuc = []
    for j in (veri.get("jobs") or [])[:400]:
        baslik = (j.get("title") or "").strip()
        url = (j.get("url") or j.get("application_url") or "").strip()
        if not baslik or not url:
            continue
        parcalar = [j.get("city") or "", j.get("country") or ""]
        konum = ", ".join(p for p in parcalar if p) or ("Remote" if j.get("telecommuting") else "")
        metin = _duz_metin(j.get("description") or "") or baslik
        sonuc.append(dict(sirket=sirket, pozisyon=baslik, sehir=konum, ulke=j.get("country") or "", url=url, metin=metin, kaynak="workable"))
    return sonuc


def remotive_ayristir(veri: dict[str, Any]) -> list[dict[str, Any]]:
    sonuc = []
    for j in (veri.get("jobs") or [])[:300]:
        baslik = (j.get("title") or "").strip()
        url = (j.get("url") or "").strip()
        sirket = (j.get("company_name") or "").strip()
        if not baslik or not url or not sirket:
            continue
        konum = (j.get("candidate_required_location") or "Remote").strip()
        metin = _duz_metin(j.get("description") or "") or baslik
        sonuc.append(dict(sirket=sirket, pozisyon=baslik, sehir=konum, ulke="Remote", url=url, metin=metin, kaynak="remotive"))
    return sonuc


def remotive_ilanlari() -> tuple[list[dict[str, Any]], list[str]]:
    try:
        veri = _json_al("https://remotive.com/api/remote-jobs?category=software-dev")
        return remotive_ayristir(veri), []
    except (HTTPError, URLError, OSError, ValueError):
        return [], ["Remotive açık API şu an erişilemedi"]


def panolari_ara(panolar: list[list[str]]) -> tuple[list[dict[str, Any]], list[str]]:
    sonuc: list[dict[str, Any]] = []
    durumlar: list[str] = []
    gorulen: set[str] = set()
    for satir in panolar[:40]:
        if not isinstance(satir, (list, tuple)) or len(satir) < 2:
            continue
        url, sirket = str(satir[0]).strip(), str(satir[1]).strip()
        if not url or not sirket or url in gorulen:
            continue
        gorulen.add(url)
        try:
            tur, hedef = pano_coz(url)
            if tur == "lever":
                liste, ok = stajlar.lever_ilanlari(hedef, sirket)
                if not ok:
                    durumlar.append(f"{sirket} (Lever) erişilemedi")
                else:
                    for item in liste:
                        item["kaynak"] = "lever"
                    sonuc.extend(liste)
            elif tur == "greenhouse":
                veri = _json_al(f"https://boards-api.greenhouse.io/v1/boards/{hedef}/jobs?content=true")
                sonuc.extend(greenhouse_ayristir(veri, sirket))
            elif tur == "ashby":
                veri = _json_al(f"https://api.ashbyhq.com/posting-api/job-board/{hedef}")
                sonuc.extend(ashby_ayristir(veri, sirket))
            elif tur == "workable":
                veri = _json_al(f"https://apply.workable.com/api/v1/widget/accounts/{hedef}")
                sonuc.extend(workable_ayristir(veri, sirket))
        except (KullaniciHatasi, HTTPError, URLError, OSError, ValueError):
            durumlar.append(f"{sirket} panosu okunamadı")
    return sonuc, durumlar
