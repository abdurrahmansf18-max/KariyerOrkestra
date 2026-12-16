import asyncio
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from ortak import SEMA
from . import agy, claude, codex, sahte
from .metadata import env

ADAPTOR = {"codex": codex, "agy": agy, "claude": claude}
AD = dict(codex="OpenAI Codex", agy="Google Antigravity", claude="Claude Code")
AJANS = Path("/app/ajans")


def _sahte_izinli():
    return os.getenv("IZOLE_KABUL") == "1"


def _json_coz(metin):
    s = (metin or "").strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s)
        s = re.sub(r"\s*```$", "", s).strip()
    return json.loads(s)


def durum(id):
    if id == "sahte":
        if not _sahte_izinli():
            raise ValueError("Test sağlayıcısı devre dışı")
        bilgi = dict(connected=True, models=[dict(id="test", name="Test", efforts=[], default=None)])
        ad, binary = "Test", None
    else:
        if id not in ADAPTOR:
            raise ValueError()
        binary = shutil.which(id)
        ad, bilgi = AD[id], {}
        if binary:
            try:
                with tempfile.TemporaryDirectory() as cwd:
                    bilgi = ADAPTOR[id].bilgi(binary, cwd)
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
                pass
    bagli = bool(bilgi.get("connected"))
    modeller = [dict(id=m["id"], ad=m["name"], eforlar=m["efforts"], varsayilan_efor=m["default"] or None)
                for m in bilgi.get("models", [])] if bagli else []
    kotalar = [dict(pencere=k["window"], kalan_yuzde=k["remaining"], yenilenme=k["reset"] or None,
                    grup=k["group"] or ad) for k in bilgi.get("windows", [])
               if k["window"] in ("5 saatlik", "Haftalık")] if bagli else []
    yetenekler = dict(model_listesi=bool(modeller), efor_secimi=any(m["eforlar"] for m in modeller),
                      kota_5_saat=any(k["pencere"] == "5 saatlik" for k in kotalar),
                      kota_haftalik=any(k["pencere"] == "Haftalık" for k in kotalar),
                      hesap_degistirme=bool(binary), giris_turu="device_or_url" if binary else "yok")
    sonuc = dict(id=id, ad=ad, kurulu=bool(binary) or id == "sahte", bagli=bagli,
                 hesap=bilgi.get("account") or None, plan=bilgi.get("plan") or None,
                 yetenekler=yetenekler, modeller=modeller, kotalar=kotalar)
    SEMA["saglayici-durum"].validate(sonuc)
    return sonuc


async def calistir(rol, secim, veri):
    id, model, efor = (secim[k] for k in ("saglayici", "model", "efor"))
    if id == "sahte":
        if not _sahte_izinli():
            raise ValueError("Test sağlayıcısı devre dışı")
        return sahte.yanit(rol, veri)
    if id not in ADAPTOR:
        raise ValueError()
    if not re.fullmatch(r"[a-zA-Z0-9][\w./:-]{0,120}", model):
        raise ValueError()
    if efor and efor not in ("minimal", "low", "medium", "high", "xhigh", "max", "ultra", "persistent", "none"):
        raise ValueError()
    dosya = AJANS / ("SEF.md" if rol == "sef" else f"roller/{rol}.md")
    kural = "\n".join(p.read_text() for p in sorted((AJANS / "context").glob("*.md")))
    metin = kural + "\n" + dosya.read_text() + "\nVERİ\n" + json.dumps(veri, ensure_ascii=False)
    if id == "agy":
        metin = json.dumps({"event": "user", "message": {"content": metin}}) + "\n"
    with tempfile.TemporaryDirectory() as cwd:
        proc = await asyncio.create_subprocess_exec(
            *ADAPTOR[id].komut(model, efor), cwd=cwd,
            env=env(), stdin=-1, stdout=-1, stderr=-3, start_new_session=True,
        )
        try:
            ham, _ = await asyncio.wait_for(proc.communicate(metin.encode()), 120)
        finally:
            if proc.returncode is None:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                await proc.wait()
    if proc.returncode:
        raise RuntimeError("Sağlayıcı yanıt vermedi")
    if id == "agy":
        ham = next((x["result"]["response"] for x in map(json.loads, ham.splitlines())
                    if x.get("event") == "result" and x["result"]["status"] == "SUCCESS"), "")
    else:
        ham = ham.decode("utf-8", errors="replace")
    return _json_coz(ham)
