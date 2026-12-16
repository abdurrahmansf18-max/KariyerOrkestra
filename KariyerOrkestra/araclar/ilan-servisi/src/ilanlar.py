from ortak import sadelestir, sha256_metin
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
IZLEME_PARAMETRELERI = {"gclid", "fbclid", "trk", "trkinfo", "refid", "trackingid", "src", "ref", "source", "originalsubdomain"}
def kanonik_url(url: str | None) -> str | None:
    if not url:
        return None
    p = urlsplit(url.strip())
    if not p.scheme or not p.netloc:
        return None
    sorgu = sorted(
        (k, v) for k, v in parse_qsl(p.query, keep_blank_values=False)
        if not k.lower().startswith("utm_") and k.lower() not in IZLEME_PARAMETRELERI
    )
    yol = p.path.rstrip("/") or "/"
    return urlunsplit(("https" if p.scheme in ("http", "https") else p.scheme, p.netloc.lower().removeprefix("www."), yol, urlencode(sorgu), ""))


_SIRKET_EKLERI = {"a", "s", "as", "ltd", "sti", "inc", "llc", "gmbh", "corp", "co", "plc", "sanayi", "ve", "ticaret"}


def sirket_anahtari(sirket: str | None) -> str:
    """Şirket adını karşılaştırma için sadeleştirir; sondaki hukuki ekleri atar ("Kordon Yazılım Ltd. Şti." → "kordon-yazilim")."""
    parcalar = sadelestir(sirket or "").split("-")
    while len(parcalar) > 1 and parcalar[-1] in _SIRKET_EKLERI:
        parcalar.pop()
    return "-".join(parcalar)


def parmak_izi(sirket: str, pozisyon: str, sehir: str | None) -> str:
    return sha256_metin("|".join(sadelestir(x or "") for x in (sirket, pozisyon, sehir)))[:32]
