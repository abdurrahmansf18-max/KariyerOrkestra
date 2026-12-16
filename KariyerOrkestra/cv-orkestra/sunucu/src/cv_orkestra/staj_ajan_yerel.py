"""Bulut paneli ile kullanıcının yerel abonelik istemcisi arasındaki bağlantı."""
from __future__ import annotations

import json
from pathlib import Path
import socket

from .ortak import KullaniciHatasi, json_oku, json_yaz

ADLAR = {"codex": "Codex", "agy": "Google Antigravity"}
DUSUNME = {"none": "Kapalı", "low": "Düşük", "medium": "Orta", "high": "Yüksek",
           "xhigh": "Çok yüksek", "max": "En yüksek", "ultra": "Ultra", "persistent": "Sürekli"}


class YerelAjan:
    def __init__(self, veri_koku: Path):
        self.soket = veri_koku / "ajan.sock"
        self.ayar = veri_koku / "ajan-secimi.json"

    def tercih(self) -> dict:
        return json_oku(self.ayar) or {}

    def __bool__(self) -> bool:
        return self.soket.is_socket() and bool(self.tercih())

    def istek(self, operation: str, provider: str, **params) -> dict:
        if provider not in ADLAR:
            raise KullaniciHatasi("Desteklenen bir ajan seçin.")
        try:
            with socket.socket(socket.AF_UNIX) as conn:
                conn.settimeout(78 if operation == "run" else 32)
                conn.connect(str(self.soket))
                conn.sendall(json.dumps({"operation": operation, "provider": provider, **params}).encode() + b"\n")
                with conn.makefile("rb") as response:
                    raw = response.readline(700_001)
            if not raw or len(raw) > 700_000:
                raise ValueError("Eksik veya büyük yanıt")
            result = json.loads(raw)
            if not isinstance(result, dict):
                raise ValueError("Beklenmeyen biçim")
        except (OSError, ValueError) as error:
            raise KullaniciHatasi("Yerel ajan bağlantısına ulaşılamadı. Bağlantı yardımcısının çalıştığını kontrol edin.") from error
        if result.get("error"):
            raise KullaniciHatasi(str(result["error"])[:300])
        return result

    def sec(self, provider: str, secim: str) -> None:
        try:
            model, effort = json.loads(secim)
            if not all(isinstance(value, str) for value in (model, effort)):
                raise ValueError("Alan türü")
        except (TypeError, ValueError):
            raise KullaniciHatasi("Model ve düşünme seviyesini seçin.") from None
        status = self.istek("status", provider)
        secenek = next((m for m in status["models"] if m["id"] == model), None)
        if not status["connected"] or not secenek or effort not in (secenek["efforts"] or [""]):
            raise KullaniciHatasi("Bu seçenek bağlı hesaba ait model listesinde yok.")
        json_yaz(self.ayar, {"provider": provider, "model": model, "effort": effort})

    def json_yanit(self, gorev: str) -> str:
        tercih = self.tercih()
        if not tercih:
            raise KullaniciHatasi("Ajanlar ekranından bir model seçin.")
        return self.istek("run", tercih["provider"], model=tercih["model"],
                          effort=tercih["effort"], prompt=gorev)["response"]

