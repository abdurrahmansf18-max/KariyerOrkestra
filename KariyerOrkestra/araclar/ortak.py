"""Araçlar ve orkestra için ortak dosya ve HTTP işlemleri."""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class KullaniciHatasi(RuntimeError):
    """Modele/kullanıcıya olduğu gibi gösterilecek, beklenen hata (kural ihlali, eksik veri)."""


def simdi() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def zaman_coz(metin: str) -> datetime:
    return datetime.fromisoformat(metin)


def sha256_bayt(veri: bytes) -> str:
    return hashlib.sha256(veri).hexdigest()


def sha256_metin(metin: str) -> str:
    return sha256_bayt(metin.encode("utf-8"))


def sha256_dosya(yol: Path) -> str:
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for parca in iter(lambda: f.read(1 << 16), b""):
            h.update(parca)
    return h.hexdigest()


_TR = str.maketrans("çğıöşüÇĞİÖŞÜâîûÂÎÛ", "cgiosuCGIOSUaiuAIU")


def sadelestir(metin: str) -> str:
    """Türkçe karakterleri sadeleştirir, küçük harfe çevirir, harf/rakam dışını '-' yapar."""
    metin = metin.translate(_TR)
    metin = unicodedata.normalize("NFKD", metin).encode("ascii", "ignore").decode()
    metin = re.sub(r"[^a-zA-Z0-9]+", "-", metin).strip("-").lower()
    return metin or "adsiz"


def json_oku(yol: Path, varsayilan: Any = None) -> Any:
    if not yol.exists():
        return varsayilan
    return json.loads(yol.read_text(encoding="utf-8"))


def json_yaz(yol: Path, veri: Any) -> None:
    """Atomik yazma: geçici dosyaya yazıp yerine taşır."""
    metin_yaz(yol, json.dumps(veri, ensure_ascii=False, indent=2) + "\n")


def metin_yaz(yol: Path, metin: str) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    fd, gecici = tempfile.mkstemp(dir=yol.parent, prefix=".yaziliyor-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(metin)
        os.replace(gecici, yol)
    except BaseException:
        Path(gecici).unlink(missing_ok=True)
        raise


def json_alan(deger: Any) -> str | None:
    return None if deger is None else json.dumps(deger, ensure_ascii=False)


def satir_sozluk(satir: Any) -> dict[str, Any] | None:
    return None if satir is None else {k: satir[k] for k in satir.keys()}


from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from time import monotonic, sleep
from sozlesme.dogrula import semalar
from jsonschema import ValidationError

SEMA = semalar()


@contextmanager
def kilit(dizin):
    dizin.parent.mkdir(parents=True, exist_ok=True)
    son = monotonic() + 10
    while True:
        try:
            dizin.mkdir()
            break
        except FileExistsError:
            if monotonic() >= son:
                raise KullaniciHatasi("Dosya kullanımda")
            sleep(0.03)
    try:
        yield
    finally:
        dizin.rmdir()


def sun(islem):
    class HTTP(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def yanit(self, veri, kod=200):
            ham = isinstance(veri, bytes)
            body = veri if ham else json.dumps(veri, ensure_ascii=False).encode()
            self.send_response(kod)
            self.send_header("Content-Type", "application/octet-stream" if ham else "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/saglik":
                return self.yanit({"durum":"ok"})
            self.calistir({})

        def do_POST(self):
            try:
                n = int(self.headers.get("Content-Length", 0))
                if not 0 < n <= 15_000_000:
                    raise ValueError()
                data = json.loads(self.rfile.read(n))
                if not isinstance(data, dict):
                    raise ValueError()
            except ValueError:
                return self.yanit({"hata":"Geçersiz istek"}, 400)
            self.calistir(data)

        def calistir(self, data):
            try:
                out = islem(self.command, self.path, data)
            except (ValueError, KeyError, TypeError, KullaniciHatasi, ValidationError):
                return self.yanit({"hata":"Girdi, onay veya bütünlük kontrolü başarısız"}, 422)
            except Exception:
                return self.yanit({"hata":"Araç işlemi tamamlanamadı"}, 500)
            if out is None:
                return self.yanit({"hata":"Yol bulunamadı"}, 404)
            self.yanit(out)

    ThreadingHTTPServer(("0.0.0.0", 8080), HTTP).serve_forever()
