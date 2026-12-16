import json
from .metadata import invoke, shorten_account

giris = ["claude", "auth", "login"]


def bilgi(binary, cwd):
    result = invoke([binary, "auth", "status", "--json"], cwd)
    data = json.loads(result.stdout or "{}")
    return dict(connected=bool(data.get("loggedIn")), account=shorten_account(data.get("email")),
                plan=data.get("subscriptionType"), models=[], windows=[])


def komut(model, efor):
    args = ["claude", "-p", "--tools", "", "--disable-slash-commands",
            "--no-session-persistence", "--strict-mcp-config", "--output-format", "text"]
    if model != "default":
        args += ["--model", model]
    return args
