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

        depo = {"profil": None, "taslak": None}
        async def sahte_http(url, data=None, raw=False):
            if url.endswith("/profil"):
                return depo
            if url.endswith("/metin"):
                return {"metin": base64.b64decode(data["veri"]).decode()}
            if url.endswith("/taslak"):
                depo["taslak"] = data
                return depo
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
