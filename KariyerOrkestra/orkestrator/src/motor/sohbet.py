import json
import uuid

from ortak import json_oku, simdi, SEMA
from saglayicilar import taban
from saglayicilar.yoneticisi import sec
from .hafiza import ROOT, ONAY, yaz, not_ekle, tercih
from .olaylar import satir
from .kuyruk import sira, basla
from .yurutucu import yurut


def olustur():
    id = uuid.uuid4().hex
    kayit = dict(id=id, zaman=simdi(), baslik="Şefle sohbet")
    yaz("sohbet", ROOT/"sohbetler"/id/"sohbet.json", kayit)
    return kayit


def oku(id):
    if not id.isalnum() or not (ROOT/"sohbetler"/id/"sohbet.json").exists():
        raise ValueError()
    p = ROOT/"sohbetler"/id/"mesajlar.jsonl"
    return [json.loads(line) for line in p.read_text().splitlines()] if p.exists() else []


async def konus(id, soru):
    async with sira:
        gecmis = oku(id)
        path = ROOT/"sohbetler"/id/"mesajlar.jsonl"
        satir("sohbet-mesaji", path, dict(zaman=simdi(), rol="kullanici", metin=soru))
        s = sec(json_oku(ROOT/"ayarlar.json"),"sef")
        t = json_oku(ROOT/"tercihler.json")
        veri = dict(soru=soru, gecmis=gecmis[-16:], tercihler=t,
                    bekleyen=sum(p["durum"]=="bekliyor" for p in json_oku(ONAY)))
        x = await taban.calistir("sef", s, veri)
        tur, metin = x["tur"], x["yanit"]
        if not isinstance(metin,str) or not metin.strip():
            raise ValueError()
        if tur=="tercih":
            yeni = x["tercihler"]
            SEMA["tercihler"].validate(t | yeni)
            if any(t.get(k) and t[k]!=v and t[k]!="belirtilmedi" for k,v in yeni.items()) and not soru.lower().startswith("onaylıyorum"):
                not_ekle("aday-tercihleri", "çelişki · "+soru)
                metin = "Mevcut tercihle çelişiyor. Değişikliği Onaylıyorum diyerek tekrar belirtin."
            else:
                tercih(t | yeni)
        elif tur=="ekip":
            not_ekle("ekip-talepleri", soru)
        elif tur=="belirsiz":
            not_ekle("hedefler", "doğrulanmamış · "+soru)
        elif tur=="calistir" and x["akis"] in ("kesif-ve-hazirlama","analiz"):
            metin += " "+basla(yurut, {"tur":x["akis"]})["id"]
        sonuc = dict(zaman=simdi(), rol="sef", metin=metin, saglayici=s["saglayici"], model=s["model"])
        satir("sohbet-mesaji", path, sonuc)
        return sonuc
