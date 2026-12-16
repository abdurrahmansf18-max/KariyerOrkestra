"""V1 panelinden başlayan ilan kaydı ve üniversite çıktısı sınamaları."""
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading
import unittest
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

from cv_orkestra import staj_ajan, staj_dizin, staj_gonderim, stajlar
from cv_orkestra.depo import Depo
from cv_orkestra.ortak import KullaniciHatasi
from cv_orkestra.staj_web import StajSunucusu, csv_liste


class StajKurallari(unittest.TestCase):
    def test_yazilim_dallari_ve_ileri_seviye(self):
        aday = {"pozisyon": "Embedded Software Intern", "metin": "Students welcome"}
        self.assertTrue(stajlar.yazilim_staji(aday))
        self.assertTrue(stajlar.yazilim_staji({**aday, "pozisyon": "Veri Bilimi Stajyeri"}))
        self.assertFalse(stajlar.yazilim_staji({**aday, "pozisyon": "Senior Software Developer Intern"}))
        self.assertFalse(stajlar.yazilim_staji({**aday, "metin": "En az 3 yıl deneyim zorunlu."}))
        self.assertTrue(stajlar.yazilim_staji({**aday, "metin": "En az 3 yıl deneyim tercih sebebidir."}))
        self.assertFalse(stajlar.yazilim_staji({**aday, "pozisyon": "Marketing Intern", "metin": "Weekly reporting and data collection."}))

    def test_kosullar_kanitli_ve_belirsiz(self):
        self.assertEqual(stajlar.kosul("T.C. vatandaşı olmak."), ("kisit", "T.C. vatandaşı olmak."))
        self.assertEqual(stajlar.kosul("International students are eligible."), ("acik", "International students are eligible."))
        self.assertEqual(stajlar.kosul("Work permit required.")[0], "teyit")
        self.assertEqual(stajlar.kosul("Everyone loves software."), ("teyit", ""))
        self.assertNotEqual(stajlar.kosul("T.C. vatandaşı olmak zorunlu değildir.")[0], "kisit")

    def test_ilan_kaynagi_filtre_ve_pano_dogrulamasi(self):
        pano = "https://jobs.lever.co/firma"
        ilan = {
            "id": "ornek", "text": "Software Intern", "hostedUrl": "https://jobs.lever.co/firma/ornek",
            "applyUrl": "https://jobs.lever.co/firma/ornek/apply", "descriptionPlain": "Programming",
            "categories": {"location": "Ankara", "commitment": "Intern"},
        }
        adaylar = [ilan, {**ilan, "id": "dis", "categories": {"location": "Berlin"}},
                    {**ilan, "id": "ileri", "text": "Senior Developer Intern"}]
        with patch.object(stajlar, "urlopen", return_value=BytesIO(json.dumps(adaylar).encode())) as baglanti:
            bulunan, sinir = stajlar.lever_ilanlari(pano, "Firma")
        self.assertFalse(sinir)
        self.assertEqual([kayit["kaynak_ilan_kimligi"] for kayit in bulunan], ["ornek"])
        self.assertTrue(baglanti.call_args.args[0].full_url.startswith("https://api.lever.co/v0/postings/firma?"))
        with self.assertRaisesRegex(KullaniciHatasi, "Lever"):
            stajlar.lever_kaynagi("https://jobs.lever.co@127.0.0.1/firma")

    def test_csv_formul_korumasi(self):
        ilan = {"sirket": "=X", "pozisyon": "Yazılım stajı", "sehir": "Ankara", "kosul": "teyit",
                "kanit": " @örnek", "url": ""}
        cikti = csv_liste([ilan]).decode("utf-8-sig")
        self.assertIn("'=X", cikti)
        self.assertIn("' @örnek", cikti)


class StajPaneli(unittest.TestCase):
    def setUp(self):
        veri = tempfile.TemporaryDirectory()
        self.addCleanup(veri.cleanup)
        self.veri_yolu = Path(veri.name)
        depo = Depo(self.veri_yolu)
        self.addCleanup(depo.kapat)
        self.sunucu = StajSunucusu(("127.0.0.1", 0), depo)
        self.addCleanup(self.sunucu.server_close)
        thread = threading.Thread(target=self.sunucu.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.sunucu.shutdown)
        self.url = f"http://127.0.0.1:{self.sunucu.server_port}"
        with urlopen(self.url, timeout=5) as yanit:
            html = yanit.read().decode()
        self.csrf = re.search(r'name="csrf" value="([^"]+)"', html)[1]

    def post(self, yol, **veri):
        return urlopen(self.url + yol, urlencode({"csrf": self.csrf, **veri}, doseq=True).encode(), timeout=5)

    def ekle(self, sehir, firma, url, metin):
        with self.post("/ekle", sirket=firma, pozisyon="Web Yazılım Stajyeri", sehir=sehir, url=url, metin=metin) as yanit:
            return yanit.read().decode()

    def test_ekleme_tekrar_ankara_ve_secilen_csv(self):
        self.ekle("İzmir", "A Örnek", "https://example.com/izmir", "International students are welcome.")
        self.ekle("Ankara", "B Örnek", "https://example.com/ankara", "Yazılım geliştirme.")
        self.ekle("Ankara, Çankaya", "C Örnek", "https://example.com/ankara-kisit", "T.C. vatandaşı olmak.")
        html = self.ekle("Ankara", "B Örnek", "https://example.com/ankara?utm_source=test", "Yazılım geliştirme.")
        self.assertLess(html.index("B Örnek"), html.index("A Örnek"))
        self.assertLess(html.index("C Örnek"), html.index("A Örnek"))
        self.assertIn("Firmaya sorulacak", html)
        self.assertIn("Açık kısıt var", html)
        self.assertIn("Kabul açıkça belirtilmiş", html)
        self.assertIn("İlan zaten kayıtlı", html)
        kimlik = re.search(r'name="ilan" value="(\d+)".*?B Örnek', html, re.S)[1]
        with self.post("/liste.csv", ilan=[kimlik]) as yanit:
            self.assertIn("attachment", yanit.headers["Content-Disposition"])
            csv = yanit.read().decode("utf-8-sig")
        self.assertIn("B Örnek", csv)
        self.assertNotIn("A Örnek", csv)
        self.assertNotIn("C Örnek", csv)
        tum_kimlikler = re.findall(r'name="ilan" value="(\d+)"', html)
        with self.post("/liste.csv", ilan=tum_kimlikler) as yanit:
            csv = yanit.read().decode("utf-8-sig")
        self.assertLess(csv.index("B Örnek"), csv.index("A Örnek"))
        self.assertLess(csv.index("C Örnek"), csv.index("A Örnek"))

    def test_son_basvuru_tarihi_panel_csv_ve_yeniden_aktarim(self):
        bugun = date.today()
        yarin = (bugun + timedelta(days=1)).isoformat()
        ilan = {"sirket": "Takvim Örnek", "pozisyon": "Frontend Yazılım Stajyeri", "sehir": "Ankara",
                "url": "https://example.com/takvim", "metin": "Web geliştirme stajı."}
        with self.post("/ekle", **ilan, son_basvuru_tarihi=yarin) as yanit:
            html = yanit.read().decode()
        ilan_id = re.search(r'href="/cv/(\d+)"', html)[1]
        self.assertIn(f'<time datetime="{yarin}">{yarin}</time>', html)
        with self.post("/liste.csv", ilan=ilan_id) as yanit:
            csv = yanit.read().decode("utf-8-sig")
        self.assertIn("Son başvuru tarihi", csv)
        self.assertIn(yarin, csv)

        with self.assertRaises(HTTPError) as hata:
            self.post("/aktar", ilan_json=json.dumps([{**ilan, "son_basvuru_tarihi": "2027-02-30"}]))
        self.assertEqual(hata.exception.code, 400)
        with self.post("/aktar", ilan_json=json.dumps([ilan])) as yanit:
            self.assertIn(yarin, yanit.read().decode())

        ilan["son_basvuru_tarihi"] = bugun.isoformat()
        with self.post("/aktar", ilan_json=json.dumps([ilan])) as yanit:
            html = yanit.read().decode()
        self.assertIn(f'<time datetime="{bugun}">{bugun}</time>', html)
        self.assertIn(f'href="/cv/{ilan_id}"', html)

        ilan["son_basvuru_tarihi"] = (bugun - timedelta(days=1)).isoformat()
        with self.post("/aktar", ilan_json=json.dumps([ilan])) as yanit:
            self.assertNotIn(ilan["sirket"], yanit.read().decode())
        with self.assertRaises(HTTPError) as hata:
            urlopen(f"{self.url}/cv/{ilan_id}", timeout=5)
        self.assertEqual(hata.exception.code, 404)

    def test_turkiye_disi_elle_giris_reddedilir(self):
        with self.assertRaises(HTTPError) as hata:
            self.ekle("Berlin", "Dış Firma", "https://example.com/berlin", "Software development")
        self.assertEqual(hata.exception.code, 400)

    def test_yetkisiz_ve_erisilemeyen_kaynak(self):
        with self.assertRaises(HTTPError) as hata:
            self.post("/ara", csrf="gecersiz", panolar="Firma | https://jobs.lever.co/firma")
        self.assertEqual(hata.exception.code, 403)
        with patch.object(stajlar, "urlopen", side_effect=URLError("engelli")):
            with self.assertRaises(HTTPError) as hata:
                self.post("/ara", panolar="Firma | https://jobs.lever.co/firma")
        self.assertEqual(hata.exception.code, 400)
        with hata.exception as yanit:
            self.assertIn("Kaynaktan ilan alınamadı", yanit.read().decode())

    def test_abonelik_model_secimi_ve_markdown_orkestrasi(self):
        with urlopen(self.url + "/ajanlar", timeout=5) as yanit:
            self.assertIn("Yerel bağlantı yardımcısı", yanit.read().decode())
        soket = self.enterContext(socket.socket(socket.AF_UNIX))
        soket.bind(str(self.veri_yolu / "ajan.sock"))
        durum = {"installed": True, "connected": True, "account": "", "plan": "plus",
                 "models": [{"id": "demo", "name": "Örnek model", "efforts": ["low", "high"]}],
                 "windows": [{"window": "5 saatlik", "remaining": 41, "reset": "2026-12-17T01:00:00Z"}]}
        html = self.ekle("Ankara", "Orkestra Örnek", "https://example.com/orkestra", "Python web geliştirme.")
        ilan_id = re.search(r'href="/cv/(\d+)"', html)[1]
        with self.post("/profil", ad="Örnek Aday", eposta="aday@example.com", beceriler="Python") as yanit:
            surum = re.search(r'name="surum" value="(\d+)"', yanit.read().decode())[1]
        with self.post("/profil/onay", surum=surum):
            pass
        gorevler = []

        def ajan(operation, provider, **params):
            self.assertEqual(provider, "codex")
            if operation == "status":
                return durum
            self.assertEqual(params["model"], "demo")
            self.assertEqual(params["effort"], "high")
            gorevler.append(params["prompt"])
            if len(gorevler) == 1:
                return {"response": '{"adimlar":["cv"]}'}
            return {"response": json.dumps({"ilan_id": int(ilan_id), "profil_surumu": 1,
                                            "bolumler": {"beceriler": ["bcr-01"]}})}

        with patch.object(self.sunucu.ajan, "istek", side_effect=ajan):
            with self.post("/ajanlar/sec", saglayici="codex", secim='["demo","high"]') as yanit:
                sayfa = yanit.read().decode()
                self.assertIn("Orkestranın modeli kaydedildi", sayfa)
                self.assertIn("%41 kaldı", sayfa)
            with self.post(f"/cv/{ilan_id}/orkestra", profil_surumu="1") as yanit:
                sayfa = yanit.read().decode()
                self.assertIn("Orkestra tamamlandı", sayfa)
                self.assertIn("/belge/", sayfa)
        self.assertIn("İlana özel staj akışını yönet", gorevler[0])
        self.assertIn("Python", gorevler[1])

    def test_profil_onayi_ve_ajana_bagimsiz_cv_pdf(self):
        html = self.ekle("Ankara", "CV Örnek", "https://example.com/cv", "Python ile web geliştirme.")
        ilan_id = re.search(r'href="/cv/(\d+)"', html)[1]
        with self.post("/profil", ad="Örnek Aday", eposta="aday@example.com", sehir="Ankara",
                       beceriler="Python, SQL", projeler="İlan Projesi | Python ile veri işledim.",
                       kurum="Örnek Üniversitesi", bolum="Bilgisayar", derece="lisans") as yanit:
            taslak_html = yanit.read().decode()
        self.assertIn("Onay bekleyen taslak", taslak_html)
        surum = re.search(r'name="surum" value="(\d+)"', taslak_html)[1]
        with self.post("/profil/onay", surum=surum) as yanit:
            self.assertIn("Onaylı sürüm 1", yanit.read().decode())
        with urlopen(f"{self.url}/cv/{ilan_id}/gorev", timeout=5) as yanit:
            gorev = yanit.read().decode()
        self.assertIn("Python", gorev)
        self.assertNotIn("aday@example.com", gorev)
        gecersiz = json.dumps({"ilan_id": int(ilan_id), "profil_surumu": 1, "bolumler": {"beceriler": ["bcr-yok"]}})
        with self.assertRaises(HTTPError) as hata:
            self.post(f"/cv/{ilan_id}", profil_surumu="1", ajan_secimi=gecersiz)
        self.assertEqual(hata.exception.code, 400)
        secim = json.dumps({"ilan_id": int(ilan_id), "profil_surumu": 1,
                            "bolumler": {"beceriler": ["bcr-01"], "projeler": ["prj-01"]}})
        with self.post(f"/cv/{ilan_id}", profil_surumu="1", ajan_secimi=secim) as yanit:
            belge_html = yanit.read().decode()
        belge_id = re.search(r'href="/belge/(\d+)"', belge_html)[1]
        with urlopen(f"{self.url}/belge/{belge_id}?indir=1", timeout=5) as yanit:
            self.assertEqual(yanit.headers["Content-Type"], "application/pdf")
            self.assertIn("attachment", yanit.headers["Content-Disposition"])
            self.assertTrue(yanit.read().startswith(b"%PDF"))

    def _basvuru_hazirla(self):
        ilan = {
            "id": "ilan-1", "text": "Software Intern", "country": "TR",
            "hostedUrl": "https://jobs.lever.co/firma/ilan-1",
            "applyUrl": "https://jobs.lever.co/firma/ilan-1/apply",
            "categories": {"location": "Ankara", "commitment": "Intern"},
            "descriptionPlain": "Python ile yazılım geliştirme.",
        }
        with patch.object(stajlar, "urlopen", return_value=BytesIO(json.dumps([ilan]).encode())):
            with self.post("/ara", panolar="Firma | https://jobs.lever.co/firma") as yanit:
                ilan_id = re.search(r'href="/cv/(\d+)"', yanit.read().decode())[1]
        with self.post("/profil", ad="Örnek Aday", eposta="aday@example.com", beceriler="Python") as yanit:
            taslak = re.search(r'name="surum" value="(\d+)"', yanit.read().decode())[1]
        with self.post("/profil/onay", surum=taslak):
            pass
        with self.post(f"/cv/{ilan_id}", profil_surumu="1") as yanit:
            html = yanit.read().decode()
            kod = re.search(r'name="onay_kodu" value="([a-f0-9]+)"', html)[1]
        belge_id = re.search(r'href="/belge/(\d+)', html)[1]
        self.assertIn("https://jobs.lever.co/firma/ilan-1/apply", html)
        self.assertIn("aday@example.com", html)
        with urlopen(f"{self.url}/belge/{belge_id}?indir=1", timeout=5) as yanit:
            pdf = yanit.read()
        return f"/basvuru/{ilan_id}/gonder", kod, pdf

    def _yerel_https_kanali(self, *, yanit_ver=True):
        openssl = shutil.which("openssl")
        if openssl is None:
            self.skipTest("Yerel HTTPS sınaması için OpenSSL gerekli")
        dizin = Path(self.enterContext(tempfile.TemporaryDirectory()))
        sertifika = dizin / "localhost.pem"
        anahtar = dizin / "localhost.key"
        subprocess.run([
            openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
            "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
            "-keyout", str(anahtar), "-out", str(sertifika),
        ], check=True, capture_output=True, timeout=10)
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(sertifika, anahtar)

        istekler = []

        class FormSunucusu(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                govde = self.rfile.read(int(self.headers["Content-Length"]))
                tur = self.headers["Content-Type"].encode("ascii")
                form = BytesParser().parsebytes(b"Content-Type: " + tur + b"\r\n\r\n" + govde)
                istekler.append((urlsplit(self.path), form))
                if not yanit_ver:
                    self.connection.shutdown(socket.SHUT_RDWR)
                    self.close_connection = True
                    return
                yanit = b'{"ok":true,"applicationId":"test-teyit"}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(yanit)))
                self.end_headers()
                self.wfile.write(yanit)

        sunucu = ThreadingHTTPServer(("127.0.0.1", 0), FormSunucusu)
        self.addCleanup(sunucu.server_close)
        sunucu.socket = tls.wrap_socket(sunucu.socket, server_side=True)
        thread = threading.Thread(target=sunucu.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(sunucu.shutdown)
        self.enterContext(patch.dict(os.environ, {"no_proxy": "127.0.0.1", "SSL_CERT_FILE": str(sertifika)}))
        self.sunucu.kanal = staj_gonderim.Lever(
            "https://jobs.lever.co/firma", f"127.0.0.1:{sunucu.server_port}", "firma", "test-degeri",
            frozenset({"ilan-1"}),
        )
        return istekler

    def test_onayli_resmi_form_tek_gonderim_ve_dosya_butunlugu(self):
        istekler = self._yerel_https_kanali()
        yol, kod, pdf = self._basvuru_hazirla()
        with self.assertRaises(HTTPError) as hata:
            self.post(yol, onay_kodu=kod)
        self.assertEqual(hata.exception.code, 400)
        with self.assertRaises(HTTPError) as hata:
            self.post(yol, onay_kodu="sahte", onay="evet")
        self.assertEqual(hata.exception.code, 400)
        self.assertEqual(istekler, [])
        with self.post(yol, onay_kodu=kod, onay="evet") as yanit:
            self.assertIn("test-teyit", yanit.read().decode())
        with self.assertRaises(HTTPError):
            self.post(yol, onay_kodu=kod, onay="evet")

        [(adres, form)] = istekler
        self.assertEqual(adres.path, "/v0/postings/firma/ilan-1")
        self.assertEqual(parse_qs(adres.query), {"key": ["test-degeri"]})
        parcalar = {parca.get_param("name", header="content-disposition"): parca for parca in form.get_payload()}
        self.assertEqual(set(parcalar), {"name", "email", "resume", "silent"})
        self.assertEqual(parcalar["name"].get_payload(decode=True), "Örnek Aday".encode())
        self.assertEqual(parcalar["email"].get_payload(decode=True), b"aday@example.com")
        self.assertEqual(parcalar["silent"].get_payload(decode=True), b"true")
        self.assertEqual(parcalar["resume"].get_content_type(), "application/pdf")
        self.assertEqual(parcalar["resume"].get_filename(), "KariyerOrkestra-CV.pdf")
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual(parcalar["resume"].get_payload(decode=True), pdf)

    def test_dogrulanan_form_listesinden_cikarilan_ilana_gonderim_engellenir(self):
        istekler = self._yerel_https_kanali()
        yol, kod, _ = self._basvuru_hazirla()
        self.sunucu.kanal = replace(self.sunucu.kanal, dogrulanan_ilanlar=frozenset({"diger-ilan"}))
        ilan_id = yol.split("/")[2]
        with urlopen(f"{self.url}/cv/{ilan_id}", timeout=5) as yanit:
            html = yanit.read().decode()
        self.assertIn('href="https://jobs.lever.co/firma/ilan-1/apply"', html)
        self.assertNotIn('name="onay_kodu"', html)
        with self.assertRaises(HTTPError) as hata:
            self.post(yol, onay_kodu=kod, onay="evet")
        self.assertEqual(hata.exception.code, 400)
        self.assertEqual(istekler, [])

    def test_https_yanit_kesilirse_tekrar_gonderilmez(self):
        istekler = self._yerel_https_kanali(yanit_ver=False)
        yol, kod, _ = self._basvuru_hazirla()
        with self.post(yol, onay_kodu=kod, onay="evet") as yanit:
            self.assertIn("Başvuru sonucu belirsiz", yanit.read().decode())
        with self.assertRaises(HTTPError):
            self.post(yol, onay_kodu=kod, onay="evet")
        self.assertEqual(len(istekler), 1)
        depo = Depo(self.veri_yolu)
        self.addCleanup(depo.kapat)
        durum = depo.db.execute(
            "SELECT b.durum, d.sonuc, d.teyit FROM web_basvuru_deneme d JOIN basvuru b ON b.id=d.basvuru_id"
        ).fetchall()
        self.assertEqual([tuple(satir) for satir in durum], [("sonuc_belirsiz", "belirsiz", None)])

    def test_ajan_arama_aktarimi_ve_kanit_notu(self):
        ilanlar = [{"sirket": "Ankara Demo", "pozisyon": "Mobil Yazılım Stajyeri", "sehir": "Ankara",
                   "url": "https://example.com/ankara", "metin": "Yabancı öğrenciler başvuru yapabilir."},
                  {"sirket": "Kıdemli Demo", "pozisyon": "Senior Developer", "sehir": "Ankara",
                   "url": "https://example.com/ileri", "metin": "En az 3 yıl deneyim gerekir."}]
        with urlopen(self.url + "/arama/gorev", timeout=5) as yanit:
            self.assertIn("Ankara", yanit.read().decode())
        with self.post("/aktar", ilan_json=json.dumps(ilanlar)) as yanit:
            html = yanit.read().decode()
        self.assertIn("Ankara Demo", html)
        self.assertNotIn("Kıdemli Demo", html)
        ilan_id = re.search(r'href="/cv/(\d+)"', html)[1]
        with urlopen(f"{self.url}/ilan/{ilan_id}/gorev", timeout=5) as yanit:
            self.assertIn("Yabancı öğrenciler", yanit.read().decode())
        veri = {"ilan_id": int(ilan_id), "durum": "acik", "kanit": "Metinde olmayan uydurma kanıt."}
        with self.assertRaises(HTTPError) as hata:
            self.post(f"/ilan/{ilan_id}/degerlendir", ajan_yaniti=json.dumps(veri))
        self.assertEqual(hata.exception.code, 400)
        veri["kanit"] = "Yabancı öğrenciler başvuru yapabilir."
        with self.post(f"/ilan/{ilan_id}/degerlendir", ajan_yaniti=json.dumps(veri)):
            pass
        with urlopen(self.url, timeout=5) as yanit:
            self.assertIn("Ajan notu: Kabul açıkça belirtilmiş", yanit.read().decode())


    def test_turkiye_dizini_uzman_ve_yurt_disi_filtreler(self):
        aday = {
            "id": "test-ilan", "title": "Business Intelligence Engineer Internship",
            "company": "Dizin Örnek", "location": "Ankara", "locationCountryCode": "TR",
            "url": "https://www.dreamworkhq.com/job/test-ilan?utm_source=github",
        }
        veri = {
            "scope": "international", "generatedAt": datetime.now(timezone.utc).isoformat(),
            "listings": [aday, {**aday, "locationCountryCode": "DE"},
                         {**aday, "title": "Senior Software Intern"},
                         {**aday, "title": "RF Design Engineering Summer Intern", "location": "İstanbul Bilişim Vadisi"},
                         {**aday, "url": "https://example.invalid/job/test-ilan"}],
        }
        with patch.object(staj_dizin, "urlopen", return_value=BytesIO(json.dumps(veri).encode())):
            with self.post("/ara/turkiye") as yanit:
                html = yanit.read().decode()
        self.assertIn("1 yeni ilan kaydedildi", html)
        self.assertIn("Dreamwork dizini", html)
        self.assertIn("Firmaya sorulacak", html)
        self.assertIn("https://www.dreamworkhq.com/job/test-ilan", html)
        self.assertNotIn("utm_source=github", html)
        veri["generatedAt"] = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()
        with patch.object(staj_dizin, "urlopen", return_value=BytesIO(json.dumps(veri).encode())):
            with self.assertRaises(HTTPError) as hata:
                self.post("/ara/turkiye")
        self.assertEqual(hata.exception.code, 400)

    def test_dosya_yukleme_cv_metnini_rol_girdisine_koyar(self):
        sinir = "test-boundary"
        govde = (
            f'--{sinir}\r\nContent-Disposition: form-data; name="csrf"\r\n\r\n{self.csrf}\r\n'
            f'--{sinir}\r\nContent-Disposition: form-data; name="cv"; filename="ornek.txt"\r\n'
            f'Content-Type: text/plain\r\n\r\nÖrnek Aday\nPython ve SQLite\r\n--{sinir}--\r\n'
        ).encode()
        istek = Request(self.url + "/profil/cv", data=govde, headers={
            "Content-Type": f"multipart/form-data; boundary={sinir}",
        })
        with urlopen(istek, timeout=10) as yanit:
            self.assertIn("attachment", yanit.headers["Content-Disposition"])
            komut = yanit.read().decode()
            self.assertIn("Python ve SQLite", komut)
            self.assertIn("CV'den profil taslağı çıkar", komut)
        with urlopen(self.url + "/profil", timeout=5) as yanit:
            self.assertIn("İlk CV için profil bilgilerini ekle", yanit.read().decode())


class BaglayiciSozlesmeleri(unittest.TestCase):
    def test_iki_ajan_protokolu_ayni_ciktiyi_verir(self):
        gorev = "Sadece kayıt kimliği seç."
        secim = '{"ilan_id":1,"profil_surumu":1,"bolumler":{"beceriler":["bcr-01"]}}'
        veriler = {
            "openai": {"choices": [{"message": {"content": secim}}]},
            "anthropic": {"content": [{"type": "text", "text": secim}]},
        }
        for tur, sonuc in veriler.items():
            with self.subTest(tur=tur), patch.object(staj_ajan, "build_opener") as acici:
                istekci = acici.return_value
                istekci.open.return_value = BytesIO(json.dumps(sonuc).encode())
                ajan = staj_ajan.Ajan(tur, "https://ajan.example.test", "ornek", "test")
                self.assertEqual(ajan.json_yanit(gorev), secim)
                istek = istekci.open.call_args.args[0]
                self.assertEqual(json.loads(istek.data)["messages"][0]["content"], gorev)

    def test_lever_ortami_dogrulanan_ilanlar_gerektirir(self):
        ortam = {"CVO_LEVER_APPLY_BOARD": "https://jobs.lever.co/firma", "CVO_LEVER_APPLY_KEY": "test"}
        with patch.dict(os.environ, ortam, clear=True):
            self.assertIsNone(staj_gonderim.Lever.ortamdan())
            os.environ["CVO_LEVER_APPLY_POSTINGS"] = "ilan-1, ../baska"
            with self.assertRaises(KullaniciHatasi):
                staj_gonderim.Lever.ortamdan()
            os.environ["CVO_LEVER_APPLY_POSTINGS"] = " ilan-1, ilan-2 "
            self.assertEqual(staj_gonderim.Lever.ortamdan().dogrulanan_ilanlar, {"ilan-1", "ilan-2"})

    def test_lever_gercek_tasima_sozlesmesi_sahte_saglayiciyla(self):
        kanal = staj_gonderim.Lever(
            "https://jobs.lever.co/firma", "api.lever.co", "firma", "test", frozenset({"ilan-1"}),
        )
        paket = {"ilan_kimligi": "ilan-1", "belge_adi": "KariyerOrkestra-CV.pdf",
                 "alanlar": {"name": "Örnek", "email": "aday@example.com", "silent": "true"}}
        with patch.object(staj_gonderim, "build_opener") as acici:
            acici.return_value.open.return_value = BytesIO(b'{"ok":true,"applicationId":"test-123"}')
            self.assertEqual(staj_gonderim._lever_gonder(paket, b"%PDF-ornek", kanal), ("basarili", "test-123"))
            istek = acici.return_value.open.call_args.args[0]
            self.assertEqual(istek.method, "POST")
            self.assertIn("/v0/postings/firma/ilan-1?", istek.full_url)
            self.assertIn(b'name="resume"; filename="KariyerOrkestra-CV.pdf"', istek.data)
            self.assertIn(b"%PDF-ornek", istek.data)
            acici.return_value.open.side_effect = URLError("bağlantı kesildi")
            self.assertEqual(staj_gonderim._lever_gonder(paket, b"%PDF-ornek", kanal), ("belirsiz", None))
