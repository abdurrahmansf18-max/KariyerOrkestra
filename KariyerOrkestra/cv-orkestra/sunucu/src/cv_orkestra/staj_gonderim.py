"""Tek başvuruluk web onayı ve isteğe bağlı, yetkili Lever form gönderimi."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
from dataclasses import dataclass, field
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from . import profil, staj_cv, stajlar
from .depo import durum_degistir_db
from .ortak import KullaniciHatasi, sha256_metin, simdi

GONDERILEBILIR = ("hazirlaniyor", "incelemede", "gonderim_hatasi")
KESIN_RET = {400, 401, 403, 404, 405, 410, 413, 415, 422, 429}
LEVER_ILAN_KIMLIGI = re.compile(r"[\w-]{1,100}", re.ASCII)

SCHEMA = """
CREATE TABLE IF NOT EXISTS web_basvuru_deneme (
    id INTEGER PRIMARY KEY,
    basvuru_id INTEGER NOT NULL REFERENCES basvuru(id) ON DELETE CASCADE,
    belge_id INTEGER NOT NULL REFERENCES belge(id),
    paket_sha256 TEXT NOT NULL,
    baslangic TEXT NOT NULL,
    bitis TEXT,
    sonuc TEXT NOT NULL CHECK(sonuc IN ('deneniyor','basarili','reddedildi','belirsiz')),
    teyit TEXT
);
"""
INDEX = """
CREATE UNIQUE INDEX IF NOT EXISTS web_basvuru_etkin ON web_basvuru_deneme(basvuru_id)
WHERE sonuc IN ('deneniyor','basarili','belirsiz');
"""


@dataclass(frozen=True)
class Lever:
    pano: str
    sunucu: str
    site: str
    anahtar: str = field(repr=False)
    dogrulanan_ilanlar: frozenset[str]

    @classmethod
    def ortamdan(cls):
        pano = os.environ.get("CVO_LEVER_APPLY_BOARD", "").strip()
        anahtar = os.environ.get("CVO_LEVER_APPLY_KEY", "").strip()
        ilanlar = os.environ.get("CVO_LEVER_APPLY_POSTINGS", "").split(",")
        dogrulanan = frozenset(kimlik.strip() for kimlik in ilanlar if kimlik.strip())
        if not (pano and anahtar and dogrulanan):
            return None
        if not all(LEVER_ILAN_KIMLIGI.fullmatch(kimlik) for kimlik in dogrulanan):
            raise KullaniciHatasi("CVO_LEVER_APPLY_POSTINGS virgülle ayrılmış geçerli Lever ilan kimlikleri içermeli.")
        sunucu, site = stajlar.lever_kaynagi(pano)
        return cls(pano, sunucu, site, anahtar, dogrulanan)

    def hedef(self, ilan: dict) -> str | None:
        kimlik = ilan.get("kaynak_ilan_kimligi") or ""
        if ilan.get("kaynak_site") != f"lever:{self.site.lower()}" or kimlik not in self.dogrulanan_ilanlar:
            return None
        resmi = f"{self.pano.rstrip('/')}/{kimlik}/apply"
        aday = ilan.get("basvuru_adresi") or ""
        adres = urlsplit(aday)
        if adres.geturl().rstrip("/") != resmi:
            return None
        return resmi


class YonlendirmeYok(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        return None


def hazirla(depo) -> None:
    with depo.islem() as db:
        db.execute(SCHEMA)
        db.execute(INDEX)


def son_durum(depo, basvuru_id: int | None) -> dict | None:
    if basvuru_id is None:
        return None
    with depo.islem() as db:
        eski = db.execute(
            "SELECT id FROM web_basvuru_deneme WHERE basvuru_id=? AND sonuc='deneniyor' "
            "AND datetime(baslangic) < datetime('now','-3 minutes')", (basvuru_id,),
        ).fetchone()
        if eski:
            db.execute("UPDATE web_basvuru_deneme SET sonuc='belirsiz',bitis=? WHERE id=?", (simdi(), eski["id"]))
            durum_degistir_db(db, basvuru_id, "sonuc_belirsiz", "Web isteği kesin sonuç vermeden kesildi")
        satir = db.execute(
            "SELECT sonuc,baslangic,bitis,teyit FROM web_basvuru_deneme WHERE basvuru_id=? ORDER BY id DESC LIMIT 1",
            (basvuru_id,),
        ).fetchone()
    return dict(satir) if satir else None


def paket_olustur(depo, ilan_id: int, kanal: Lever | None) -> dict | None:
    if kanal is None:
        return None
    ilan = staj_cv.ilan_getir(depo, ilan_id)
    hedef = kanal.hedef(ilan)
    belge = staj_cv.son_cv(depo, ilan_id)
    if not hedef or not belge or belge["kritik_sorun"]:
        return None
    basvuru = basvuruyu_oku(depo, belge["basvuru_id"])
    if basvuru["durum"] not in GONDERILEBILIR or basvuru["kanal"] != "form":
        return None
    kisi = profil.guncel_profil(depo)
    if basvuru["profil_surumu"] != kisi["profil_surumu"]:
        return None
    bilgiler = kisi["kisisel"]
    if not (bilgiler.get("ad_soyad") and bilgiler.get("eposta")):
        return None
    onceki = depo.db.execute("SELECT max(id) FROM web_basvuru_deneme WHERE basvuru_id=?", (belge["basvuru_id"],)).fetchone()[0]
    return {
        "onceki_deneme": onceki, "ilan_id": ilan_id, "basvuru_id": belge["basvuru_id"], "belge_id": belge["id"],
        "belge_adi": "KariyerOrkestra-CV.pdf", "belge_surumu": belge["surum"], "belge_sha256": belge["bayt_sha256"],
        "profil_surumu": kisi["profil_surumu"], "sirket": ilan["sirket"], "pozisyon": ilan["pozisyon"],
        "hedef": hedef, "saglayici": kanal.sunucu, "site": kanal.site,
        "ilan_kimligi": ilan["kaynak_ilan_kimligi"],
        "alanlar": {"name": bilgiler["ad_soyad"], "email": bilgiler["eposta"], "silent": "true"},
    }


def basvuruyu_oku(depo, basvuru_id: int):
    return depo.db.execute("SELECT durum,profil_surumu,kanal FROM basvuru WHERE id = ?", (basvuru_id,)).fetchone()


def _paket_sha(paket: dict) -> str:
    return sha256_metin(json.dumps(paket, sort_keys=True, ensure_ascii=False, separators=(",", ":")))


def onay_kodu(paket: dict, sir: str) -> str:
    return hmac.new(sir.encode(), _paket_sha(paket).encode(), hashlib.sha256).hexdigest()


def _multipart(alanlar: dict, belge_adi: str, pdf: bytes) -> tuple[bytes, str]:
    sinir = secrets.token_hex(24)
    parcalar = []
    for ad, deger in alanlar.items():
        parcalar.append(f'--{sinir}\r\nContent-Disposition: form-data; name="{ad}"\r\n\r\n{deger}\r\n'.encode())
    parcalar.extend([
        f'--{sinir}\r\nContent-Disposition: form-data; name="resume"; filename="{belge_adi}"\r\nContent-Type: application/pdf\r\n\r\n'.encode(),
        pdf, f"\r\n--{sinir}--\r\n".encode(),
    ])
    return b"".join(parcalar), f"multipart/form-data; boundary={sinir}"


def _lever_gonder(paket: dict, pdf: bytes, kanal: Lever) -> tuple[str, str | None]:
    govde, tur = _multipart(paket["alanlar"], paket["belge_adi"], pdf)
    istek = Request(
        f"https://{kanal.sunucu}/v0/postings/{kanal.site}/{paket['ilan_kimligi']}?{urlencode({'key': kanal.anahtar})}",
        data=govde, method="POST", headers={"Content-Type": tur, "Accept": "application/json"},
    )
    try:
        with build_opener(YonlendirmeYok()).open(istek, timeout=18) as yanit:
            sonuc = json.loads(yanit.read(100_001))
    except HTTPError as hata:
        return ("reddedildi", f"HTTP {hata.code}") if hata.code in KESIN_RET else ("belirsiz", None)
    except (URLError, OSError, ValueError):
        return "belirsiz", None
    if isinstance(sonuc, dict) and sonuc.get("ok") is True:
        kimlik = sonuc.get("applicationId")
        if isinstance(kimlik, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,150}", kimlik):
            return "basarili", kimlik
    return "belirsiz", None


def gonder(depo, ilan_id: int, kod: str, sir: str, kanal: Lever | None) -> str:
    paket = paket_olustur(depo, ilan_id, kanal)
    if paket is None or not hmac.compare_digest(kod.encode(), onay_kodu(paket, sir).encode()):
        raise KullaniciHatasi("Onay veya gönderilecek içerik değişti. Başvuruyu yeniden inceleyin.")
    pdf = staj_cv.pdf_oku(depo, paket["belge_id"])
    if len(pdf) > 10_000_000:
        raise KullaniciHatasi("CV boyutu gönderim için çok büyük.")
    basvuru_id = paket["basvuru_id"]
    with depo.islem() as db:
        if paket_olustur(depo, ilan_id, kanal) != paket:
            raise KullaniciHatasi("Başvuru değişti. Güncel içeriği yeniden inceleyin.")
        if db.execute(
            "SELECT 1 FROM web_basvuru_deneme WHERE basvuru_id=? AND sonuc IN ('deneniyor','basarili','belirsiz')",
            (basvuru_id,),
        ).fetchone():
            raise KullaniciHatasi("Bu başvuru için mevcut gönderim sonucunu kontrol edin.")
        deneme = db.execute(
            "INSERT INTO web_basvuru_deneme(basvuru_id,belge_id,paket_sha256,baslangic,sonuc) VALUES (?,?,?,?,'deneniyor')",
            (basvuru_id, paket["belge_id"], _paket_sha(paket), simdi()),
        ).lastrowid
        durum_degistir_db(db, basvuru_id, "gonderiliyor", f"Web kullanıcı onayı · {deneme}", GONDERILEBILIR)
    sonuc, teyit = _lever_gonder(paket, pdf, kanal)
    hedef_durum = {"basarili": "gonderildi", "reddedildi": "gonderim_hatasi", "belirsiz": "sonuc_belirsiz"}[sonuc]
    with depo.islem() as db:
        degisen = db.execute(
            "UPDATE web_basvuru_deneme SET sonuc=?,bitis=?,teyit=? WHERE id=? AND sonuc='deneniyor'",
            (sonuc, simdi(), teyit, deneme),
        ).rowcount
        if not degisen:
            return "belirsiz"
        durum_degistir_db(db, basvuru_id, hedef_durum, f"Resmî form sonucu · {deneme}", "gonderiliyor")
    return sonuc
