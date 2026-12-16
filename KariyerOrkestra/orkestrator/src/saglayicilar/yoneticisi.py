from .taban import durum


def sec(ayar, rol):
    return ayar["roller"].get(rol) or ayar["varsayilan"]


def denetle(ayar):
    for s in [ayar["varsayilan"], *ayar["roller"].values()]:
        if not s:
            continue
        d = durum(s["saglayici"])
        if not d["bagli"]:
            raise ValueError()
        if d["id"] == "claude" and not s["efor"]:
            continue
        if not any(m["id"] == s["model"] and (not s["efor"] or s["efor"] in m["eforlar"])
                   for m in d["modeller"]):
            raise ValueError()
