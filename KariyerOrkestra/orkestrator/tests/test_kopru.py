import unittest
from motor.kopru import isle, bekleyen


class Bilet(unittest.IsolatedAsyncioTestCase):
    async def test_tek_kullanim(self):
        async def islem():
            return "ok"
        sonuc = {}
        bekleyen["demo"] = ("ilan-kesfi", islem, sonuc)
        with self.assertRaises(ValueError):
            await isle("paket-hazirlama","demo")
        await isle("ilan-kesfi","demo")
        self.assertEqual(sonuc["veri"], "ok")
        with self.assertRaises(ValueError):
            await isle("ilan-kesfi","demo")
