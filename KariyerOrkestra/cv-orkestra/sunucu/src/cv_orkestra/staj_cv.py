"""Taşınabilir CV rolü, profil onayı ve doğrulanmış PDF üretimi."""
from __future__ import annotations

import json
import re
import shutil
import tempfile
import zipfile
from datetime import date
from pathlib import Path

from . import basvurular, belgeler, ilanlar, profil, stajlar
from .ortak import KullaniciHatasi, json_oku, sha256_bayt

ROLLER = Path(__file__).with_name("v1_rolleri")
CV_BOLUMLERI = profil.LISTE_BOLUMLERI
EPOSTA = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def profil_kaydi(ad: str, eposta: str, sehir: str, beceriler: str, projeler: str, kurum: str,
                 bolum: str, derece: str) -> dict:
    if not EPOSTA.fullmatch(eposta):
        raise KullaniciHatasi("Geçerli bir e-posta adresi girin.")
    egitim = []
    if kurum or bolum or derece:
        if not (kurum and bolum and derece):
            raise KullaniciHatasi("Eğitim için kurum, bölüm ve dereceyi birlikte girin.")
        egitim = [{"id": "egt-01", "kurum": kurum, "bolum": bolum, "derece": derece, "kaynak": "kullanici"}]
    teknik = list(dict.fromkeys(s.strip() for s in re.split(r"[,;\n]", beceriler) if s.strip()))
    proje_listesi = []
    for satir in projeler.splitlines():
        if not satir.strip():
            continue
        baslik, ayirac, metin = satir.partition("|")
        baslik, metin = baslik.strip(), metin.strip()
        if not (baslik and ayirac and metin):
            raise KullaniciHatasi("Projeleri Proje | Yaptığınız iş biçiminde yazın.")
        numara = len(proje_listesi) + 1
        proje_listesi.append({
            "id": f"prj-{numara:02d}", "ad": baslik, "tur": "kisisel", "kaynak": "kullanici",
            "maddeler": [{"id": f"prj-{numara:02d}-m1", "metin": metin}],
        })
    if not (egitim or teknik or proje_listesi):
        raise KullaniciHatasi("En az bir eğitim, beceri veya proje ekleyin.")
    if len(teknik) > 30 or len(proje_listesi) > 15:
        raise KullaniciHatasi("En fazla 30 beceri ve 15 proje girin.")
    return {
        "kisisel": {"ad_soyad": ad, "eposta": eposta, "sehir": sehir or None},
        "egitim": egitim, "projeler": proje_listesi,
        "beceriler": [{"id": f"bcr-{i:02d}", "ad": beceri, "kategori": "diger", "kaynak": "kullanici"}
                     for i, beceri in enumerate(teknik, start=1)],
    }


def taslak(depo) -> dict | None:
    return json_oku(depo.taslak_yolu)


def ilan_getir(depo, kimlik: int) -> dict:
    ilan = ilanlar.ilan_getir(depo, kimlik)
    if (ilan.get("son_basvuru_tarihi") or "9999-12-31")[:10] < date.today().isoformat():
        raise KullaniciHatasi("Bu ilanın son başvuru tarihi geçmiş.")
    siniflandirma = {**ilan, "metin": ""} if ilan["kaynak_site"] == stajlar.TURKIYE_DIZIN_KODU else ilan
    if ilan["durum"] != "aktif" or not stajlar.yazilim_staji(siniflandirma) or not stajlar.turkiye_ilani(ilan):
        raise KullaniciHatasi("Bu ilan etkin yazılım stajı listesinde bulunmuyor.")
    return ilan


def cv_kayitlari(kisi: dict) -> dict:
    onay = profil.etkin_dogrulanmis(kisi)
    return {bolum: {kayit["id"]: kayit for kayit in kisi.get(bolum, []) if onay.get(kayit["id"])}
            for bolum in CV_BOLUMLERI}


def gorev(depo, ilan_id: int) -> str:
    kisi = profil.guncel_profil(depo)
    ilan = ilan_getir(depo, ilan_id)
    kayitlar = {
        bolum: [{alan: deger for alan, deger in kayit.items()
                 if alan not in {"github", "url", "kaynak", "dogrulandi"}} for kayit in ogeler.values()]
        for bolum, ogeler in cv_kayitlari(kisi).items()
    }
    veri = {
        "ilan": {alan: ilan[alan] for alan in ("id", "pozisyon", "sirket", "metin")},
        "profil_surumu": kisi["profil_surumu"], "kayitlar": kayitlar,
    }
    veri_bloku = json.dumps(veri, ensure_ascii=False, indent=2).replace(chr(96), r"\u0060")
    sinir = chr(96) * 3
    return (ROLLER / "profil-cv.md").read_text(encoding="utf-8") + f"\n\nGirdi:\n\n{sinir}json\n{veri_bloku}\n{sinir}\n"


def secim_kodla(ilan: dict, kayitlar: dict) -> dict:
    ilan_kelimeleri = set(stajlar.kelimeler(ilan["pozisyon"] + " " + ilan["metin"]).split())
    sonuc = {}
    for bolum, ogeler in kayitlar.items():
        def uyum(oge: dict) -> int:
            alanlar = ("ad", "kurum", "unvan", "aciklama", "bolum", "dil")
            metin = " ".join(str(oge.get(alan) or "") for alan in alanlar)
            metin += " " + " ".join(m["metin"] for m in oge.get("maddeler", []))
            ortak = ilan_kelimeleri.intersection(stajlar.kelimeler(metin).split())
            return len(ortak - {"ve", "ile", "bir", "and", "the", "for", "of"})
        sayi = {"beceriler": 12, "egitim": 2, "projeler": 3, "deneyim": 3}.get(bolum, 2)
        sonuc[bolum] = [oge["id"] for oge in sorted(ogeler.values(), key=uyum, reverse=True)[:sayi]]
    return sonuc


def icerik_olustur(kisi: dict, ilan: dict, ajan_secimi: str = "") -> dict:
    kayitlar = cv_kayitlari(kisi)
    if ajan_secimi:
        try:
            sonuc = json.loads(ajan_secimi)
        except ValueError as hata:
            raise KullaniciHatasi("Ajan yanıtı geçerli bir JSON nesnesi olmalı.") from hata
        if (not isinstance(sonuc, dict) or set(sonuc) != {"ilan_id", "profil_surumu", "bolumler"}
                or sonuc.get("ilan_id") != ilan["id"] or sonuc.get("profil_surumu") != kisi["profil_surumu"]):
            raise KullaniciHatasi("Ajan yanıtı bu ilana ve güncel onaylı profile ait olmalı.")
        secim = sonuc["bolumler"]
    else:
        secim = secim_kodla(ilan, kayitlar)
    if not isinstance(secim, dict) or set(secim) - set(CV_BOLUMLERI):
        raise KullaniciHatasi("Ajan yanıtındaki CV bölümleri geçersiz.")
    bolumler = []
    for bolum in CV_BOLUMLERI:
        kimlikler = secim.get(bolum, [])
        if (not isinstance(kimlikler, list) or len(kimlikler) > 30
                or any(not isinstance(k, str) or k not in kayitlar[bolum] for k in kimlikler)
                or len(set(kimlikler)) != len(kimlikler)):
            raise KullaniciHatasi(f"{bolum}: Sadece tekil ve onaylı profil kayıtları kullanılabilir.")
        if not kimlikler:
            continue
        ogeler = []
        for kimlik in kimlikler:
            kayit = kayitlar[bolum][kimlik]
            ogeler.append({
                "profil_id": kimlik,
                "maddeler": [{"metin": madde["metin"], "kaynaklar": [madde["id"]], "donusum": "aynen"}
                             for madde in kayit.get("maddeler", [])[:4]],
            })
        bolumler.append({"tur": bolum, "ogeler": ogeler})
    if not bolumler:
        raise KullaniciHatasi("CV için en az bir onaylı profil kaydı seçilmeli.")
    return {"dil": "tr", "bolumler": bolumler}


def cv_uret(depo, ilan_id: int, beklenen_surumu: int, ajan_secimi: str = "") -> int:
    kisi = profil.guncel_profil(depo)
    if kisi["profil_surumu"] != beklenen_surumu:
        raise KullaniciHatasi("Profil değişti. Güncel profili açıp CV'yi yeniden hazırlayın.")
    ilan = ilan_getir(depo, ilan_id)
    icerik = icerik_olustur(kisi, ilan, ajan_secimi)
    if any(sorun["onem"] == "kritik" for sorun in belgeler.icerik_denetle(kisi, icerik)):
        raise KullaniciHatasi("CV'nin onaylı profil kayıtlarıyla uyumu doğrulanamadı.")
    kayit = depo.db.execute("SELECT id FROM basvuru WHERE ilan_id = ?", (ilan_id,)).fetchone()
    if kayit:
        basvuru_id = kayit["id"]
    else:
        gosterim = ilanlar.gosterim_kaydet(depo, "bekleyenler", [ilan_id])["gosterim_id"]
        kanal = ilan.get("basvuru_kanali")
        basvuru_id = basvurular.basvuru_olustur(depo, gosterim, 1, kanal if kanal in basvurular.KANALLAR else "form")["basvuru_id"]
    belge = belgeler.cv_olustur(depo, basvuru_id, icerik, "sade")
    inceleme = belgeler.pdf_incele(depo, belge["belge_id"])
    sayfalar = inceleme.get("sayfa_goruntuleri", [])
    if sayfalar:
        shutil.rmtree(Path(sayfalar[0]).parent)
    return belge["belge_id"]


def son_cv(depo, ilan_id: int) -> dict | None:
    satir = depo.db.execute(
        "SELECT b.* FROM belge b JOIN basvuru a ON a.id = b.basvuru_id "
        "WHERE a.ilan_id = ? AND b.tur = 'cv' ORDER BY b.surum DESC LIMIT 1", (ilan_id,),
    ).fetchone()
    return dict(satir) if satir else None


def pdf_oku(depo, belge_id: int) -> bytes:
    belge = depo.db.execute("SELECT pdf_dosya, bayt_sha256 FROM belge WHERE id = ? AND tur = 'cv'", (belge_id,)).fetchone()
    if belge is None or not belge["pdf_dosya"]:
        raise KullaniciHatasi("CV PDF'i bulunamadı.")
    try:
        veri = depo.yol(belge["pdf_dosya"]).read_bytes()
    except OSError as hata:
        raise KullaniciHatasi("CV PDF dosyası okunamadı.") from hata
    if sha256_bayt(veri) != belge["bayt_sha256"]:
        raise KullaniciHatasi("CV PDF dosyasının bütünlüğü doğrulanamadı.")
    return veri


def profil_gorevi(depo, dosya_adi: str, veri: bytes) -> str:
    uzanti = Path(dosya_adi).suffix.lower()
    if uzanti not in {".pdf", ".docx", ".txt"} or not veri:
        raise KullaniciHatasi("PDF, DOCX veya TXT biçiminde boş olmayan bir CV seçin.")
    if uzanti == ".docx":
        from io import BytesIO

        try:
            with zipfile.ZipFile(BytesIO(veri)) as belge:
                if sum(oge.file_size for oge in belge.infolist()) > 30_000_000:
                    raise KullaniciHatasi("DOCX belgesinin açılmış boyutu çok büyük.")
        except zipfile.BadZipFile as hata:
            raise KullaniciHatasi("DOCX dosyası okunamadı.") from hata
    if uzanti == ".pdf":
        import pymupdf

        try:
            with pymupdf.open(stream=veri, filetype="pdf") as belge:
                if belge.needs_pass or belge.page_count > 20:
                    raise KullaniciHatasi("PDF en fazla 20 sayfa olmalı ve parola koruması içermemeli.")
        except (ValueError, RuntimeError) as hata:
            raise KullaniciHatasi("PDF dosyası okunamadı.") from hata
    with tempfile.TemporaryDirectory(prefix="kariyer-cv-") as gecici:
        # Ayrı belgelerin aynı dosya adını kullanması kaynak CV'yi ezmemeli.
        yol = Path(gecici) / f"cv-{sha256_bayt(veri)[:24]}{uzanti}"
        yol.write_bytes(veri)
        try:
            cikti = profil.cv_metne_cevir(depo, str(yol))
        except (ValueError, KeyError, OSError, RuntimeError) as hata:
            raise KullaniciHatasi("CV okunamadı. Dosyayı veya biçimini kontrol edin.") from hata
    if not cikti["karakter"]:
        raise KullaniciHatasi("CV'den metin okunamadı. Metin katmanı olan PDF, DOCX veya TXT kullanın.")
    if len(cikti["metin"]) > 40_000:
        raise KullaniciHatasi("CV metni çok uzun. Daha kısa bir dosya kullanın.")
    rol = (ROLLER / "profil-cikar.md").read_text(encoding="utf-8")
    metin = json.dumps({"cv_metni": cikti["metin"]}, ensure_ascii=False)
    return rol + "\n\nGirdi JSON:\n\n" + metin + "\n"
