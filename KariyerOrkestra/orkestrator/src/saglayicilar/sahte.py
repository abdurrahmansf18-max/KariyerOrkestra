"""Yalnızca izole test verisi için deterministik yanıtlar."""


def yanit(rol, veri):
    if rol == "profil-github":
        return {"profil": veri["ornek"]}
    if rol == "ilan-arastirici":
        return {"ilanlar": [i["id"] for i in veri["ilanlar"]]}
    if rol == "uygunluk-denetcisi":
        return veri["uygunluk"]
    if rol == "cv-basvuru-yazari":
        return {"kayitlar": veri["kimlikler"], "giris": "ilgi"}
    if rol == "basvuru-analizcisi":
        return {"ozet": f'{veri["basvuru"]} başvuru, {veri["donus"]} dönüş.', "oneriler":[]}
    soru = veri.get("soru", "").replace("İ", "i").replace("I", "ı").lower()
    dosyalar = veri.get("dosyalar") or []
    if dosyalar:
        return dict(
            yanit="Dosyadan profil bilgilerini çıkardım.",
            tur="profil",
            profil={
                "kisisel": {"ad_soyad": "Ali Yılmaz", "sehir": "İstanbul"},
                "beceriler": [{"ad": "Python", "kategori": "programlama_dili"}],
            },
        )
    if "ajan ekle" in soru or "onay kutusunu kaldır" in soru:
        return dict(yanit="Ekip talebi.", tur="ekip")
    if "izmir" in soru:
        return dict(yanit="Şehir değişikliğini hazırladım.", tur="profil", profil={"kisisel": {"sehir": "İzmir"}})
    if "ankara" in soru:
        return dict(yanit="Ankara önceliği.", tur="tercih", tercihler={"sehirler":["Ankara"]})
    if "ilan ara" in soru:
        return dict(yanit="İlan keşfi.", tur="calistir", akis="kesif-ve-hazirlama")
    return dict(yanit=f'Bekleyen paket sayısı {veri.get("bekleyen", 0)}.', tur="bilgi")
