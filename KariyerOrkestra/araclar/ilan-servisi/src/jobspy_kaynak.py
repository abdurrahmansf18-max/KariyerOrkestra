"""Hesapsız açık LinkedIn / Indeed araması (python-jobspy, izole alt süreç)."""
from __future__ import annotations

import json
import subprocess
import sys
from typing import Any

ALT_SUREC_KODU = """
import json, sys
from jobspy import scrape_jobs

girdi = json.loads(sys.stdin.read())
sorgular = girdi.get("sorgular") or [girdi["sorgu"]]
gorulen = set()
kayitlar = []
for sorgu in sorgular:
    try:
        df = scrape_jobs(
            site_name=["linkedin", "indeed"],
            search_term=sorgu,
            location=girdi["konum"],
            results_wanted=min(int(girdi.get("adet", 18)), 25),
            hours_old=720,
            country_indeed="Turkey",
            linkedin_fetch_description=True,
        )
    except Exception:
        continue
    if df is not None and not df.empty:
        for row in df.fillna("").to_dict(orient="records"):
            url = str(row.get("job_url") or row.get("job_url_direct") or "").strip()
            if not url or url in gorulen:
                continue
            gorulen.add(url)
            kayitlar.append({
                "sirket": str(row.get("company") or "").strip(),
                "pozisyon": str(row.get("title") or "").strip(),
                "sehir": str(row.get("location") or "").strip(),
                "ulke": "Türkiye",
                "url": url,
                "metin": str(row.get("description") or row.get("title") or "").strip()[:16000],
                "kaynak": "jobspy",
            })
    if len(kayitlar) >= 6:
        break
print(json.dumps(kayitlar, ensure_ascii=False))
"""


def ayristir(kayitlar: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sonuc = []
    for k in kayitlar:
        sirket = (k.get("sirket") or "").strip()
        pozisyon = (k.get("pozisyon") or "").strip()
        url = (k.get("url") or "").strip()
        if not sirket or not pozisyon or not url.startswith(("http://", "https://")):
            continue
        sonuc.append(dict(
            sirket=sirket,
            pozisyon=pozisyon,
            sehir=(k.get("sehir") or "Türkiye").strip(),
            ulke=(k.get("ulke") or "Türkiye").strip(),
            url=url,
            metin=((k.get("metin") or pozisyon).strip())[:16000],
            kaynak="jobspy",
        ))
    return sonuc


def ara(tercihler: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    sehir = ((tercihler.get("sehirler") or ["Ankara"])[0] or "Ankara").strip()
    poz = tercihler.get("pozisyon")
    temel = ["junior software developer", "yazilim gelistirici junior"] if poz == "yeni_mezun" else ["software intern", "yazilim stajyer"]
    roller = tercihler.get("roller") or []
    sorgular = []
    if roller:
        sorgular.append(f"{roller[0]} {'junior' if poz == 'yeni_mezun' else 'intern'}")
    for q in temel:
        if q not in sorgular:
            sorgular.append(q)
    try:
        proc = subprocess.run(
            [sys.executable, "-c", ALT_SUREC_KODU],
            input=json.dumps({"sorgu": sorgular[0], "sorgular": sorgular, "konum": f"{sehir}, Turkey", "adet": 18}),
            capture_output=True, text=True, timeout=90,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return [], ["LinkedIn/Indeed açık araması (JobSpy) şu an yanıt vermedi veya hız sınırına takıldı"]
        return ayristir(json.loads(proc.stdout)), []
    except (subprocess.TimeoutExpired, OSError, ValueError):
        return [], ["LinkedIn/Indeed açık araması (JobSpy) zaman aşımına uğradı"]
