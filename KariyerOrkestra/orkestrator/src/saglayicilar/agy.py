import json
from .metadata import agy_metadata as bilgi, GOOGLE_RULES

giris = ["agy", "login", "--no-browser"]
cikis = ["agy", "logout"]


def komut(model, efor):
    args = ["agy", "--model", model, "--mode", "plan", "--sandbox", "--disable-slash-commands",
            "--settings", json.dumps(GOOGLE_RULES), "--input-format", "stream-json",
            "--output-format", "stream-json", "--print-timeout", "90s"]
    if efor and not model.endswith("-" + efor):
        args += ["--effort", efor]
    return args
