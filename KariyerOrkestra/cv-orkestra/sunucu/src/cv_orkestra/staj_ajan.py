"""İsteğe bağlı ajan sağlayıcısı. Uygulama rol ve JSON sözleşmesinin sahibidir."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from .ortak import KullaniciHatasi
from .staj_gonderim import YonlendirmeYok


@dataclass(frozen=True)
class Ajan:
    tur: str
    adres: str
    model: str
    anahtar: str = field(repr=False)

    @classmethod
    def ortamdan(cls):
        adres = os.environ.get("CVO_AGENT_URL", "").strip()
        model = os.environ.get("CVO_AGENT_MODEL", "").strip()
        tur = os.environ.get("CVO_AGENT_PROTOCOL", "openai").strip().lower()
        anahtar = os.environ.get("CVO_AGENT_KEY", "").strip()
        if not adres and not model:
            return None
        url = urlsplit(adres)
        if (tur not in {"openai", "anthropic"} or not model or not url.hostname or url.username
                or url.password or url.query or url.fragment
                or not (url.scheme == "https" or (url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}))):
            raise KullaniciHatasi("Ajan bağlantısının protokol, adres ve model ayarlarını kontrol edin.")
        return cls(tur, adres, model, anahtar)

    def json_yanit(self, gorev: str) -> str:
        if len(gorev) > 110_000:
            raise KullaniciHatasi("Ajan görevi çok büyük. İlan veya profil metnini kısaltın.")
        basliklar = {"Content-Type": "application/json", "Accept": "application/json"}
        mesaj = {"role": "user", "content": gorev}
        veri = {"model": self.model, "messages": [mesaj]}
        if self.tur == "anthropic":
            veri["max_tokens"] = 1800
            basliklar["anthropic-version"] = "2023-06-01"
            basliklar["x-api-key"] = self.anahtar
        elif self.anahtar:
            basliklar["Authorization"] = f"Bearer {self.anahtar}"
        istek = Request(self.adres, data=json.dumps(veri).encode(), method="POST", headers=basliklar)
        try:
            with build_opener(YonlendirmeYok()).open(istek, timeout=35) as yanit:
                icerik = yanit.read(750_001)
            if len(icerik) > 750_000:
                raise ValueError("Yanıt boyutu")
            sonuc = json.loads(icerik)
            if self.tur == "anthropic":
                metin = "".join(b["text"] for b in sonuc["content"] if b.get("type") == "text")
            else:
                metin = sonuc["choices"][0]["message"]["content"]
            if not isinstance(json.loads(metin), dict):
                raise ValueError("Nesne bekleniyor")
        except HTTPError as hata:
            raise KullaniciHatasi(f"Ajan bağlantısı HTTP {hata.code} döndürdü.") from None
        except (URLError, OSError, ValueError, KeyError, IndexError, TypeError, AttributeError):
            raise KullaniciHatasi("Ajan bağlantısından geçerli JSON alınamadı. İsterseniz görevi indirip başka bir istemci kullanabilirsiniz.") from None
        return metin
