from contextlib import asynccontextmanager
import asyncio
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse, Response
from jsonschema import ValidationError

from ortak import SEMA, json_oku, kilit
from saglayicilar import taban, yoneticisi, giris
from . import kuyruk, sohbet, hafiza as h
from .olaylar import akis, durum, BITTI
from .yurutucu import yurut, http, CV, ILAN


@asynccontextmanager
async def omur(app):
    h.baslat()
    for p in h.RUN.glob("*/durum.json"):
        if json_oku(p)["durum"] not in BITTI:
            durum(p.parent.name,"hata",kod="YENIDEN_BASLADI")
    yield


app = FastAPI(lifespan=omur, docs_url=None, redoc_url=None)


async def hata(req, exc):
    return JSONResponse({"hata":"İstek doğrulanamadı veya araç kullanılamıyor"},422)


for tip in [ValidationError, ValueError, TypeError, KeyError, OSError, RuntimeError, httpx.HTTPError]:
    app.add_exception_handler(tip, hata)


@app.get("/saglik")
def saglik():
    return {"durum":"ok"}


@app.post("/calistir", status_code=202)
async def basla(data:dict):
    if data["tur"] not in SEMA["calistirma-durumu"].schema["properties"]["tur"]["enum"]:
        raise ValueError()
    return kuyruk.basla(yurut, data)


@app.get("/calistirmalar")
def liste():
    return sorted([json_oku(p) for p in h.RUN.glob("*/durum.json")],
                  key=lambda x:(x["zaman"],int(x["id"].split("-")[-1])), reverse=True)


@app.get("/calistirmalar/{id}")
def getir(id:str):
    if not id.replace("-","").isdigit() or not (h.RUN/id/"durum.json").exists():
        raise HTTPException(404)
    return json_oku(h.RUN/id/"durum.json")


@app.get("/calistirmalar/{id}/olaylar")
async def izle(id:str):
    getir(id)
    return StreamingResponse(akis(id),media_type="text/event-stream")


@app.post("/calistirmalar/{id}/iptal")
async def iptal(id:str):
    getir(id)
    return await kuyruk.iptal(id)


@app.get("/saglayicilar")
async def saglayicilar():
    return await asyncio.gather(*(asyncio.to_thread(taban.durum, id) for id in taban.AD))


@app.post("/saglayicilar/{id}/giris")
async def baglan(id:str,data:dict):
    return await giris.giris(id,data)


@app.get("/saglayicilar/{id}/giris")
async def istem(id:str):
    return JSONResponse({"istem":giris.aktif.get(id,{}).get("istem"),"aktif":id in giris.aktif},
                        headers={"Cache-Control":"no-store"})


@app.get("/ayarlar")
def ayarlar():
    return json_oku(h.ROOT/"ayarlar.json")


@app.post("/ayarlar")
def kaydet(data:dict):
    SEMA["ayarlar"].validate(data)
    yoneticisi.denetle(data)
    with kilit(h.ROOT/"ayarlar.kilit"):
        h.yaz("ayarlar",h.ROOT/"ayarlar.json",data)
    return data


@app.get("/tercihler")
def tercihler():
    return json_oku(h.ROOT/"tercihler.json")


@app.post("/tercihler")
def tercih(data:dict):
    h.tercih(data)
    return data


@app.get("/profil")
async def profil():
    return await http(CV+"/profil")


@app.get("/profil/cv")
async def genel_cv(sablon:str="", dil:str=""):
    from ortak import sha256_bayt
    t = json_oku(h.ROOT/"tercihler.json") or {}
    s = sablon if sablon in ("sade", "moderncv") else (t.get("sablon") or "sade")
    d = dil if dil in ("tr", "en") else ("en" if t.get("cv_dili") == "ingilizce" else "tr")
    doc = await http(CV+"/genel-cv", {"sablon": s, "dil": d, "fotograf_goster": t.get("fotograf_goster", True)})
    raw = await http(CV+"/pdf/"+doc["pdf"], raw=True)
    if sha256_bayt(raw) != doc["sha256"]:
        raise ValueError()
    return Response(raw, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="genel-cv-{d}.pdf"'})


@app.get("/profil/fotograf")
async def profil_fotograf_oku():
    try:
        raw = await http(CV+"/fotograf", raw=True)
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            raise HTTPException(404)
        raise
    return Response(raw, media_type="image/png", headers={"Cache-Control": "no-store"})


@app.post("/profil/fotograf")
async def profil_fotograf_kaydet(data:dict):
    return await http(CV+"/fotograf", data)


@app.post("/profil/fotograf-sil")
async def profil_fotograf_sil(data:dict):
    return await http(CV+"/fotograf/sil", data or {})


@app.get("/profil/cv/{imza}")
async def profil_cv_dosya(imza:str):
    import re
    from ortak import sha256_bayt
    if not re.fullmatch(r"[0-9a-f]{64}", imza):
        raise ValueError()
    raw = await http(CV+"/pdf/"+imza+".pdf", raw=True)
    if sha256_bayt(raw) != imza:
        raise ValueError()
    return Response(raw, media_type="application/pdf",
                    headers={"Content-Disposition": 'inline; filename="cv.pdf"'})


@app.post("/profil/{op}")
async def guncelle(op:str,data:dict):
    if op not in ("taslak","onayla"):
        raise HTTPException(404)
    return await http(CV+"/"+op,data)


@app.get("/onay")
def kutu():
    return json_oku(h.ONAY)


@app.post("/onay/{id}")
def isaretle(id:str,data:dict):
    return h.degistir(id,data)


@app.get("/pdf/{id}")
async def pdf(id:str):
    p = next((p for p in kutu() if p["id"]==id), None)
    if not p:
        raise HTTPException(404)
    from ortak import sha256_bayt
    raw = await http(CV+"/pdf/"+p["pdf"],raw=True)
    if sha256_bayt(raw) != p["sha256"]:
        raise ValueError()
    return Response(raw, media_type="application/pdf")


@app.post("/csv")
async def csv(data:dict):
    rows = [x for x in kutu() if x["id"] in data["ids"] and x["durum"] not in ("bekliyor","reddedildi")]
    return Response(await http(ILAN+"/csv", {"paketler":rows}, raw=True), media_type="text/csv")


@app.get("/analiz")
def analiz():
    return [json_oku(p) for p in sorted((h.ROOT/"analiz").glob("*.json"), reverse=True)]


@app.get("/sohbetler")
def sohbetler():
    return [json_oku(p) for p in (h.ROOT/"sohbetler").glob("*/sohbet.json")]


@app.post("/sohbetler")
def yeni():
    return sohbet.olustur()


@app.get("/sohbetler/durum")
async def sohbet_durumu():
    return await sohbet.durum()


@app.get("/sohbetler/{id}")
def oku(id:str):
    return sohbet.oku(id)


@app.post("/sohbetler/{id}/mesajlar")
async def mesaj(id:str,data:dict):
    return await sohbet.konus(id, data.get("metin", ""), data.get("dosyalar"))


@app.post("/sohbetler/{id}/onay")
async def sohbet_onay(id:str,data:dict):
    return await sohbet.onay_isle(id, data.get("karar"))


@app.post("/sohbetler/{id}/devam")
async def sohbet_devam(id:str,data:dict):
    return await sohbet.onay_ve_devam(id, data.get("taslak_surumu"), data.get("hedef", "cv_ve_ilan"))


@app.post("/n8n/{tur}/{bilet}")
async def kopru(tur:str,bilet:str):
    from .kopru import isle
    return await isle(tur,bilet)


@app.post("/n8n/zamanlama")
async def zamanlama():
    if ayarlar()["zamanlama"]:
        return await basla({"tur":"kesif-ve-hazirlama"})
    return {"durum":"kapali"}


@app.post("/n8n/hata")
async def akis_hatasi():
    from .olaylar import olay
    for id in list(kuyruk.isler):
        if getir(id)["durum"]=="calisiyor":
            olay(id,"uyari","n8n akış hatası")
    return {"durum":"ok"}
