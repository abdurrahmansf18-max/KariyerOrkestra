"""Yerel veya SSH tüneli üzerinden kullanılan tek kullanıcılı V1 web paneli."""
from __future__ import annotations

import argparse
import csv
import io
import json
import logging
import os
import secrets
import re
import threading
from datetime import datetime
from email import policy
from email.parser import BytesParser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import ayarlar, profil, staj_ajan_yerel, staj_cv, staj_dizin, staj_gonderim, stajlar
from .depo import Depo
from .ortak import KullaniciHatasi

KOSULLAR = {"acik": "Kabul açıkça belirtilmiş", "teyit": "Firmaya sorulacak", "kisit": "Açık kısıt var"}
ORNEK_PANO = "Trendyol | https://jobs.lever.co/trendyol"
AZAMI_FORM = 400_000
LOG = logging.getLogger(__name__)


def alan(form, ad: str, *, azami: int, zorunlu: bool = True) -> str:
    deger = form.get(ad, [""])[0].strip()
    if len(deger) > azami or (zorunlu and not deger):
        raise KullaniciHatasi(f"{ad.capitalize()} alanını kontrol edin.")
    return deger


def elle_ekle(depo: Depo, form) -> str:
    sirket, pozisyon, sehir = (alan(form, ad, azami=160) for ad in ("sirket", "pozisyon", "sehir"))
    tarih = stajlar.son_basvuru_tarihi(alan(form, "son_basvuru_tarihi", azami=10, zorunlu=False))
    ilan = {
        "son_basvuru_tarihi": tarih,
        "sirket": sirket, "pozisyon": pozisyon, "sehir": sehir, "is_turu": "staj",
        "url": stajlar.http_url(alan(form, "url", azami=2000, zorunlu=False)),
        "metin": alan(form, "metin", azami=35_000),
    }
    if not stajlar.turkiye_ilani(ilan):
        raise KullaniciHatasi("Türkiye içindeki şehri veya Türkiye’de uzaktan çalışma konumunu girin.")
    if not stajlar.yazilim_staji(ilan):
        raise KullaniciHatasi("İlan, başlangıç seviyesi yazılım stajı olarak eşleşmiyor. Başlık ve metni kontrol edin.")
    adet = stajlar.kaydet(depo, [ilan], "manuel", [f"Elle eklenen ilan: {sirket} · {pozisyon}"])
    if not adet:
        return "İlan zaten kayıtlı. Verilen son başvuru tarihi kayda işlendi." if tarih else "İlan zaten kayıtlı."
    return "İlan kaydedildi." if tarih else "İlan listeye eklendi."


def pano_ara(depo: Depo, form) -> str:
    satirlar = [satir.strip() for satir in alan(form, "panolar", azami=1200).splitlines() if satir.strip()]
    if len(satirlar) > 4:
        raise KullaniciHatasi("Bir aramada en fazla dört şirket panosu girin.")
    kaynaklar = []
    for satir in satirlar:
        sirket, ayirac, pano = (deger.strip() for deger in satir.partition("|"))
        if not (ayirac and sirket and pano and len(sirket) <= 100):
            raise KullaniciHatasi("Her satırı Firma | Lever pano adresi biçiminde girin.")
        stajlar.lever_kaynagi(pano)
        kaynaklar.append((pano, sirket))
    bulunan, notlar, erisilen = stajlar.kaynaklari_ara(list(dict.fromkeys(kaynaklar)))
    if not erisilen:
        raise KullaniciHatasi(" ".join(notlar) + " İlan metnini elle ekleyebilirsiniz.")
    adet = stajlar.kaydet(depo, bulunan, "anlik", notlar)
    return f"{adet} yeni ilan kaydedildi. " + " ".join(notlar)


def csv_liste(ilanlar: list[dict]) -> bytes:
    hedef = io.StringIO(newline="")
    yazici = csv.writer(hedef)
    yazici.writerow(["Firma", "İlan", "Konum", "Yabancı öğrenci koşulu", "Kaynak ifadesi", "İlan bağlantısı", "Ajan notu", "Son başvuru tarihi"])
    for ilan in ilanlar:
        degerler = [ilan["sirket"], ilan["pozisyon"], ilan["sehir"], KOSULLAR[ilan["kosul"]], ilan["kanit"], ilan["url"], ilan.get("ajan_kanit"), ilan.get("son_basvuru_tarihi")]
        # İlan metni elektronik tabloda formül olarak çalıştırılmamalı.
        temiz = [("'" + deger if deger.lstrip().startswith(("=", "+", "-", "@")) else deger)
                 for deger in (str(deger or "") for deger in degerler)]
        yazici.writerow(temiz)
    return hedef.getvalue().encode("utf-8-sig")


class StajSunucusu(ThreadingHTTPServer):
    def __init__(self, adres: tuple[str, int], depo: Depo):
        self.veri_koku = depo.kok
        self.csrf = secrets.token_urlsafe(32)
        self.belge_kilidi = threading.Lock()
        self.kanal = staj_gonderim.Lever.ortamdan()
        self.ajan = staj_ajan_yerel.YerelAjan(self.veri_koku)
        self.hostlar = {"localhost", "127.0.0.1", "::1"} | {
            ad.strip().lower() for ad in os.environ.get("CVO_ALLOWED_HOSTS", "").split(",") if ad.strip()
        }
        staj_gonderim.hazirla(depo)
        with depo.islem() as db:
            db.execute(stajlar.AJAN_NOTU_SQL)
        sablonlar = Environment(
            loader=FileSystemLoader(Path(__file__).with_name("web_sablonlari")), autoescape=select_autoescape(),
        )
        self.sablonlar = sablonlar
        super().__init__(adres, Istek)


class Istek(BaseHTTPRequestHandler):
    server: StajSunucusu
    timeout = 30

    def setup(self) -> None:
        super().setup()
        self.depo = Depo(self.server.veri_koku)

    def finish(self) -> None:
        try:
            super().finish()
        finally:
            self.depo.kapat()

    def _host_gecerli(self) -> bool:
        try:
            kaynak = urlsplit("//" + self.headers.get("Host", ""))
            return kaynak.hostname in self.server.hostlar and not kaynak.username and not kaynak.path
        except ValueError:
            return False

    def _yanit(self, durum: int, icerik: bytes, tur: str = "text/html; charset=utf-8", ek: dict | None = None) -> None:
        self.send_response(durum)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(icerik)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        for ad, deger in (ek or {}).items():
            self.send_header(ad, deger)
        self.end_headers()
        self.wfile.write(icerik)

    def _panel(self, bilgi: str = "", hata: str = "", durum: int = HTTPStatus.OK, panolar: str = ORNEK_PANO) -> None:
        ilanlar = stajlar.liste(self.depo)
        gruplar = [
            ("Ankara", [ilan for ilan in ilanlar if ilan["ankara"]]),
            ("Türkiye’deki diğer konumlar", [ilan for ilan in ilanlar if not ilan["ankara"]]),
        ]
        html = self.server.sablonlar.get_template("stajlar.html").render(
            csrf=self.server.csrf, gruplar=gruplar, toplam=len(ilanlar), bilgi=bilgi, hata=hata, panolar=panolar, kosullar=KOSULLAR, dizin_kodu=staj_dizin.KAYNAK_KODU, dizin_kaynak=staj_dizin.KAYNAK,
        )
        self._yanit(durum, html.encode())

    def _sayfa(self, sablon: str, durum: int = HTTPStatus.OK, **alanlar) -> None:
        html = self.server.sablonlar.get_template(sablon).render(csrf=self.server.csrf, **alanlar)
        self._yanit(durum, html.encode())

    def _profil(self, bilgi: str = "", hata: str = "", durum: int = HTTPStatus.OK) -> None:
        onayli = profil.profil_oku(self.depo)["profil"]
        taslak = staj_cv.taslak(self.depo)
        gorunen = taslak or onayli
        profil_json = json.dumps(gorunen, ensure_ascii=False, indent=2) if gorunen else ""
        self._sayfa("profil.html", durum, onayli=onayli, taslak=taslak, gorunen=gorunen,
                    profil_json=profil_json, ajan_var=bool(self.server.ajan), bilgi=bilgi, hata=hata)

    def _ajanlar(self, provider: str, *, bilgi: str = "", hata: str = "", yenile: bool = False,
                 kod: HTTPStatus = HTTPStatus.OK) -> None:
        if provider not in staj_ajan_yerel.ADLAR:
            provider = self.server.ajan.tercih().get("provider", "codex")
        durum = None
        if self.server.ajan.soket.is_socket():
            try:
                durum = self.server.ajan.istek("status", provider, refresh=yenile)
                for kota in durum.get("windows", []):
                    if kota.get("reset"):
                        kota["reset"] = datetime.fromisoformat(kota["reset"]).astimezone(
                            ZoneInfo("Europe/Istanbul")
                        ).strftime("%d.%m %H:%M")
            except KullaniciHatasi as error:
                hata = hata or str(error)
        self._sayfa("ajanlar.html", kod, saglayici=provider, ajan_durum=durum, bilgi=bilgi, hata=hata,
                    bagli_ayar=self.server.ajan.tercih(), adlar=staj_ajan_yerel.ADLAR,
                    dusunme=staj_ajan_yerel.DUSUNME)

    def _orkestrayi_calistir(self, ilan_id: int, surum: int) -> None:
        ajan = self.server.ajan
        if not ajan:
            raise KullaniciHatasi("Önce Ajanlar ekranından orkestranın modelini seçin.")
        cv_gorevi = staj_cv.gorev(self.depo, ilan_id)
        ilan = staj_cv.ilan_getir(self.depo, ilan_id)
        rol = (staj_cv.ROLLER / "orkestra.md").read_text(encoding="utf-8")
        girdi = json.dumps({key: ilan[key] for key in ("id", "pozisyon", "metin")}, ensure_ascii=False)
        plan = json.loads(ajan.json_yanit(f"{rol}\n\nİlan verisi:\n{girdi}"))
        if set(plan) != {"adimlar"} or plan["adimlar"] not in (["cv"], ["kosul", "cv"]):
            raise KullaniciHatasi("Orkestra geçerli bir iş sırası üretmedi.")
        if "kosul" in plan["adimlar"]:
            yanit = ajan.json_yanit(stajlar.degerlendirme_gorevi(ilan))
            stajlar.ajan_notu(self.depo, ilan, yanit)
        cv_secimi = ajan.json_yanit(cv_gorevi)
        with self.server.belge_kilidi:
            staj_cv.cv_uret(self.depo, ilan_id, surum, cv_secimi)

    def _cv(self, ilan_id: int, bilgi: str = "", hata: str = "", durum: int = HTTPStatus.OK) -> None:
        ilan = staj_cv.ilan_getir(self.depo, ilan_id)
        belge = staj_cv.son_cv(self.depo, ilan_id)
        deneme = staj_gonderim.son_durum(self.depo, belge["basvuru_id"] if belge else None)
        etiketler = {"basarili": "Gönderildi", "reddedildi": "Kanal başvuruyu kabul etmedi",
                     "deneniyor": "Gönderim sürüyor", "belirsiz": "Sonuç belirsiz, platformdan teyit edin"}
        paket = staj_gonderim.paket_olustur(self.depo, ilan_id, self.server.kanal)
        try:
            hedef = stajlar.http_url(ilan.get("basvuru_adresi") or ilan.get("url") or "")
        except KullaniciHatasi:
            hedef = ""
        self._sayfa("cv.html", durum, ilan=ilan, belge=belge, deneme=deneme,
                    deneme_etiketi=etiketler.get(deneme["sonuc"]) if deneme else "",
                    hedef=hedef, paket=paket, dizin_kaydi=ilan.get("kaynak_site") == staj_dizin.KAYNAK_KODU,
                    onay_kodu=staj_gonderim.onay_kodu(paket, self.server.csrf) if paket else "",
                    ajan_var=bool(self.server.ajan),
                    onayli=profil.profil_oku(self.depo)["profil"], bilgi=bilgi, hata=hata)

    def _yonlendir(self, yol: str, bilgi: str) -> None:
        ayirac = "&" if "?" in yol else "?"
        self._yanit(HTTPStatus.SEE_OTHER, b"", ek={"Location": yol + ayirac + urlencode({"bilgi": bilgi})})

    def _profil_taslagi(self, form: dict) -> str:
        veri = alan(form, "profil_json", azami=35000, zorunlu=False)
        if veri:
            try:
                taslak = json.loads(veri)
            except ValueError as hata:
                raise KullaniciHatasi("Profil JSON biçiminde okunamadı.") from hata
            if not isinstance(taslak, dict) or not isinstance(taslak.get("kisisel"), dict):
                raise KullaniciHatasi("Profil bir kişisel bilgiler nesnesi içermeli.")
            for bolum in profil.LISTE_BOLUMLERI:
                liste = taslak.get(bolum, [])
                if not isinstance(liste, list) or any(not isinstance(oge, dict) for oge in liste):
                    raise KullaniciHatasi(f"Profil bölümü geçersiz: {bolum}.")
                for oge in liste:
                    maddeler = oge.get("maddeler") or []
                    if (not isinstance(oge.get("id"), str) or not isinstance(maddeler, list)
                            or any(not isinstance(madde, dict) or not isinstance(madde.get("id"), str)
                                   for madde in maddeler)):
                        raise KullaniciHatasi(f"Profil kayıt kimliği veya maddeleri geçersiz: {bolum}.")
            taslak.pop("taslak_surumu", None)
            for ust_alan in ("durum", "profil_surumu", "olusturulma", "guncellenme", "kaynak_dosya"):
                taslak.pop(ust_alan, None)
        else:
            if staj_cv.taslak(self.depo) or profil.profil_oku(self.depo)["profil"]:
                raise KullaniciHatasi("Var olan profili JSON düzenleyiciden güncelleyin.")
            taslak = staj_cv.profil_kaydi(
                alan(form, "ad", azami=130), alan(form, "eposta", azami=200),
                alan(form, "sehir", azami=130, zorunlu=False), alan(form, "beceriler", azami=3500, zorunlu=False),
                alan(form, "projeler", azami=8000, zorunlu=False), alan(form, "kurum", azami=180, zorunlu=False),
                alan(form, "bolum", azami=180, zorunlu=False), alan(form, "derece", azami=30, zorunlu=False),
            )
        try:
            sonuc = profil.profil_taslak_kaydet(self.depo, taslak)
        except (TypeError, AttributeError) as hata:
            raise KullaniciHatasi("Profilde geçersiz alan türü var.") from hata
        return "Profil değişmedi." if sonuc.get("degisiklik_yok") else "Taslağı inceleyip onaylayın."

    def _cv_yukleme(self) -> tuple[str, bytes, bool]:
        tur = self.headers.get("Content-Type", "")
        try:
            boyut = int(self.headers.get("Content-Length", "0"))
            if self.headers.get_content_type() != "multipart/form-data" or not 0 < boyut <= 6_000_000:
                raise ValueError
            govde = self.rfile.read(boyut)
            ileti = BytesParser(policy=policy.default).parsebytes(
                f"Content-Type: {tur}\r\nMIME-Version: 1.0\r\n\r\n".encode() + govde
            )
            if not ileti.is_multipart() or ileti.defects:
                raise ValueError
            alanlar = {b.get_param("name", header="content-disposition"): b for b in ileti.iter_parts()}
            if not {"csrf", "cv"}.issubset(alanlar):
                raise ValueError
            csrf = alanlar["csrf"].get_payload(decode=True) or b""
            if not secrets.compare_digest(csrf, self.server.csrf.encode()):
                raise PermissionError
            dosya = alanlar["cv"]
            icerik = dosya.get_payload(decode=True) or b""
            ajana_gonder = alanlar.get("ajan_kullan")
            return dosya.get_filename() or "", icerik, ajana_gonder is not None and ajana_gonder.get_payload(decode=True) == b"evet"
        except (ValueError, UnicodeError) as hata:
            raise KullaniciHatasi("CV yüklemesi okunamadı veya 6 MB sınırını aşıyor.") from hata

    def _form(self) -> dict:
        if self.headers.get_content_type() != "application/x-www-form-urlencoded":
            raise KullaniciHatasi("Form biçimi geçersiz.")
        try:
            boyut = int(self.headers.get("Content-Length", "0"))
            if not 0 < boyut <= AZAMI_FORM:
                raise ValueError
            govde = self.rfile.read(boyut).decode("utf-8")
            form = parse_qs(govde, max_num_fields=5000, keep_blank_values=True)
        except (ValueError, UnicodeError) as hata:
            raise KullaniciHatasi("Form okunamadı veya boyut sınırını aşıyor.") from hata
        if not secrets.compare_digest(form.get("csrf", [""])[0].encode(), self.server.csrf.encode()):
            raise PermissionError
        return form

    def do_GET(self) -> None:
        if not self._host_gecerli():
            self.send_error(HTTPStatus.FORBIDDEN)
            return
        adres = urlsplit(self.path)
        try:
            sorgu = parse_qs(adres.query, max_num_fields=10)
        except ValueError:
            self.send_error(HTTPStatus.BAD_REQUEST)
            return
        bilgi = sorgu.get("bilgi", [""])[0][:1500]
        try:
            if adres.path == "/":
                self._panel(bilgi=bilgi)
            elif adres.path == "/arama/gorev":
                self._yanit(HTTPStatus.OK, stajlar.arastirma_gorevi().encode(), "text/markdown; charset=utf-8",
                            {"Content-Disposition": 'attachment; filename="ilan-arastirma-gorevi.md"'})
            elif eslesme := re.fullmatch(r"/ilan/([0-9]{1,10})/gorev", adres.path):
                ilan = staj_cv.ilan_getir(self.depo, int(eslesme[1]))
                self._yanit(HTTPStatus.OK, stajlar.degerlendirme_gorevi(ilan).encode(), "text/markdown; charset=utf-8",
                            {"Content-Disposition": 'attachment; filename="ilan-degerlendirme-gorevi.md"'})
            elif adres.path == "/profil":
                self._profil(bilgi=bilgi)
            elif adres.path == "/ajanlar":
                self._ajanlar(sorgu.get("saglayici", [""])[0], bilgi=bilgi, yenile=sorgu.get("yenile") == ["1"])
            elif adres.path == "/ajanlar/istemci.py":
                istemci = Path(__file__).with_name("staj_ajan_istemci.py").read_bytes()
                self._yanit(HTTPStatus.OK, istemci, "text/plain; charset=utf-8",
                            {"Content-Disposition": 'attachment; filename="staj_ajan_istemci.py"'})
            elif adres.path == "/health":
                try:
                    self.depo.db.execute("SELECT 1").fetchone()
                except Exception:
                    LOG.exception("Veri deposu hazır değil")
                    self._yanit(HTTPStatus.SERVICE_UNAVAILABLE, b'{"durum":"veri_deposu_hazir_degil"}', "application/json")
                else:
                    self._yanit(HTTPStatus.OK, b'{"durum":"hazir"}', "application/json")
            elif eslesme := re.fullmatch(r"/cv/([0-9]{1,10})(/gorev)?", adres.path):
                ilan_id = int(eslesme[1])
                if eslesme[2]:
                    self._yanit(HTTPStatus.OK, staj_cv.gorev(self.depo, ilan_id).encode(), "text/markdown; charset=utf-8",
                                {"Content-Disposition": 'attachment; filename="cv-ajan-gorevi.md"'})
                else:
                    self._cv(ilan_id, bilgi=bilgi)
            elif eslesme := re.fullmatch(r"/belge/([0-9]{1,10})", adres.path):
                kip = "attachment" if sorgu.get("indir") == ["1"] else "inline"
                self._yanit(HTTPStatus.OK, staj_cv.pdf_oku(self.depo, int(eslesme[1])), "application/pdf",
                            {"Content-Disposition": f'{kip}; filename="KariyerOrkestra-CV.pdf"'})
            else:
                self.send_error(HTTPStatus.NOT_FOUND)
        except KullaniciHatasi as hata:
            self._panel(hata=str(hata), durum=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if not self._host_gecerli():
            self.send_error(HTTPStatus.FORBIDDEN)
            return
        yol = urlsplit(self.path).path
        cv_islemi = re.fullmatch(r"/cv/([0-9]{1,10})(/orkestra)?", yol)
        gonderim = re.fullmatch(r"/basvuru/([0-9]{1,10})/gonder", yol)
        degerlendirme = re.fullmatch(r"/ilan/([0-9]{1,10})/degerlendir", yol)
        if not (cv_islemi or gonderim or degerlendirme) and yol not in {
            "/ekle", "/ara", "/ara/turkiye", "/aktar", "/liste.csv", "/profil", "/profil/onay", "/profil/cv",
            "/ajanlar/sec", "/ajanlar/giris",
        }:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        panolar = ORNEK_PANO
        try:
            if yol == "/profil/cv":
                ad, icerik, ajan_kullan = self._cv_yukleme()
                if ajan_kullan and not self.server.ajan:
                    raise KullaniciHatasi("Bağlı ajan yapılandırılmadı.")
                with self.server.belge_kilidi:
                    gorev = staj_cv.profil_gorevi(self.depo, ad, icerik)
                if not ajan_kullan:
                    self._yanit(HTTPStatus.OK, gorev.encode(), "text/markdown; charset=utf-8",
                                {"Content-Disposition": 'attachment; filename="profil-cikarma-gorevi.md"'})
                    return
                yanit = self.server.ajan.json_yanit(gorev)
                with self.server.belge_kilidi:
                    mesaj = self._profil_taslagi({"profil_json": [yanit]})
                self._yonlendir("/profil", mesaj)
                return
            form = self._form()
            if yol in {"/ajanlar/sec", "/ajanlar/giris"}:
                saglayici = alan(form, "saglayici", azami=12)
                try:
                    if yol == "/ajanlar/sec":
                        self.server.ajan.sec(saglayici, alan(form, "secim", azami=220))
                        mesaj = "Orkestranın modeli kaydedildi."
                    else:
                        self.server.ajan.istek("login", saglayici, switch=form.get("kip") == ["degistir"])
                        mesaj = "Resmî giriş bilgisayarında başlatıldı. Girişten sonra oturumu yenile."
                except KullaniciHatasi as hata:
                    self._ajanlar(saglayici, hata=str(hata), kod=HTTPStatus.BAD_REQUEST)
                    return
                self._yonlendir(f"/ajanlar?saglayici={saglayici}", mesaj)
                return
            if yol == "/ara/turkiye":
                self._yonlendir("/", staj_dizin.ara(self.depo))
                return
            if yol == "/aktar":
                adet, elenen = stajlar.adaylari_aktar(self.depo, alan(form, "ilan_json", azami=35000))
                self._yonlendir("/", f"{adet} yeni ilan eklendi. {elenen} ilan kapsam dışında kaldı.")
                return
            if degerlendirme:
                ilan_id = int(degerlendirme[1])
                ilan = staj_cv.ilan_getir(self.depo, ilan_id)
                if form.get("ajan_kullan") == ["evet"]:
                    if not self.server.ajan:
                        raise KullaniciHatasi("Ajan bağlantısı yapılandırılmadı.")
                    yanit = self.server.ajan.json_yanit(stajlar.degerlendirme_gorevi(ilan))
                else:
                    yanit = alan(form, "ajan_yaniti", azami=4000)
                stajlar.ajan_notu(self.depo, ilan, yanit)
                self._yonlendir(f"/cv/{ilan_id}", "Ajan notu firma listesine eklendi.")
                return
            if yol in {"/profil", "/profil/onay"}:
                with self.server.belge_kilidi:
                    if yol == "/profil":
                        mesaj = self._profil_taslagi(form)
                    else:
                        surum = alan(form, "surum", azami=10)
                        if not surum.isascii() or not surum.isdecimal():
                            raise KullaniciHatasi("Taslak sürümü geçersiz.")
                        profil.profil_onayla(self.depo, int(surum))
                        mesaj = "Profil onaylandı."
                self._yonlendir("/profil", mesaj)
                return
            if gonderim:
                if form.get("onay") != ["evet"]:
                    raise KullaniciHatasi("Her başvuruyu göndermeden önce açıkça onaylayın.")
                ilan_id = int(gonderim[1])
                kod = alan(form, "onay_kodu", azami=64)
                with self.server.belge_kilidi:
                    sonuc = staj_gonderim.gonder(self.depo, ilan_id, kod, self.server.csrf, self.server.kanal)
                mesajlar = {"basarili": "Başvuru gönderildi ve kanal teyidi kaydedildi.",
                            "reddedildi": "Başvuru kanalı isteği kabul etmedi.",
                            "belirsiz": "Başvuru sonucu belirsiz. Yeniden gönderim yapılmadı."}
                self._yonlendir(f"/cv/{ilan_id}", mesajlar[sonuc])
                return
            if cv_islemi:
                surum = alan(form, "profil_surumu", azami=10)
                if not surum.isascii() or not surum.isdecimal():
                    raise KullaniciHatasi("Profil sürümü geçersiz.")
                ilan_id = int(cv_islemi[1])
                if cv_islemi[2]:
                    self._orkestrayi_calistir(ilan_id, int(surum))
                    self._yonlendir(f"/cv/{ilan_id}", "Orkestra tamamlandı. CV PDF’i hazır.")
                    return
                secim = alan(form, "ajan_secimi", azami=20000, zorunlu=False)
                if form.get("ajan_kullan") == ["evet"]:
                    if not self.server.ajan:
                        raise KullaniciHatasi("Ajan bağlantısı yapılandırılmadı.")
                    secim = self.server.ajan.json_yanit(staj_cv.gorev(self.depo, ilan_id))
                with self.server.belge_kilidi:
                    staj_cv.cv_uret(self.depo, ilan_id, int(surum), secim)
                self._yonlendir(yol, "CV PDF'i hazır.")
                return
            if yol == "/liste.csv":
                secim = set(form.get("ilan", []))
                ilanlar = [ilan for ilan in stajlar.liste(self.depo) if str(ilan["id"]) in secim]
                if not ilanlar:
                    raise KullaniciHatasi("Üniversite listesi için en az bir ilan seçin.")
                self._yanit(HTTPStatus.OK, csv_liste(ilanlar), "text/csv; charset=utf-8",
                            {"Content-Disposition": 'attachment; filename="universite-staj-listesi.csv"'})
                return
            if yol == "/ara":
                panolar = form.get("panolar", [ORNEK_PANO])[0][:1200]
                mesaj = pano_ara(self.depo, form)
            else:
                mesaj = elle_ekle(self.depo, form)
        except PermissionError:
            self.send_error(HTTPStatus.FORBIDDEN)
            return
        except KullaniciHatasi as hata:
            if yol in {"/profil", "/profil/onay", "/profil/cv"}:
                self._profil(hata=str(hata), durum=HTTPStatus.BAD_REQUEST)
            elif cv_islemi or gonderim or degerlendirme:
                try:
                    self._cv(int((cv_islemi or gonderim or degerlendirme)[1]), hata=str(hata), durum=HTTPStatus.BAD_REQUEST)
                except KullaniciHatasi:
                    self._panel(hata=str(hata), durum=HTTPStatus.BAD_REQUEST)
            else:
                self._panel(hata=str(hata), durum=HTTPStatus.BAD_REQUEST, panolar=panolar)
            return
        except Exception:
            LOG.exception("Panel işlemi tamamlanamadı")
            self._panel(hata="İşlem tamamlanamadı. Sunucu kaydını kontrol edin.", durum=HTTPStatus.INTERNAL_SERVER_ERROR)
            return
        self._yonlendir("/", mesaj)

    def log_request(self, code="-", size="-") -> None:
        # Arama bildirimleri veya ilan bağlantıları içerebilen sorgu dizisini kaydetme.
        LOG.info("%s %s %s", self.command, urlsplit(self.path).path, code)


def main() -> None:
    secenekler = argparse.ArgumentParser(description=__doc__)
    secenekler.add_argument("--host", default="127.0.0.1")
    secenekler.add_argument("--port", type=int, default=8080)
    args = secenekler.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    depo = Depo(ayarlar.veri_klasoru())
    try:
        with StajSunucusu((args.host, args.port), depo) as sunucu:
            LOG.info("KariyerOrkestra paneli %s:%s üzerinde hazır", args.host, sunucu.server_port)
            sunucu.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        depo.kapat()


if __name__ == "__main__":
    main()
