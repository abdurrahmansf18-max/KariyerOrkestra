import csv, io
KOSULLAR = {"acik": "Kabul açıkça belirtilmiş", "teyit": "Firmaya sorulacak", "kisit": "Açık kısıt var"}
def csv_liste(ilanlar: list[dict]) -> bytes:
    hedef = io.StringIO(newline="")
    yazici = csv.writer(hedef)
    yazici.writerow(["Firma", "İlan", "Konum", "Yabancı öğrenci koşulu", "Kaynak ifadesi", "İlan bağlantısı", "Ajan notu", "Son başvuru tarihi"])
    for ilan in ilanlar:
        degerler = [ilan["sirket"], ilan["pozisyon"], ilan["sehir"], KOSULLAR[ilan["kosul"]], ilan["kanit"], ilan["url"], ilan.get("ajan_kanit"), ilan.get("son_basvuru_tarihi")]
        # İlan metni elektronik tabloda formül olarak çalıştırılmamalı.
        temiz = [("'" + deger if deger.lstrip().startswith(("=", "+", "-", "@")) else deger)
                 for deger in (str(deger or "") for deger in degerler)]
        yazici.writerow(temiz)
    return hedef.getvalue().encode("utf-8-sig")
