import asyncio
import json
from ortak import SEMA, simdi, json_oku
from .hafiza import RUN, yaz

BITTI = {"iptal","hata","tamamlandi"}


def satir(tur, yol, veri):
    SEMA[tur].validate(veri)
    with yol.open("a") as f:
        f.write(json.dumps(veri, ensure_ascii=False)+"\n")


def olay(id, tur, mesaj, **ek):
    satir("olay", RUN/id/"olaylar.jsonl", dict(id=id, zaman=simdi(), tur=tur, mesaj=mesaj, **ek))


def karar(id, adim, secim, neden, tur):
    satir("karar", RUN/id/"kararlar.jsonl",
          dict(id=id, zaman=simdi(), adim=adim, karar=secim, gerekce=neden, tur=tur))
    olay(id, "karar", f"{adim} · {secim} · {neden}")


def durum(id, yeni, **ek):
    path = RUN/id/"durum.json"
    x = json_oku(path, {})
    x.update(id=id, durum=yeni, zaman=simdi(), **ek)
    yaz("calistirma-durumu", path, x)
    if yeni in BITTI:
        olay(id, "bitis", ek.get("kod", yeni))


async def akis(id):
    with (RUN/id/"olaylar.jsonl").open() as f:
        while True:
            line = f.readline()
            if not line:
                await asyncio.sleep(.25)
                continue
            yield "data: "+line+"\n"
            if json.loads(line)["tur"]=="bitis":
                break
