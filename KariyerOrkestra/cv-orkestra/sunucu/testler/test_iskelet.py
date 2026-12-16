"""Yapı testleri: yalnızca standart kütüphane, ağ ve e-posta yok.

Çalıştırma (cv-orkestra/sunucu klasöründen):
    python -X utf8 -m unittest discover -s testler -v
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SUNUCU = Path(__file__).resolve().parents[1]
EKLENTI = SUNUCU.parent
PROJE = EKLENTI.parent
sys.path.insert(0, str(SUNUCU / "src"))

from cv_orkestra import araclar, ayarlar, hooklar, veritabani  # noqa: E402

TASARIM_02 = PROJE / "tasarim" / "02-veri-modeli.md"
TASARIM_03 = PROJE / "tasarim" / "03-teknik-secimler.md"


def hook_girdisi(arac: str, izin_modu: str = "default", **girdi) -> dict:
    return {
        "session_id": "test",
        "hook_event_name": "PreToolUse",
        "tool_name": arac,
        "tool_input": girdi,
        "permission_mode": izin_modu,
    }


def karar(sonuc: dict) -> str:
    return sonuc["hookSpecificOutput"]["permissionDecision"]


EKLENTI_ONEK = "mcp__plugin_cv-orkestra_cv-orkestra__"
PLANLI_ONEK = "mcp__cvo-planli__"


class SemaTestleri(unittest.TestCase):
    def test_sema_tasarim_belgesiyle_ayni(self):
        if not TASARIM_02.exists():
            self.skipTest("tasarim klasörü yok")
        md = TASARIM_02.read_text(encoding="utf-8")
        beklenen = re.search(r"```sql\n(--.*?CREATE TABLE planli_arama.*?)```", md, re.S).group(1)
        self.assertEqual(veritabani.sema_metni(), beklenen, "sema.sql ile 02-veri-modeli.md ayrıştı")

    def test_bos_veritabani_kurulur_ve_ikinci_acilis_bozmaz(self):
        with tempfile.TemporaryDirectory() as klasor:
            yol = Path(klasor) / "t.sqlite"
            b = veritabani.ac(yol)
            self.assertEqual(b.execute("PRAGMA user_version").fetchone()[0], veritabani.SEMA_SURUMU)
            self.assertEqual(b.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            self.assertEqual(b.execute("PRAGMA journal_mode").fetchone()[0].lower(), "wal")
            tablolar = {r[0] for r in b.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for t in ("ilan", "basvuru", "belge", "gonderim_paketi", "onay_talebi", "onay", "gonderim"):
                self.assertIn(t, tablolar)
            b.close()
            b = veritabani.ac(yol)  # ikinci açılış şemayı yeniden kurmaya çalışmaz
            b.close()

    def test_surumsuz_tablolu_veritabani_reddedilir(self):
        with tempfile.TemporaryDirectory() as klasor:
            yol = Path(klasor) / "t.sqlite"
            c = sqlite3.connect(yol)
            c.execute("CREATE TABLE yabanci(x)")
            c.commit()
            c.close()
            with self.assertRaises(RuntimeError):
                veritabani.ac(yol)

    def test_yeni_surumlu_veritabani_reddedilir(self):
        with tempfile.TemporaryDirectory() as klasor:
            yol = Path(klasor) / "t.sqlite"
            c = sqlite3.connect(yol)
            c.execute(f"PRAGMA user_version = {veritabani.SEMA_SURUMU + 1}")
            c.close()
            with self.assertRaises(RuntimeError):
                veritabani.ac(yol)


class AyarTestleri(unittest.TestCase):
    def test_mod(self):
        self.assertEqual(ayarlar.mod({}), ayarlar.ETKILESIMLI)
        self.assertEqual(ayarlar.mod({"CV_ORKESTRA_MOD": "etkilesimli"}), ayarlar.ETKILESIMLI)
        self.assertEqual(ayarlar.mod({"CV_ORKESTRA_MOD": "planli"}), ayarlar.PLANLI)
        # Tanınmayan değer kısıtlayıcı moda düşer
        self.assertEqual(ayarlar.mod({"CV_ORKESTRA_MOD": "bilinmeyen"}), ayarlar.PLANLI)
        self.assertEqual(ayarlar.mod({"CV_ORKESTRA_MOD": ""}), ayarlar.PLANLI)

    def test_veri_klasoru_gecersiz_kilma(self):
        self.assertEqual(ayarlar.veri_klasoru({"CV_ORKESTRA_VERI": "X:/deneme"}), Path("X:/deneme"))
        self.assertEqual(
            ayarlar.veritabani_yolu({"CV_ORKESTRA_VERI": "X:/deneme"}), Path("X:/deneme/cv-orkestra.sqlite")
        )

    def test_veri_klasoru_belgeler_altinda(self):
        yol = ayarlar.veri_klasoru({})
        self.assertEqual(yol.name, "CV Orkestra")
        self.assertTrue(yol.is_absolute())

    def test_klasorleri_olustur(self):
        with tempfile.TemporaryDirectory() as klasor:
            ayarlar.klasorleri_olustur(Path(klasor))
            for alt in ayarlar.ALT_KLASORLER:
                self.assertTrue((Path(klasor) / alt).is_dir(), alt)


class AracKaydiTestleri(unittest.TestCase):
    def test_kayit_tasarim_tablosuyla_ayni(self):
        if not TASARIM_03.exists():
            self.skipTest("tasarim klasörü yok")
        md = TASARIM_03.read_text(encoding="utf-8")
        tablo = re.search(r"\*\*Sunucunun araçları:\*\*\s*\n((?:\|.*\n)+)", md).group(1)
        beklenen = set()
        for satir in tablo.splitlines()[2:]:
            hucre = satir.split("|")[2]
            beklenen |= set(re.findall(r"`([a-z_]+)`", hucre))
        self.assertEqual(set(araclar.KAYIT), beklenen)

    def test_planli_mod_tasarim_tablosuyla_ayni(self):
        planli = {a.ad for a in araclar.secili_araclar(ayarlar.PLANLI)}
        self.assertEqual(
            planli,
            {
                "profil_oku", "tercihler_oku",
                "arastirma_baslat", "arastirma_bitir",
                "ilanlari_kaydet", "jobspy_ara", "ilan_listele", "degerlendirme_kaydet",  # jobspy_ara: C68
            },
        )

    def test_planli_modda_onay_ve_gonderim_yok(self):
        planli = {a.ad for a in araclar.secili_araclar(ayarlar.PLANLI)}
        for ad in ("paket_olustur", "onay_kaydet", "eposta_gonder", "gmail_durumu"):
            self.assertNotIn(ad, planli)
        with self.assertRaises(ValueError):
            araclar.arac(araclar.ONAY_GONDERIM, planli=True)

    def test_etkilesimli_modda_hepsi(self):
        self.assertEqual(len(araclar.secili_araclar(ayarlar.ETKILESIMLI)), len(araclar.KAYIT))

    def test_her_aracin_aciklamasi_var(self):
        for a in araclar.KAYIT.values():
            self.assertTrue(a.aciklama, a.ad)


class SunucuKayitTestleri(unittest.TestCase):
    """mcp paketi gerekmeden, sahte sunucuyla araç kaydını sınar."""

    class SahteSunucu:
        def __init__(self):
            self.araclar = {}

        def add_tool(self, fn, name, description):
            self.araclar[name] = (fn, description)

    class AracHatasi(Exception):
        pass

    def test_kullanici_hatasi_okunur_hataya_cevrilir(self):
        from cv_orkestra import sunucu
        from cv_orkestra.ortak import KullaniciHatasi
        s = self.SahteSunucu()
        sunucu.araclari_kaydet(s, ayarlar.PLANLI, self.AracHatasi)
        self.assertNotIn("eposta_gonder", s.araclar)
        self.assertTrue(s.araclar["profil_oku"][1])

        def kural_ihlali():
            raise KullaniciHatasi("onay yok")

        def beklenmeyen():
            raise RuntimeError("iç hata")

        with self.assertRaisesRegex(self.AracHatasi, "onay yok"):
            sunucu._kullanici_hatasina_cevir(kural_ihlali, self.AracHatasi)()
        with self.assertRaises(RuntimeError):  # iç hatalar ayrıntısıyla modele sızmaz (SDK gizler)
            sunucu._kullanici_hatasina_cevir(beklenmeyen, self.AracHatasi)()

        # C34 (B11): ajanın gönderdiği değerden doğan veritabanı ve tür hataları modele mesajıyla ulaşır
        import sqlite3

        def kisit():
            raise sqlite3.IntegrityError("CHECK constraint failed: oncelik IN ('yuksek','orta','dusuk')")

        def tur_hatasi():
            raise TypeError("object of type 'NoneType' has no len()")

        with self.assertRaisesRegex(self.AracHatasi, "veritabanı kuralına uymuyor.*oncelik"):
            sunucu._kullanici_hatasina_cevir(kisit, self.AracHatasi)()
        with self.assertRaisesRegex(self.AracHatasi, "Beklenmeyen değer türü.*NoneType"):
            sunucu._kullanici_hatasina_cevir(tur_hatasi, self.AracHatasi)()

    def test_imza_korunur(self):
        import inspect
        from cv_orkestra import sunucu
        s = self.SahteSunucu()
        sunucu.araclari_kaydet(s, ayarlar.ETKILESIMLI, self.AracHatasi)
        imza = inspect.signature(s.araclar["eposta_gonder"][0])
        self.assertEqual(list(imza.parameters), ["basvuru_id", "onay_id"])



if __name__ == '__main__':
    unittest.main()
