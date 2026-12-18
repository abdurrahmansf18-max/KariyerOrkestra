"""CV ve ön yazı üretimi (T3, T7, T8), PDF ön kontrolleri (T4) ve denetim kaydı.

İlke: ajan yalnızca içerik (JSON) üretir. Başlık bilgileri (kurum, unvan, tarih, iletişim)
kod tarafından onaylı profilden alınır; her madde profil kimliklerine dayanmak zorundadır.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import date
from importlib import resources
from pathlib import Path
from typing import Any

from . import profil as profil_mod
from ortak import KullaniciHatasi, json_oku, json_yaz, metin_yaz, sadelestir, sha256_bayt, sha256_metin, simdi

PAKET_SABLONLARI = resources.files(__package__).joinpath("sablonlar")
DERLEME_ZAMAN_ASIMI = 60

BOLUM_ONEKI = {"egitim": "egt", "deneyim": "dny", "projeler": "prj", "beceriler": "bcr", "diller": "dil",
               "sertifikalar": "srt"}
BASLIKLAR = {
    "tr": {"ozet": "Özet", "egitim": "Eğitim", "deneyim": "Deneyim", "projeler": "Projeler", "beceriler": "Beceriler",
           "diller": "Diller", "sertifikalar": "Sertifikalar"},
    "en": {"ozet": "Summary", "egitim": "Education", "deneyim": "Experience", "projeler": "Projects",
           "beceriler": "Skills", "diller": "Languages", "sertifikalar": "Certificates"},
}
KATEGORILER = {
    "tr": {"programlama_dili": "Programlama dilleri", "cerceve": "Çerçeveler ve kütüphaneler", "veritabani": "Veritabanları",
           "arac": "Araçlar", "diger": "Diğer"},
    "en": {"programlama_dili": "Programming Languages", "cerceve": "Frameworks & Libraries", "veritabani": "Databases",
           "arac": "Tools", "diger": "Other"},
}
# İngilizce CV'de profilde "<alan>_en" yoksa kullanılan sabit karşılıklar: yalnızca anlamı tek olan
# dil adları, dil seviyeleri ve yaygın kişisel beceriler. Unvan, bölüm ve proje adı burada yok;
# onlar kullanıcı onaylı "_en" alanından gelir (unvan şişirmesi riski).
SOZLUK_EN = {
    "türkçe": "Turkish", "ingilizce": "English", "almanca": "German", "fransızca": "French", "ispanyolca": "Spanish",
    "italyanca": "Italian", "rusça": "Russian", "arapça": "Arabic", "japonca": "Japanese", "çince": "Chinese",
    "korece": "Korean", "portekizce": "Portuguese", "felemenkçe": "Dutch", "hollandaca": "Dutch", "farsça": "Persian",
    "ana dil": "Native", "anadil": "Native", "başlangıç": "Beginner", "temel": "Elementary", "orta": "Intermediate",
    "orta-ileri": "Upper-Intermediate", "ileri": "Advanced", "akıcı": "Fluent",
    "problem çözme": "Problem Solving", "takım çalışması": "Teamwork", "analitik düşünme": "Analytical Thinking",
    "hızlı öğrenme": "Fast Learning", "planlama": "Planning", "detaylara dikkat": "Attention to Detail",
    "iletişim": "Communication", "liderlik": "Leadership", "zaman yönetimi": "Time Management",
    "eleştirel düşünme": "Critical Thinking", "yaratıcılık": "Creativity", "sunum": "Presentation",
}
TURKCE_HARF = re.compile(r"[çğıöşüÇĞİÖŞÜ]")
# C58 (canlı deneme #12): Türkçe kısaltmalar "May" ve "Mar" İngilizceyle aynı; "May 2024" İngilizce sanıldı. Tam ad.
AYLAR = {"tr": "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split(),
         "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()}
DERECELER = {"tr": {"lisans": "Lisans", "yuksek_lisans": "Yüksek Lisans", "onlisans": "Ön Lisans", "doktora": "Doktora"},
             "en": {"lisans": "B.Sc.", "yuksek_lisans": "M.Sc.", "onlisans": "Associate", "doktora": "Ph.D."}}

# Kullanıcı şablonlarında reddedilen yapılar (derleme ayrıca openin_any=p ve -no-shell-escape ile yapılır)
YASAK_LATEX = re.compile(
    r"\\(write18|immediate|openout|openin|read\b|directlua|luaexec|ShellEscape|includegraphics\s*(\[[^]]*])?\s*\{\s*([A-Za-z]:|/|\.\.)"
    r"|input\s*\{?\s*([A-Za-z]:|/|\\\\|\.\.)|include\s*\{?\s*([A-Za-z]:|/|\.\.)|catcode)"
)


# ---------------------------------------------------------------- LaTeX kaçışı ve Jinja2
_KACIS = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{",
          "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "<": r"\textless{}", ">": r"\textgreater{}",
          "|": r"\textbar{}", "\u2022": r"\textbullet{}", "\u2026": r"\ldots{}", "\u00a0": "~"}
_DESTEKLENEN = re.compile(r"[\u0020-\u007e\u00a0-\u017f\u2013\u2014\u2018\u2019\u201c\u201d\u2022\u2026\u20ac]")


def latex(deger: Any) -> str:
    metin = re.sub(r"\s+", " ", str(deger if deger is not None else "")).strip()
    return "".join(_KACIS.get(c, c) if _DESTEKLENEN.match(c) else "" for c in metin)


def desteklenmeyen_karakterler(metin: str) -> set[str]:
    return {c for c in metin if not c.isspace() and not _DESTEKLENEN.match(c)}


def jinja_ortami(klasor: Path):
    import jinja2
    from jinja2.sandbox import SandboxedEnvironment

    ortam = SandboxedEnvironment(
        loader=jinja2.FileSystemLoader(str(klasor)),
        block_start_string=r"\BLOCK{", block_end_string="}",
        variable_start_string=r"\VAR{", variable_end_string="}",
        comment_start_string=r"\#{", comment_end_string="}",
        trim_blocks=True, lstrip_blocks=True, autoescape=False, keep_trailing_newline=True,
        undefined=jinja2.StrictUndefined,
    )
    ortam.filters["latex"] = latex
    ortam.filters["href"] = href
    return ortam


def href(adres: Any) -> str:
    """\\href'in ilk bağımsız değişkeni için bağlantı (C38): şema yoksa https:// eklenir, boşluk ve URL'de
    geçersiz karakterler yüzde kodlanır, LaTeX'te özel olan % ve # kaçırılır. Görünen metin ayrıca |latex ile basılır.
    Yalnızca http(s) ve mailto: başka şemalar (javascript:, file:) boş bağlantıya döner."""
    from urllib.parse import quote

    adres = str(adres or "").strip()
    if not adres:
        return ""
    if "@" in adres and "/" not in adres and ":" not in adres:
        adres = "mailto:" + adres
    elif not re.match(r"(?i)^(https?://|mailto:)", adres):
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", adres) and not re.match(r"^[^:/]+:\d", adres):
            return ""
        adres = "https://" + adres
    adres = quote(adres, safe=":/?&=@+,;~!$*'()[]-._%")
    return adres.replace("\\", "").replace("%", r"\%").replace("#", r"\#").replace("{", "").replace("}", "")


# ---------------------------------------------------------------- profil fotoğrafı (C38)
FOTOGRAF_DERLEME_ADI = "fotograf.png"
FOTOGRAF_AZAMI_BAYT = 20 * 1024 * 1024
FOTOGRAF_AZAMI_KENAR = 1200  # piksel; CV'de ~3 cm, fazlası yalnızca PDF'i büyütür


def _png_orani(yol: Path) -> float:
    with open(yol, "rb") as f:
        bas = f.read(24)
    gen, yuk = int.from_bytes(bas[16:20], "big"), int.from_bytes(bas[20:24], "big")
    return round(gen / yuk, 4) if gen and yuk else 1.0


def _tarih(metin: str | None, dil: str) -> str:
    if not metin:
        return ""
    m = re.fullmatch(r"(\d{4})-(\d{2})(?:-\d{2})?", str(metin))
    if not m:
        return str(metin)
    return f"{AYLAR[dil][int(m.group(2)) - 1]} {m.group(1)}"


def _aralik(kayit: dict, dil: str) -> str:
    bas = _tarih(kayit.get("baslangic"), dil)
    if kayit.get("bitis"):
        bit = _tarih(kayit.get("bitis"), dil)
    elif bas:
        bit = "Devam ediyor" if dil == "tr" else "Present"
    else:  # hiç tarih yok: tek başına "Present" anlamsız kalıyordu
        bit = "Devam ediyor" if dil == "tr" else "In progress"
    if kayit.get("bitis_beklenen") and kayit.get("bitis"):
        bit += " (beklenen)" if dil == "tr" else " (expected)"
    elif bas and bit == bas:  # tek tarihli kayıt (ör. "Ocak 2026 | 1 ay"): "Ocak 2026 – Ocak 2026" yazılmaz
        return bas
    return f"{bas} – {bit}" if bas else bit


SOZLUKLU_BOLUMLER = ("beceriler", "diller")


def yerel(kayit: dict, alan: str, dil: str, sozluk: bool = False) -> str:
    """Basılacak başlık alanı: İngilizcede önce kullanıcı onaylı '<alan>_en', sonra (dil/beceri adlarında) sabit sözlük."""
    deger = kayit.get(alan)
    if dil != "en" or not deger:
        return deger or ""
    if kayit.get(f"{alan}_en"):
        return kayit[f"{alan}_en"]
    # Türkçe küçük harf: Python "İ".lower() → "i̇" (noktalı) verir, sözlükte eşleşmez
    anahtar = str(deger).strip().replace("İ", "i").replace("I", "ı").lower()
    return SOZLUK_EN.get(anahtar, str(deger)) if sozluk else str(deger)


def cevrilmemis_alanlar(profil: dict, icerik: dict) -> list[dict[str, Any]]:
    """İngilizce CV'de Türkçe kalacak başlık alanları (uyarı): '<kimlik>.<alan>_en' profile eklenmeli."""
    if icerik.get("dil") != "en":
        return []
    kayitlar = {o["id"]: (b, o) for b in profil_mod.LISTE_BOLUMLERI for o in profil.get(b) or [] if "id" in o}
    kullanilan: list[str] = []
    for bolum in icerik.get("bolumler") or []:
        for o in bolum.get("ogeler") or []:
            pid = o.get("profil_id")
            if pid in kayitlar and pid not in kullanilan:
                kullanilan.append(pid)
            if bolum.get("tur") == "projeler" and pid in kayitlar:  # proje satırındaki teknoloji adları
                kullanilan += [b for b in kayitlar[pid][1].get("teknolojiler") or [] if b not in kullanilan]
    sorunlar = []
    for pid in kullanilan:
        bolum, kayit = kayitlar[pid]
        for alan in sorted(profil_mod.EN_ALANLARI.get(bolum, ())):
            basilan = yerel(kayit, alan, "en", bolum in SOZLUKLU_BOLUMLER)
            if TURKCE_HARF.search(basilan):
                sorunlar.append({"konum": f"{pid}.{alan}", "onem": "uyari",
                                 "neden": f"İngilizce CV'de Türkçe basılacak: '{basilan}'. Kullanıcıya İngilizce "
                                          f"karşılığını sor; profile '{alan}_en' olarak ekleyip onaylat"})
    return sorunlar


def kisi_bilgisi(profil: dict) -> dict[str, Any]:
    k = profil.get("kisisel") or {}
    bag = k.get("baglantilar") or {}
    parcalar = (k.get("ad_soyad") or "").split()
    konum = ", ".join(x for x in (k.get("sehir"), k.get("ulke")) if x)
    iletisim = [x for x in (k.get("eposta"), k.get("telefon"), konum, bag.get("linkedin"), bag.get("github"), bag.get("web")) if x]
    return {"ad_soyad": k.get("ad_soyad") or "", "ad": " ".join(parcalar[:-1]) or (parcalar[0] if parcalar else ""),
            "soyad": parcalar[-1] if len(parcalar) > 1 else "", "eposta": k.get("eposta"), "telefon": k.get("telefon"),
            "konum": konum, "linkedin": bag.get("linkedin"), "github": bag.get("github"), "web": bag.get("web"),
            "iletisim": iletisim}


def _oge(tur: str, kayit: dict, dil: str, beceri_adlari: dict[str, str]) -> dict[str, Any]:
    if tur == "egitim":
        derece = DERECELER[dil].get(kayit.get("derece") or "", kayit.get("derece") or "")
        bolum = yerel(kayit, "bolum", dil)
        if dil == "en":  # "B.Sc. in Computer Engineering"
            alt = f"{derece} in {bolum}" if derece and bolum else (derece or bolum)
        else:
            alt = ", ".join(x for x in (bolum, derece) if x)
        if kayit.get("not_ortalamasi"):
            alt += (" — Not ortalaması: " if dil == "tr" else " — GPA: ") + str(kayit["not_ortalamasi"])
        return {"baslik": kayit.get("kurum") or "", "alt_baslik": alt, "tarih": _aralik(kayit, dil), "yer": kayit.get("sehir") or "",
                "url": ""}
    if tur == "deneyim":
        return {"baslik": kayit.get("kurum") or "", "alt_baslik": yerel(kayit, "unvan", dil), "tarih": _aralik(kayit, dil),
                "yer": kayit.get("sehir") or "", "url": ""}
    if tur == "projeler":
        teknolojiler = ", ".join(filter(None, (beceri_adlari.get(b, "") for b in kayit.get("teknolojiler") or [])))
        tarih = _aralik(kayit, dil) if kayit.get("baslangic") or kayit.get("bitis") else ""
        gh_url = kayit.get("github") or ""
        gh_kisa = re.sub(r"^https?://(www\.)?", "", gh_url).rstrip("/")
        return {"baslik": yerel(kayit, "ad", dil), "alt_baslik": teknolojiler, "tarih": tarih, "yer": gh_kisa,
                "url": gh_url}
    if tur == "sertifikalar":
        return {"baslik": yerel(kayit, "ad", dil), "alt_baslik": kayit.get("kurum") or "", "tarih": _tarih(kayit.get("tarih"), dil),
                "yer": "", "url": kayit.get("url") or ""}
    raise KullaniciHatasi(f"Bilinmeyen bölüm türü: {tur}")


def icerik_denetle(profil: dict, icerik: dict) -> list[dict[str, Any]]:
    """Kod denetimi (T8): her kimliğin etkin doğrulanmış olması; kimliksiz madde kritik."""
    sorunlar: list[dict[str, Any]] = []
    gecerli = profil_mod.etkin_dogrulanmis(profil)

    def kontrol(konum: str, kimlikler: list[str] | None, gerekli: bool = True) -> None:
        if not kimlikler:
            if gerekli:
                sorunlar.append({"konum": konum, "onem": "kritik", "neden": "Kaynak kimliği yok"})
            return
        for k in kimlikler:
            if k not in gecerli:
                sorunlar.append({"konum": konum, "onem": "kritik", "neden": f"Profilde olmayan kaynak: {k}"})
            elif not gecerli[k]:
                sorunlar.append({"konum": konum, "onem": "kritik", "neden": f"Doğrulanmamış kaynak: {k}"})

    if profil.get("durum") != "onayli":
        sorunlar.append({"konum": "profil", "onem": "kritik", "neden": "Profil onaylı değil"})
    if icerik.get("dil") not in ("tr", "en"):
        sorunlar.append({"konum": "dil", "onem": "kritik", "neden": "dil 'tr' ya da 'en' olmalı"})
    ozet = icerik.get("ozet") or {}
    if ozet.get("metin"):
        kontrol("ozet", ozet.get("kaynaklar"))
    for i, bolum in enumerate(icerik.get("bolumler") or []):
        tur = bolum.get("tur")
        if tur not in BOLUM_ONEKI:
            sorunlar.append({"konum": f"bolumler[{i}]", "onem": "kritik", "neden": f"Bilinmeyen bölüm türü: {tur}"})
            continue
        for j, oge in enumerate(bolum.get("ogeler") or []):
            konum = f"bolumler[{i}].ogeler[{j}]"
            pid = oge.get("profil_id")
            kontrol(konum + ".profil_id", [pid] if pid else None)
            if pid and not pid.startswith(BOLUM_ONEKI[tur] + "-"):
                sorunlar.append({"konum": konum, "onem": "kritik", "neden": f"{pid} '{tur}' bölümüne ait değil"})
            for m, madde in enumerate(oge.get("maddeler") or []):
                if not str(madde.get("metin") or "").strip():
                    sorunlar.append({"konum": f"{konum}.maddeler[{m}]", "onem": "uyari", "neden": "Boş madde"})
                kontrol(f"{konum}.maddeler[{m}]", madde.get("kaynaklar"))
    metinler = [ozet.get("metin") or ""] + [
        str(m.get("metin") or "") for b in icerik.get("bolumler") or [] for o in b.get("ogeler") or [] for m in o.get("maddeler") or []
    ]
    garip = set().union(*(desteklenmeyen_karakterler(t) for t in metinler))
    if garip:
        sorunlar.append({"konum": "metin", "onem": "uyari", "neden": f"PDF'e konamayan karakterler çıkarıldı: {''.join(sorted(garip))}"})
    sorunlar += cevrilmemis_alanlar(profil, icerik)
    return sorunlar


def baglam(profil: dict, icerik: dict, fotograf: Path | None = None) -> dict[str, Any]:
    """fotograf (C38): kayıtlı fotoğraf (fotograf_yolu) ya da None. Şablon derleme klasöründeki kopyayı kisi.fotograf
    adıyla basar; kisi.fotograf_oran = genişlik / yükseklik (kırpılmış çerçevede bozmadan doldurmak için)."""
    dil = icerik.get("dil") if icerik.get("dil") in ("tr", "en") else "tr"
    kayitlar = {o["id"]: o for b in profil_mod.LISTE_BOLUMLERI for o in profil.get(b) or []}
    beceri_adlari = {b["id"]: yerel(b, "ad", dil, True) for b in profil.get("beceriler") or []}
    bolumler = []
    for bolum in icerik.get("bolumler") or []:
        tur = bolum.get("tur")
        if tur not in BOLUM_ONEKI:
            continue
        ogeler_girdi = [o for o in bolum.get("ogeler") or [] if o.get("profil_id") in kayitlar]
        if tur == "beceriler":
            gruplar: dict[str, list[str]] = {}
            for o in ogeler_girdi:
                b = kayitlar[o["profil_id"]]
                ad = beceri_adlari.get(b["id"]) or ""
                if ad:
                    gruplar.setdefault(b.get("kategori") or "diger", []).append(ad)
            if gruplar:
                ogeler = [{"baslik": KATEGORILER[dil].get(k, k), "alt_baslik": ", ".join(v), "url": "", "maddeler": []}
                          for k, v in gruplar.items()]
                bolumler.append({"tur": tur, "baslik": BASLIKLAR[dil][tur], "duz": True, "ogeler": ogeler})
            continue
        if tur == "diller":
            ogeler = [{"baslik": yerel(kayitlar[o["profil_id"]], "dil", dil, True),
                       "alt_baslik": yerel(kayitlar[o["profil_id"]], "seviye", dil, True), "url": "", "maddeler": []}
                      for o in ogeler_girdi
                      if yerel(kayitlar[o["profil_id"]], "dil", dil, True) or yerel(kayitlar[o["profil_id"]], "seviye", dil, True)]
            if ogeler:
                bolumler.append({"tur": tur, "baslik": BASLIKLAR[dil][tur], "duz": True, "ogeler": ogeler})
            continue
        ogeler = []
        for o in ogeler_girdi:
            oge = _oge(tur, kayitlar[o["profil_id"]], dil, beceri_adlari)
            oge["maddeler"] = [str(m.get("metin")) for m in o.get("maddeler") or [] if str(m.get("metin") or "").strip()]
            ogeler.append(oge)
        bolumler.append({"tur": tur, "baslik": BASLIKLAR[dil][tur], "duz": False, "ogeler": ogeler})
    kisi = kisi_bilgisi(profil)
    kisi["fotograf"], kisi["fotograf_oran"] = (FOTOGRAF_DERLEME_ADI, _png_orani(fotograf)) if fotograf else (None, 1.0)
    return {"dil": dil, "kisi": kisi, "basliklar": BASLIKLAR[dil],
            "ozet": (icerik.get("ozet") or {}).get("metin"), "bolumler": bolumler}


# ---------------------------------------------------------------- derleme
def derle(tex: str, motor: str, ek_dosyalar: Path | None = None, tek_dosyalar: dict[str, Path] | None = None) -> bytes:
    """Geçici klasörde latexmk ile derler; PDF baytlarını döndürür.

    Güvenlik: -no-shell-escape; openin_any=p / openout_any=p ile mutlak yollar ve üst
    klasörler okunamaz (kullanıcı şablonunun diskteki dosyaları PDF'e gömmesini önler).
    """
    if motor not in ("pdflatex", "xelatex"):
        raise KullaniciHatasi("motor: pdflatex | xelatex")
    klasor = Path(tempfile.mkdtemp(prefix="cvo-derleme-"))
    try:
        if ek_dosyalar is not None:
            for f in ek_dosyalar.iterdir():
                if f.is_file() and f.suffix not in (".j2",) and f.name != "sablon.json":
                    shutil.copy2(f, klasor / f.name)
        for ad, kaynak in (tek_dosyalar or {}).items():  # C38: profil fotoğrafı (göreli adla, derleme klasöründe)
            shutil.copy2(kaynak, klasor / ad)
        (klasor / "belge.tex").write_text(tex, encoding="utf-8")
        ortam = dict(os.environ, openin_any="p", openout_any="p", TEXMFOUTPUT=str(klasor))
        komut = ["latexmk", "-pdf" if motor == "pdflatex" else "-xelatex", "-interaction=nonstopmode", "-halt-on-error",
                 "-no-shell-escape", "-file-line-error", "belge.tex"]
        try:
            sonuc = subprocess.run(komut, cwd=klasor, env=ortam, capture_output=True, timeout=DERLEME_ZAMAN_ASIMI,
                                   stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            raise KullaniciHatasi(f"LaTeX derlemesi {DERLEME_ZAMAN_ASIMI} saniyede bitmedi") from None
        except FileNotFoundError:
            raise KullaniciHatasi("latexmk bulunamadı; TeX Live kurulu olmalı") from None
        pdf = klasor / "belge.pdf"
        if sonuc.returncode != 0 or not pdf.exists():
            gunluk = (klasor / "belge.log").read_text(encoding="utf-8", errors="replace") if (klasor / "belge.log").exists() else ""
            raise KullaniciHatasi("LaTeX derlemesi başarısız: " + latex_hata_ozeti(gunluk))
        return pdf.read_bytes()
    finally:
        shutil.rmtree(klasor, ignore_errors=True)


def latex_hata_ozeti(gunluk: str, en_cok: int = 8) -> str:
    """C45: LaTeX günlüğünden hata özeti. "! Undefined control sequence." tek başına hangi komutun
    tanımsız olduğunu söylemez; asıl bilgi birkaç satır aşağıdaki "l.42 \\komut" satırındadır. Her hata satırına
    o satırı (satır numarası ve hatanın geçtiği yer) eklenir; böylece ajan hatayı tahminle düzeltmez.

    C49 (canlı deneme #5): derleme -file-line-error ile yapılır, hata satırı "!" ile değil "./belge.tex:48: …" ile
    başlar; bu biçime de aynı ek yapılır. Tanımsız komutta, TeX'in "top line" dediği hatadan sonraki ilk satırın
    sonundaki komut adı da verilir: hata bir makronun içindeyse "l.<n>" satırı yalnızca makroyu (ör. \\cvhead)
    gösterir, tanımsız olan (ör. \\parGitHub) yalnızca o satırdadır."""
    satirlar = gunluk.splitlines()
    hatalar: list[str] = []
    for i, s in enumerate(satirlar):
        if not (s.startswith("!") or ":error" in s or re.match(r"^.*:\d+: ", s)):
            continue
        sonraki = satirlar[i + 1:i + 8]
        ekler = []
        if "Undefined control sequence" in s and sonraki:
            tanimsiz = re.search(r"(\\[A-Za-z@]+)\s*$", sonraki[0])
            if tanimsiz:
                ekler.append(f"tanımsız komut: {tanimsiz.group(1)}")
        yer = next((x.strip() for x in sonraki if re.match(r"^l\.\d+", x)), None)
        if yer:
            ekler.append(yer)
        hatalar.append(f"{s} ({'; '.join(ekler)})" if ekler else s)
        if len(hatalar) >= en_cok:
            break
    return " | ".join(hatalar or satirlar[-en_cok:])


def _render(sablon_klasoru: Path, ana_dosya: str, baglam_: dict) -> str:
    import jinja2

    try:
        return jinja_ortami(sablon_klasoru).get_template(ana_dosya).render(**baglam_)
    except jinja2.UndefinedError as e:
        raise KullaniciHatasi(f"Şablon işlenemedi: {e}. Kullanılabilir değişkenler: {', '.join(sorted(baglam_))} "
                              "(alanları sablon-uyarlayici talimatındaki 'Şablon bağlamı' bölümünde)") from None
    except jinja2.TemplateError as e:
        raise KullaniciHatasi(f"Şablon işlenemedi: {e}") from None
