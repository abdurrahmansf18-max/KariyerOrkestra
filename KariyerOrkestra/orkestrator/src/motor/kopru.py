"""n8n yalnızca tek kullanımlık, kısa ömürlü bir çağrı bileti alır."""
import asyncio
import secrets
from .olaylar import olay

bekleyen = {}


async def cagir(id, tur, gorev, http):
    bilet = secrets.token_hex(32)
    sonuc = {}
    bekleyen[bilet] = (tur, gorev, sonuc)
    olay(id,"n8n",tur+" başladı")
    try:
        await http("http://n8n:5678/webhook/"+tur, {"bilet":bilet})
        if "veri" not in sonuc:
            raise RuntimeError("Akış geri çağrılmadı")
        olay(id,"n8n",tur+" tamamlandı")
        return sonuc["veri"]
    finally:
        bekleyen.pop(bilet,None)
        if "task" in sonuc and not sonuc["task"].done():
            sonuc["task"].cancel()


async def isle(tur, bilet):
    if bilet not in bekleyen or bekleyen[bilet][0]!=tur:
        raise ValueError()
    _, gorev, sonuc = bekleyen.pop(bilet)
    sonuc["task"] = asyncio.current_task()
    sonuc["veri"] = await gorev()
    return {"durum":"ok"}
