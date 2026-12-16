import json
from .metadata import agy_metadata as bilgi, GOOGLE_RULES

giris = ["agy", "login"]


def komut(model, efor):
    return ["agy", "--model", model, "--mode", "plan", "--sandbox", "--disable-slash-commands",
            "--settings", json.dumps(GOOGLE_RULES), "--input-format", "stream-json",
            "--output-format", "stream-json", "--print-timeout", "90s"]
