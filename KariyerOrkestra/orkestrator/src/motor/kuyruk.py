import asyncio
from datetime import date
from ortak import json_oku
from .hafiza import RUN
from .olaylar import durum, olay, BITTI

sira = asyncio.Lock()
isler = {}


async def yurut(id, islem, data):
    try:
        async with sira:
            durum(id, "calisiyor")
            await islem(id, data)
            durum(id, "tamamlandi")
    except asyncio.CancelledError:
        durum(id, "iptal", kod="KULLANICI_IPTAL")
    except Exception as exc:
        olay(id, "hata", "İşlem tamamlanamadı · "+type(exc).__name__)
        durum(id, "hata", kod="ADIM_HATASI")


def basla(islem, data):
    n = 1
    while True:
        id = f"{date.today()}-{n}"
        try:
            (RUN/id).mkdir()
            break
        except FileExistsError:
            n += 1
    durum(id, "sirada", tur=data["tur"])
    olay(id, "baslangic", "Sıraya alındı")
    task = asyncio.create_task(yurut(id, islem, data))
    isler[id] = task
    task.add_done_callback(lambda t: isler.pop(id, None))
    return {"id":id}


async def iptal(id):
    t = isler.get(id)
    if t and not t.done():
        t.cancel()
        await asyncio.gather(t, return_exceptions=True)
        if json_oku(RUN/id/"durum.json")["durum"] not in BITTI:
            durum(id, "iptal", kod="KULLANICI_IPTAL")
    return json_oku(RUN/id/"durum.json")
