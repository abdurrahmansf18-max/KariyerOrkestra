import asyncio
import base64
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ortak import SEMA, json_oku, json_yaz
from motor import hafiza, kuyruk, olaylar, sohbet, yurutucu
from saglayicilar import taban, yoneticisi


class MotorTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run = Path(tmp.name)
        for mod in (kuyruk, olaylar):
            p = patch.object(mod,"RUN",self.run)
            p.start()
            self.addCleanup(p.stop)
        kuyruk.sira = asyncio.Lock()

    async def test_sira_ve_iptal(self):
        sirada = []
        async def islem(id, data):
            sirada.append(id)
            await asyncio.sleep(20)
        a, b = [kuyruk.basla(islem,dict(tur="analiz"))["id"] for i in range(2)]
        await asyncio.sleep(.02)
        self.assertEqual(sirada,[a])
        self.assertEqual((await kuyruk.iptal(a))["kod"],"KULLANICI_IPTAL")
        self.assertEqual((await kuyruk.iptal(b))["durum"],"iptal")
        self.assertNotEqual(a,b)

    async def test_tekrar_ve_geri(self):
        id="2026-12-16-1"
        (self.run/id).mkdir()
        olaylar.durum(id, "sirada", tur="analiz")
        m = yurutucu.Motor(id)
        hatalar = [ValueError(), yurutucu.Kusur("kimlik hatası"), ValueError(), None]
        async def dene():
            x = hatalar.pop(0)
            if x:
                raise x
        with self.assertRaises(ValueError):
            await m.adim("test",dene)
        self.assertEqual(hatalar,[None])
        self.assertEqual(m.tur,3)
        txt=(self.run/id/"kararlar.jsonl").read_text()
        for tip in ("geri-gonder","yeniden-dene","dur"):
            self.assertEqual(txt.count('"'+tip+'"'),1)

    def test_rol(self):
        a = dict(varsayilan=dict(saglayici="codex",model="gpt-5",efor="medium"),
                 roller={"sef":None,"profil-github":dict(saglayici="claude",model="default",efor=None)},
                 zamanlama=False)
        self.assertEqual(yoneticisi.sec(a,"sef"),a["varsayilan"])
        self.assertEqual(yoneticisi.sec(a,"profil-github")["saglayici"],"claude")
        with self.assertRaises(ValueError):
            yoneticisi.sec(dict(varsayilan=None,roller={},zamanlama=False),"sef")
        with self.assertRaises(ValueError):
            yoneticisi.denetle(dict(varsayilan=dict(saglayici="sahte",model="test",efor=None),roller={},zamanlama=False))
        bos = dict(id="codex",ad="OpenAI Codex",kurulu=True,bagli=False,hesap=None,plan=None,
                   yetenekler=dict(model_listesi=False,efor_secimi=False,kota_5_saat=False,kota_haftalik=False,hesap_degistirme=True,giris_turu="device_or_url"),
                   modeller=[],kotalar=[])
        with patch.object(yoneticisi,"durum",return_value=bos):
            with self.assertRaises(ValueError):
                yoneticisi.denetle(a)

    def test_yetenek(self):
        for id, adapter in taban.ADAPTOR.items():
            with patch("shutil.which",return_value=None):
                d=taban.durum(id)
                self.assertFalse(d["kurulu"])
                self.assertFalse(d["kotalar"])
            meta = dict(connected=True, windows=[], models=[])
            with patch("shutil.which",return_value=id), patch.object(adapter,"bilgi",return_value=meta):
                d=taban.durum(id)
                SEMA["saglayici-durum"].validate(d)
                self.assertTrue(d["bagli"])
                self.assertFalse(d["yetenekler"]["kota_5_saat"])
                self.assertFalse(d["yetenekler"]["kota_haftalik"])
                if id!="claude":
                    meta["windows"]=[dict(window="5 saatlik",group="A",remaining=21,reset=None)]
                    self.assertEqual(taban.durum(id)["kotalar"][0]["kalan_yuzde"],21)

    async def test_sohbet_dosya_ve_cakisma(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        kok = Path(tmp.name)
        (kok / "sohbetler").mkdir()
        (kok / "hafiza").mkdir()
        for f in ("aday-tercihleri.md", "elenen-firmalar.md", "ekip-talepleri.md", "hedefler.md"):
            (kok / "hafiza" / f).write_text("# Baslik\n")
        json_yaz(kok / "ayarlar.json", dict(varsayilan=dict(saglayici="sahte", model="test", efor=None), roller={}, zamanlama=False))
        json_yaz(kok / "tercihler.json", {})
        json_yaz(kok / "onay-listesi.json", [])

        depo = {"profil": None, "taslak": None, "fotograf": False}
        sha = "b" * 64
        async def sahte_http(url, data=None, raw=False):
            if url.endswith("/profil"):
                return depo
            if url.endswith("/metin"):
                return {"metin": base64.b64decode(data["veri"]).decode()}
            if url.endswith("/fotograf"):
                depo["fotograf"] = True
                return {"var": True, "boyut": 12}
            if url.endswith("/github"):
                return {"kullanici": data["kullanici"], "depolar": [{"name": "demo-app", "html_url": "https://github.com/u/demo-app", "description": "FastAPI demo", "fork": False, "archived": False}]}
            if url.endswith("/taslak"):
                depo["taslak"] = dict(data, taslak_surumu=123)
                return depo
            if url.endswith("/onayla"):
                depo["profil"] = dict(depo["taslak"], durum="onayli", profil_surumu=1)
                depo["taslak"] = None
                return {"profil_surumu": 1, "durum": "onayli"}
            if url.endswith("/genel-cv"):
                return {"pdf": sha + ".pdf", "sha256": sha, "sayfa_sayisi": 1}
            raise AssertionError(url)

        with patch.object(sohbet, "ROOT", kok), patch.object(sohbet, "ONAY", kok / "onay-listesi.json"), \
             patch.object(hafiza, "ROOT", kok), patch.object(hafiza, "H", kok / "hafiza"), \
             patch.object(sohbet, "http", side_effect=sahte_http), patch.dict(os.environ, {"IZOLE_KABUL": "1"}):
            c = sohbet.olustur()
            dosya = [{"ad": "cv.txt", "veri": base64.b64encode(b"Ali Yilmaz Python").decode()}]
            r1 = await sohbet.konus(c["id"], "", dosya)
            self.assertTrue(r1.get("taslak_guncellendi"))
            self.assertEqual(depo["taslak"]["kisisel"]["sehir"], "İstanbul")
            self.assertEqual(depo["taslak"]["beceriler"][0]["ad"], "Python")

            # Sohbete görsel yükleyince profil fotoğrafı olarak kaydedilir
            r_foto = await sohbet.konus(c["id"], "", [{"ad": "foto.png", "veri": base64.b64encode(b"\x89PNG").decode()}])
            self.assertTrue(depo["fotograf"])
            self.assertIn("Profil fotoğrafın kaydedildi", r_foto["metin"])

            # GitHub linki verilince otomatik depoları çeker ve C / C++ / C# çakışmaz!
            r_gh = await sohbet.konus(c["id"], "https://github.com/testuser projelerime bak")
            self.assertEqual(depo["taslak"]["projeler"][0]["ad"], "demo-app")
            beceri_adlari = {b["ad"] for b in depo["taslak"]["beceriler"]}
            self.assertTrue({"C", "C++", "C#"} <= beceri_adlari)
            self.assertIsNone(r_gh.get("bekleyen_degisiklik"))
            self.assertEqual(r_gh.get("taslak_surumu"), 123)

            # Kayıtlı şehir değişmek istenince önce onay ister, üzerine yazmaz
            r2 = await sohbet.konus(c["id"], "Şehrimi İzmir yap")
            self.assertEqual(r2["bekleyen_degisiklik"]["durum"], "bekliyor")
            self.assertEqual(depo["taslak"]["kisisel"]["sehir"], "İstanbul")

            # Vazgeçince eski bilgi korunur
            await sohbet.onay_isle(c["id"], "vazgec")
            self.assertEqual(depo["taslak"]["kisisel"]["sehir"], "İstanbul")

            # Tekrar isteyip onaylayınca güncellenir
            await sohbet.konus(c["id"], "Şehrimi İzmir yap")
            r3 = await sohbet.konus(c["id"], "evet")
            self.assertTrue(r3.get("taslak_guncellendi"))
            self.assertEqual(depo["taslak"]["kisisel"]["sehir"], "İzmir")

            # 5 dosyadan fazlası ve yasak uzantı reddedilir
            with self.assertRaises(ValueError):
                await sohbet.konus(c["id"], "", dosya * 6)
            with self.assertRaises(ValueError):
                await sohbet.konus(c["id"], "", [{"ad": "x.exe", "veri": base64.b64encode(b"x").decode()}])

            # Profil onaylı değilken 'ilan ara' çalıştırma açmaz, önce onay ister
            with patch.object(sohbet, "basla") as mock_basla:
                r_bekle = await sohbet.konus(c["id"], "Bana ilan ara")
                mock_basla.assert_not_called()
                self.assertTrue(r_bekle.get("taslak_guncellendi"))
                # Sohbetten tek tıkla taslağı onaylayıp CV PDF + ilan keşfini başlatır
                mock_basla.return_value = {"id": "2026-12-18-1"}
                r_devam = await sohbet.onay_ve_devam(c["id"], 123, "cv_ve_ilan")
                self.assertEqual(r_devam["cv_pdf"]["dosya"], sha + ".pdf")
                self.assertEqual(r_devam["calistirma"]["id"], "2026-12-18-1")
                mock_basla.assert_called_once()
                # Profil onaylıyken 'CV hazırla' doğrudan gerçek PDF döndürür
                r_cv = await sohbet.konus(c["id"], "Bana CV hazırla")
                self.assertEqual(r_cv["cv_pdf"]["dosya"], sha + ".pdf")

    async def test_sayfa_tasma_revize_ve_hafiza(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        kok = Path(tmp.name)
        (kok / "hafiza").mkdir()
        (kok / "calistirmalar").mkdir()
        for f in ("aday-tercihleri.md", "elenen-firmalar.md", "basvuru-dersleri.md", "hedefler.md"):
            (kok / "hafiza" / f).write_text("# Baslik\n")
        json_yaz(kok / "ayarlar.json", dict(varsayilan=dict(saglayici="sahte", model="test", efor=None), roller={}, zamanlama=False))
        json_yaz(kok / "tercihler.json", dict(vatandaslik="tc_vatandasi", cv_dili="turkce", sablon="sade"))
        json_yaz(kok / "onay-listesi.json", [])

        profil_onayli = {
            "sema_surumu": 1, "profil_surumu": 1, "durum": "onayli",
            "kisisel": {"ad_soyad": "Ali Yılmaz", "dogrulandi": True},
            "egitim": [{"id": "egt-1", "kurum": "ODTÜ", "dogrulandi": True}],
            "deneyim": [], "projeler": [],
            "beceriler": [{"id": "bcr-1", "ad": "Python", "dogrulandi": True}],
            "diller": [], "sertifikalar": [],
        }
        ilan = {
            "id": "ilan-1", "firma": "OrnekTech", "baslik": "Python Stajyeri",
            "konum": "Ankara", "url": "https://example.org/ilan", "metin": "Python yaz stajı ilanı.",
            "kaynak": "greenhouse",
        }
        uygunluk = {"ilan_id": "ilan-1", "kosul": "teyit", "kanit": "", "gerekce": "Teyit gerekli"}
        derle_sayac = {"n": 0}
        sha = "a" * 64

        async def sahte_http(url, data=None, raw=False):
            if url.endswith("/profil"):
                return {"profil": profil_onayli, "taslak": None}
            if url.endswith("/derle"):
                derle_sayac["n"] += 1
                # İlk derlemede 2 sayfa simüle et → otomatik 1 sayfa kısaltma turunu tetikle
                return {"pdf": sha + ".pdf", "sha256": sha, "sayfa_sayisi": 2 if derle_sayac["n"] == 1 else 1}
            raise AssertionError(url)

        async def direkt_cagir(id, ad, fn, http_fn):
            return await fn()

        run_id = "2026-12-17-1"
        (kok / "calistirmalar" / run_id).mkdir()
        with patch.object(hafiza, "ROOT", kok), patch.object(hafiza, "H", kok / "hafiza"), \
             patch.object(hafiza, "ONAY", kok / "onay-listesi.json"), \
             patch.object(yurutucu, "ROOT", kok), patch.object(yurutucu, "H", kok / "hafiza"), \
             patch.object(yurutucu, "ONAY", kok / "onay-listesi.json"), \
             patch.object(olaylar, "RUN", kok / "calistirmalar"), \
             patch.object(yurutucu, "http", side_effect=sahte_http), \
             patch.object(yurutucu, "cagir", side_effect=direkt_cagir), \
             patch.dict(os.environ, {"IZOLE_KABUL": "1"}):
            olaylar.durum(run_id, "sirada", tur="tek-ilan-hazirla")
            m = yurutucu.Motor(run_id)
            await m.paket(1, {"ilan": ilan, "uygunluk": uygunluk}, profil_onayli)
            self.assertEqual(derle_sayac["n"], 2)
            liste = json_oku(kok / "onay-listesi.json")
            self.assertEqual(len(liste), 1)
            self.assertEqual(liste[0]["sayfa_sayisi"], 1)
            self.assertEqual(liste[0]["kayitlar"], ["egt-1"])
            self.assertIn("OrnekTech", liste[0]["metin"])

            # Paket revizyonu mevcut paketi günceller ve yaşayan hafızaya işler
            run2 = "2026-12-17-2"
            (kok / "calistirmalar" / run2).mkdir()
            olaylar.durum(run2, "sirada", tur="paket-revize")
            await yurutucu.Motor(run2).yurut({"tur": "paket-revize", "paket_id": liste[0]["id"], "not": "Daha kısa yaz"})
            guncel = json_oku(kok / "onay-listesi.json")[0]
            self.assertIn("Daha kısa yaz", guncel["metin"])
            self.assertIn("REVİZYON", hafiza.oku_hafiza()["basvuru_dersleri"])

            # Reddetme otomatik olarak yaşayan hafızaya işlenir
            hafiza.degistir(guncel["id"], {"durum": "reddedildi", "not": "Sektör ilgisiz"})
            self.assertIn("RED · OrnekTech", hafiza.oku_hafiza()["basvuru_dersleri"])
