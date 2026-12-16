import json
import unittest
from io import BytesIO
from unittest.mock import patch
from ortak import KullaniciHatasi
from src import stajlar
from src.csv_liste import csv_liste

class Ilan(unittest.TestCase):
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

    def test_kanonik_url(self):
        from src.ilanlar import kanonik_url
        self.assertEqual(kanonik_url("http://www.Site.com/a/b/?utm_source=x&id=3&gclid=9#k"), "https://site.com/a/b?id=3")
        self.assertIsNone(kanonik_url("ilan metni"))

    def test_tekillik_ve_kara_liste(self):
        from src.app import filtrele
        a = dict(firma="Örnek Ltd. Şti.", baslik="Software Intern", konum="Ankara",
                 url="https://example.org/a", kaynak="elle", sektor="Enerji",
                 metin="International students are eligible.")
        self.assertEqual(len(filtrele([a, dict(a, url=a["url"]+"?utm_source=z")], {})), 1)
        self.assertEqual(filtrele([a], {"firmalar":["Ornek"]}), [])
        self.assertEqual(filtrele([a], {"sektorler":["enerji"]}), [])
        self.assertEqual(filtrele([dict(a, son_tarih="2020-01-01")], {}), [])
        self.assertEqual(filtrele([dict(a, konum="Berlin")], {}), [])
        self.assertEqual(filtrele([dict(a, baslik="Junior Developer")], {})[0]["uygunluk"]["kanit"], a["metin"])
    def test_yazilim_dallari_ve_ileri_seviye(self):
        aday = {"pozisyon": "Embedded Software Intern", "metin": "Students welcome"}
        self.assertTrue(stajlar.yazilim_staji(aday))
        self.assertTrue(stajlar.yazilim_staji({**aday, "pozisyon": "Veri Bilimi Stajyeri"}))
        self.assertFalse(stajlar.yazilim_staji({**aday, "pozisyon": "Senior Software Developer Intern"}))
        self.assertFalse(stajlar.yazilim_staji({**aday, "metin": "En az 3 yıl deneyim zorunlu."}))
        self.assertTrue(stajlar.yazilim_staji({**aday, "metin": "En az 3 yıl deneyim tercih sebebidir."}))
        self.assertFalse(stajlar.yazilim_staji({**aday, "pozisyon": "Marketing Intern", "metin": "Weekly reporting and data collection."}))

    def test_dreamwork(self):
        from src.staj_dizin import _ilan
        a = dict(id="demo", company="Örnek", title="Software Intern", location="Ankara",
                 locationCountryCode="TR", url="https://www.dreamworkhq.com/job/demo")
        self.assertEqual(_ilan(a, "2026-12-16")["sirket"], "Örnek")
        self.assertIsNone(_ilan(dict(a, locationCountryCode="US"), "2026-12-16"))

    def test_coklu_platformlar(self):
        from src import platformlar
        from src.app import filtrele, aktar
        self.assertEqual(platformlar.pano_coz("https://boards.greenhouse.io/ornek"), ("greenhouse", "ornek"))
        self.assertEqual(platformlar.pano_coz("https://jobs.ashbyhq.com/ornek"), ("ashby", "ornek"))
        self.assertEqual(platformlar.pano_coz("https://apply.workable.com/ornek"), ("workable", "ornek"))
        gh = platformlar.greenhouse_ayristir({"jobs": [{"title": "Software Intern", "absolute_url": "https://boards.greenhouse.io/ornek/jobs/1", "location": {"name": "Ankara, Turkey"}, "content": "<p>Python</p>"}]}, "Ornek")
        ab = platformlar.ashby_ayristir({"jobs": [{"title": "Backend Intern", "jobUrl": "https://jobs.ashbyhq.com/ornek/1", "location": "Istanbul", "descriptionPlain": "Python backend"}]}, "Ornek")
        wk = platformlar.workable_ayristir({"jobs": [{"title": "Junior Software Engineer", "url": "https://apply.workable.com/ornek/j/1", "city": "Ankara", "country": "Turkey", "description": "<p>Go and SQL</p>"}]}, "Ornek")
        rm = platformlar.remotive_ayristir({"jobs": [{"title": "Junior Software Developer", "url": "https://remotive.com/remote-jobs/software-dev/1", "company_name": "GlobalTech", "candidate_required_location": "Worldwide", "description": "<p>Python API</p>"}]})
        self.assertEqual(len(filtrele([aktar(x, x["kaynak"]) for x in gh + ab + wk], {})), 3)
        self.assertEqual(len(filtrele([aktar(x, "remotive") for x in rm], {"calisma": ["uzaktan"]})), 1)
        self.assertEqual(filtrele([aktar(x, "remotive") for x in rm], {"calisma": ["ofis"]}), [])

    def test_jobspy_ve_apify_yedek(self):
        from src import apify_kaynak, jobspy_kaynak
        from src.app import aktar, filtrele
        js = jobspy_kaynak.ayristir([{"sirket": "Tekno", "pozisyon": "Software Intern", "sehir": "Ankara", "ulke": "Türkiye", "url": "https://www.linkedin.com/jobs/view/123", "metin": "Python internship"}])
        self.assertEqual(len(filtrele([aktar(x, "jobspy") for x in js], {})), 1)
        ap = apify_kaynak.ayristir([{"companyName": "Anka Yazılım", "jobTitle": "Yazılım Stajyeri", "city": "Ankara", "jobUrl": "https://www.kariyer.net/is-ilani/ornek-123", "descriptionText": "Python ve SQL stajı."}])
        self.assertEqual(len(filtrele([aktar(x, "apify") for x in ap], {})), 1)
        with patch.dict("os.environ", {"APIFY_TOKEN": ""}, clear=False):
            liste, uyari = apify_kaynak.ara(["sahip~kariyer-net"], {})
            self.assertEqual(liste, [])
            self.assertTrue(uyari and "APIFY_TOKEN" in uyari[0])
