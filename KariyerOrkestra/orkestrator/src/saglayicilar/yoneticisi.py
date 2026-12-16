import os
from .taban import durum


def sec(ayar, rol):
    s = ayar["roller"].get(rol) or ayar["varsayilan"]
    if not s or (s["saglayici"] == "sahte" and os.getenv("IZOLE_KABUL") != "1"):
        raise ValueError("Önce Ajanlar ve ayarlar bölümünden gerçek bir sağlayıcı bağlayıp seçin.")
    return s


def denetle(ayar):
    sahte_ok = os.getenv("IZOLE_KABUL") == "1"
    for s in [ayar["varsayilan"], *ayar["roller"].values()]:
        if not s:
            continue
        if s["saglayici"] == "sahte" and not sahte_ok:
            raise ValueError("Test sağlayıcısı kullanılamaz.")
        d = durum(s["saglayici"])
        if not d["bagli"]:
            raise ValueError()
        if d["id"] == "claude" and not s["efor"]:
            continue
        if not any(m["id"] == s["model"] and (not s["efor"] or s["efor"] in m["eforlar"])
                   for m in d["modeller"]):
            raise ValueError()
