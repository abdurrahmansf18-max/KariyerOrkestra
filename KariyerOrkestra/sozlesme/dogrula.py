"""Draft 2020-12 sözleşme denetimi. Hata iletilerine veri değerleri eklenmez."""
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parent
TURLER = dict(durum="calistirma-durumu", olaylar="olay", kararlar="karar",
              mesajlar="sohbet-mesaji", taslak="profil")
ZORUNLU = set(("profil tercihler ilan uygunluk-notu onay-listesi calistirma-durumu "
               "olay karar sohbet sohbet-mesaji ayarlar saglayici-durum analiz-raporu").split())


def semalar():
    sonuc = {}
    for p in sorted((ROOT / "semalar").glob("*.schema.json")):
        schema = json.loads(p.read_text(encoding="utf8"))
        Draft202012Validator.check_schema(schema)
        sonuc[p.name.removesuffix(".schema.json")] = Draft202012Validator(
            schema, format_checker=FormatChecker())
    if ZORUNLU - sonuc.keys():
        raise ValueError("Eksik şema")
    return sonuc


def tur(p):
    if p.parent.name == "analiz":
        return "analiz-raporu"
    if p.stem.startswith("profil-v"):
        return "profil"
    return TURLER.get(p.stem, p.stem)


def kontrol(v, p):
    with p.open(encoding="utf8") as f:
        adet = 0
        for i, line in enumerate(f if p.suffix == ".jsonl" else [f.read()], 1):
            try:
                data = json.loads(line, parse_constant=gecersiz)
            except ValueError:
                raise ValueError(f"{p}:{i} JSON okunamadı") from None
            err = next(v.iter_errors(data), None)
            if err:
                raise ValueError(f"{p}:{i} {err.json_path} ({err.validator})")
            adet += 1
        if not adet:
            raise ValueError(f"{p} boş")
        return adet


def gecersiz(_):
    raise ValueError()


def main(args):
    validators = semalar()
    if len(args) == 2:
        files = [(args[0], Path(args[1]))]
    elif len(args) <= 1:
        root = Path(args[0]) if args else ROOT / "ornekler"
        files = [(tur(p), p) for p in sorted(root.rglob("*"))
                 if p.suffix in (".json", ".jsonl") and "oturumlar" not in p.parts]
        if not args and validators.keys() - {n for n, _ in files}:
            raise ValueError("Örneği bulunmayan şema")
    else:
        raise ValueError("Kullanım: dogrula.py [klasör | tür dosya]")
    if not files:
        raise ValueError("Doğrulanacak dosya yok")
    total = 0
    for name, path in files:
        if name not in validators:
            raise ValueError(f"{path} için şema bulunamadı")
        total += kontrol(validators[name], path)
    print(f"{len(validators)} şema, {len(files)} dosya, {total} kayıt geçerli")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
