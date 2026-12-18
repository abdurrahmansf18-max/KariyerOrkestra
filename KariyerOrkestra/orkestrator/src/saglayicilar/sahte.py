"""Yalnızca izole test verisi için deterministik yanıtlar."""


def yanit(rol, veri):
    if rol == "profil-github":
        return {"profil": veri["ornek"]}
    if rol == "ilan-arastirici":
        return {"ilanlar": [i["id"] for i in veri["ilanlar"]]}
    if rol == "uygunluk-denetcisi":
        return veri["uygunluk"]
    if rol == "cv-basvuru-yazari":
        kimlikler = veri["kimlikler"]
        if veri.get("duzeltme") and "sayfaya taştı" in str(veri["duzeltme"]) and len(kimlikler) > 1:
            kimlikler = kimlikler[:1]
        firma = (veri.get("ilan") or {}).get("firma", "Firma")
        baslik = (veri.get("ilan") or {}).get("baslik", "Staj")
        not_ek = f" ({veri['revize_notu']})" if veri.get("revize_notu") else ""
        return {
            "kayitlar": kimlikler,
            "ozet": {"metin": f"{baslik} pozisyonuna odaklı aday özeti.", "kaynaklar": [kimlikler[0]]},
            "maddeler": {},
            "basvuru_metni": f"Merhaba {firma} ekibi, {baslik} pozisyonu için onaylı profilimdeki projelerle başvuruyorum.{not_ek}",
            "giris": "basvuru",
        }
    if rol == "basvuru-analizcisi":
        return {"ozet": f'{veri["basvuru"]} başvuru, {veri["donus"]} dönüş.', "oneriler":[]}
    soru = veri.get("soru", "").replace("İ", "i").replace("I", "ı").lower()
    dosyalar = veri.get("dosyalar") or []
    gh = veri.get("github_depolari")
    if gh and gh.get("depolar"):
        ilk = gh["depolar"][0]
        return dict(
            yanit="GitHub depolarını inceleyip projelerini taslağa ekledim.",
            tur="profil",
            profil={
                "projeler": [{"ad": ilk["name"], "github": ilk["html_url"], "aciklama": ilk.get("description") or "Açık depo", "tur": "kisisel"}],
                "beceriler": [{"ad": "C", "kategori": "programlama_dili"}, {"ad": "C++", "kategori": "programlama_dili"}, {"ad": "C#", "kategori": "programlama_dili"}],
            },
            eylemler=["genel_cv", "ilan_kesfi"],
        )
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
    if "cv hazırla" in soru or "cv hazirla" in soru:
        return dict(yanit="CV PDF’ini hazırlıyorum.", tur="bilgi", eylemler=["genel_cv"])
    if "ilan ara" in soru:
        return dict(yanit="İlan keşfi.", tur="calistir", akis="kesif-ve-hazirlama", eylemler=["ilan_kesfi"])
    return dict(yanit=f'Bekleyen paket sayısı {veri.get("bekleyen", 0)}.', tur="bilgi")
