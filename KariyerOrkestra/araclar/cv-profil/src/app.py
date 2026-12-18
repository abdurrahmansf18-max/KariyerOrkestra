import base64
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

import pymupdf

from ortak import SEMA, json_oku, kilit, sha256_bayt, sun
from . import belgeler, github, profil
from .depo import Depo

depo = Depo(os.getenv("VERI", "/veri"))


def _sayfa_sayisi(pdf: bytes) -> int:
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        return len(doc)


def _derle_ve_kaydet(d, p, icerik, sablon):
    if sablon not in ("moderncv", "sade"):
        raise ValueError()
    if any(s["onem"] == "kritik" for s in belgeler.icerik_denetle(p, icerik)):
        raise ValueError()
    dizin = Path(str(belgeler.PAKET_SABLONLARI)) / sablon
    tex = belgeler._render(dizin, "cv.tex.j2", belgeler.baglam(p, icerik))
    pdf = belgeler.derle(tex, "pdflatex", dizin)
    imza = sha256_bayt(pdf)
    klasor = d.kok / "belgeler"
    klasor.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=klasor, delete=False) as f:
        f.write(pdf)
    os.replace(f.name, klasor / (imza + ".pdf"))
    return {"pdf": imza + ".pdf", "sha256": imza, "sayfa_sayisi": _sayfa_sayisi(pdf)}


def derle(d, veri):
    p = profil.guncel_profil(d)
    SEMA["profil"].validate(p)
    secim = veri["kayitlar"]
    sablon = veri["sablon"]
    if (p["profil_surumu"] != veri["profil_surumu"] or sablon not in ("moderncv", "sade")
            or not isinstance(secim, list) or not secim or len(set(secim)) != len(secim)):
        raise ValueError()
    ozel_maddeler = veri.get("maddeler") or {}
    if not isinstance(ozel_maddeler, dict):
        raise ValueError()
    icerik = {"dil": veri["dil"], "bolumler": []}
    ozet = veri.get("ozet")
    if isinstance(ozet, dict) and str(ozet.get("metin") or "").strip():
        icerik["ozet"] = {"metin": str(ozet["metin"]).strip(), "kaynaklar": list(ozet.get("kaynaklar") or [])}
    kalan = set(secim)
    for tur in profil.LISTE_BOLUMLERI:
        ogeler = []
        for kayit in p[tur]:
            if kayit["id"] in kalan:
                kalan.remove(kayit["id"])
                kid = kayit["id"]
                if kid in ozel_maddeler and isinstance(ozel_maddeler[kid], list):
                    maddeler = [
                        dict(metin=str(m["metin"]).strip(), kaynaklar=list(m.get("kaynaklar") or []))
                        for m in ozel_maddeler[kid]
                        if isinstance(m, dict) and str(m.get("metin") or "").strip()
                    ]
                else:
                    maddeler = [dict(metin=m["metin"], kaynaklar=[m["id"]])
                                for m in kayit.get("maddeler", [])]
                    if not maddeler and tur == "projeler" and str(kayit.get("aciklama") or "").strip():
                        maddeler = [dict(metin=str(kayit["aciklama"]).strip(), kaynaklar=[kid])]
                ogeler.append(dict(profil_id=kid, maddeler=maddeler))
        if ogeler:
            icerik["bolumler"].append(dict(tur=tur, ogeler=ogeler))
    if kalan:
        raise ValueError()
    return _derle_ve_kaydet(d, p, icerik, sablon)


def genel_cv(d, veri):
    """İlana özel filtre olmadan, adayın onaylı profilinin tamamından genel CV PDF'i üretir."""
    p = profil.guncel_profil(d)
    SEMA["profil"].validate(p)
    sablon = veri.get("sablon") or "sade"
    dil = veri.get("dil") or "tr"
    if dil not in ("tr", "en"):
        dil = "tr"
    icerik = {"dil": dil, "bolumler": []}
    ozet = veri.get("ozet")
    if isinstance(ozet, dict) and str(ozet.get("metin") or "").strip():
        icerik["ozet"] = {"metin": str(ozet["metin"]).strip(), "kaynaklar": list(ozet.get("kaynaklar") or [])}
    for tur in profil.LISTE_BOLUMLERI:
        ogeler = []
        for kayit in p[tur]:
            if kayit.get("dogrulandi") is True:
                maddeler = [dict(metin=m["metin"], kaynaklar=[m["id"]])
                            for m in kayit.get("maddeler", [])]
                if not maddeler and tur == "projeler" and str(kayit.get("aciklama") or "").strip():
                    maddeler = [dict(metin=str(kayit["aciklama"]).strip(), kaynaklar=[kayit["id"]])]
                ogeler.append(dict(profil_id=kayit["id"], maddeler=maddeler))
        if ogeler:
            icerik["bolumler"].append(dict(tur=tur, ogeler=ogeler))
    return _derle_ve_kaydet(d, p, icerik, sablon)


def oku(d, ad):
    if not re.fullmatch(r"[0-9a-f]{64}\.pdf", ad):
        raise ValueError()
    pdf = (d.kok / "belgeler" / ad).read_bytes()
    if sha256_bayt(pdf) != ad[:-4]:
        raise ValueError()
    return pdf


def islem(method, path, data):
    if method == "GET":
        if path == "/profil":
            return {"profil": json_oku(depo.profil_yolu), "taslak": json_oku(depo.taslak_yolu)}
        if path.startswith("/pdf/"):
            return oku(depo, path[5:])
        return
    if path == "/github":
        return github.github_depolari_listele(depo, data["kullanici"])
    if path == "/metin":
        ext = Path(data["ad"]).suffix.lower()
        if ext not in (".pdf", ".docx", ".txt", ".md", ".json", ".csv"):
            raise ValueError()
        raw = base64.b64decode(data["veri"], validate=True)
        if len(raw) > 10 * 1024 * 1024:
            raise ValueError()
        with NamedTemporaryFile(suffix=ext) as f:
            f.write(raw)
            f.flush()
            return profil.cv_metne_cevir(depo, f.name)
    with kilit(depo.kok / "profil.kilit"):
        if path == "/taslak":
            profil.profil_taslak_kaydet(depo, data)
            return islem("GET", "/profil", {})
        if path == "/onayla":
            return profil.profil_onayla(depo, data["taslak_surumu"])
        if path == "/derle":
            return derle(depo, data)
        if path == "/genel-cv":
            return genel_cv(depo, data or {})


if __name__ == "__main__":
    sun(islem)
