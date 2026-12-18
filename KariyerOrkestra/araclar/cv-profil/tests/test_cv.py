import base64
import json
import unittest
from tempfile import TemporaryDirectory

from ortak import KullaniciHatasi
from sozlesme.dogrula import ROOT
from src import app

class Profil(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = app.depo = app.Depo(tmp.name)
        self.p = json.loads((ROOT / "ornekler/profil.json").read_text())
        self.v = app.islem("POST", "/taslak", self.p)["taslak"]["taslak_surumu"]
        self.req = dict(sablon="sade", dil="tr", profil_surumu=1, kayitlar=["egt-1", "bcr-1"])

    def onay(self):
        app.islem("POST", "/onayla", {"taslak_surumu": self.v})

    def test_uydurma(self):
        with self.assertRaises(KullaniciHatasi):
            app.derle(self.d, self.req)
        self.onay()
        for fark in [dict(kayitlar=["prj-yok"]), dict(profil_surumu=2), dict(kayitlar=[])]:
            with self.assertRaises(ValueError):
                app.derle(self.d, self.req | fark)
        self.assertFalse((self.d.kok / "belgeler").exists())

    def test_surum(self):
        self.onay()
        self.p["kisisel"]["sehir"] = "İzmir"
        t = app.islem("POST", "/taslak", self.p)["taslak"]
        self.assertFalse(t["kisisel"]["dogrulandi"])
        with self.assertRaises(KullaniciHatasi):
            self.onay()
        self.v = t["taslak_surumu"]
        self.onay()
        self.assertEqual(app.profil.guncel_profil(self.d)["profil_surumu"], 2)

    def test_metin(self):
        for ad, icerik, beklenen in [
            ("cv.txt", b"Python", "Python"),
            ("not.md", b"# Proje\nFastAPI", "FastAPI"),
            ("veri.json", b'{"ad":"Ali"}', '"ad": "Ali"'),
            ("liste.csv", b"beceri,seviye\nPython,Ileri\n", "Python | Ileri"),
        ]:
            data = dict(ad=ad, veri=base64.b64encode(icerik).decode())
            self.assertIn(beklenen, app.islem("POST", "/metin", data)["metin"])
        with self.assertRaises(ValueError):
            app.islem("POST", "/metin", dict(ad="foto.exe", veri=base64.b64encode(b"x").decode()))

    def test_istege_bagli_profil(self):
        minimal = {
            "kisisel": {"sehir": "İstanbul"},
            "egitim": [{"id": "egt-min", "kurum": "İTÜ"}],
            "deneyim": [],
            "projeler": [],
            "beceriler": [{"id": "bcr-min", "ad": "Python"}],
            "diller": [{"id": "dil-min", "dil": "İngilizce"}],
            "sertifikalar": [],
        }
        t = app.islem("POST", "/taslak", minimal)["taslak"]
        onay = app.islem("POST", "/onayla", {"taslak_surumu": t["taslak_surumu"]})
        self.assertEqual(onay["durum"], "onayli")
        for sablon in ("sade", "moderncv"):
            out = app.derle(self.d, dict(sablon=sablon, dil="tr", profil_surumu=onay["profil_surumu"], kayitlar=["egt-min", "bcr-min", "dil-min"]))
            self.assertTrue(app.oku(self.d, out["pdf"]).startswith(b"%PDF"))

    def test_pdf(self):
        self.onay()
        for sablon in ["sade", "moderncv"]:
            with self.subTest(sablon=sablon):
                self.req["sablon"] = sablon
                out = app.derle(self.d, self.req)
                self.assertEqual(out["sayfa_sayisi"], 1)
                pdf = app.oku(self.d, out["pdf"])
                self.assertTrue(pdf.startswith(b"%PDF"))
                self.assertEqual(app.derle(self.d, self.req), out)
                (self.d.kok / "belgeler" / out["pdf"]).write_bytes(b"x")
                with self.assertRaises(ValueError):
                    app.oku(self.d, out["pdf"])

    def test_ozel_ozet_ve_genel_cv(self):
        self.onay()
        out = app.derle(self.d, self.req | {
            "ozet": {"metin": "Python ve yazılım stajı odaklı bilgisayar mühendisliği öğrencisi.", "kaynaklar": ["egt-1", "bcr-1"]},
        })
        self.assertEqual(out["sayfa_sayisi"], 1)
        self.assertTrue(app.oku(self.d, out["pdf"]).startswith(b"%PDF"))
        # Kanıtsız özet reddedilir
        with self.assertRaises(ValueError):
            app.derle(self.d, self.req | {"ozet": {"metin": "Uydurma özet", "kaynaklar": ["bcr-yok"]}})
        # Genel CV ilansız olarak tüm onaylı kayıtlardan üretilir
        genel = app.islem("POST", "/genel-cv", {"sablon": "sade", "dil": "tr"})
        self.assertEqual(genel["sayfa_sayisi"], 1)
        self.assertTrue(app.oku(self.d, genel["pdf"]).startswith(b"%PDF"))

    def test_profil_fotografi(self):
        import pymupdf
        self.onay()
        pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 120, 160), False)
        pix.set_rect(pix.irect, (20, 120, 100))
        kayit = app.islem("POST", "/fotograf", {"ad": "vesikalik.png", "veri": base64.b64encode(pix.tobytes("png")).decode()})
        self.assertTrue(kayit["var"])
        self.assertTrue(app.islem("GET", "/profil", {})["fotograf"])
        self.assertTrue(app.islem("GET", "/fotograf", {}).startswith(b"\x89PNG"))
        for sablon in ("sade", "moderncv"):
            out_var = app.islem("POST", "/genel-cv", {"sablon": sablon, "dil": "tr", "fotograf_goster": True})
            out_yok = app.islem("POST", "/genel-cv", {"sablon": sablon, "dil": "tr", "fotograf_goster": False})
            self.assertNotEqual(out_var["sha256"], out_yok["sha256"])
            self.assertTrue(app.oku(self.d, out_var["pdf"]).startswith(b"%PDF"))
        self.assertFalse(app.islem("POST", "/fotograf/sil", {})["var"])
        self.assertIsNone(app.islem("GET", "/fotograf", {}))

    def test_baglanti(self):
        import pymupdf
        import docx
        from io import BytesIO
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        url = "https://example.org/proje"
        with pymupdf.open() as pdf:
            page = pdf.new_page()
            page.insert_text((40, 50), "Proje")
            page.insert_link(dict(kind=pymupdf.LINK_URI, uri=url, **{"from":pymupdf.Rect(40,35,80,55)}))
            ham = pdf.tobytes()
        belge = docx.Document()
        p = belge.add_paragraph()
        link = OxmlElement("w:hyperlink")
        link.set(qn("r:id"), p.part.relate_to(url, RT.HYPERLINK, is_external=True))
        link.append(p.add_run("Proje")._r)
        p._p.append(link)
        buf = BytesIO()
        belge.save(buf)
        for ad, icerik in [("a.pdf",ham), ("a.docx",buf.getvalue())]:
            data = dict(ad=ad, veri=base64.b64encode(icerik).decode())
            self.assertEqual(app.islem("POST", "/metin", data)["baglantilar"][0]["adres"], url)
