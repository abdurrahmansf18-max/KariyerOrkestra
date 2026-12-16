"""Resmî CLI üzerinden salt okunur hesap ve model sorguları."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import time

EFFORTS = ("low", "medium", "high", "xhigh", "max", "ultra", "persistent", "none")
PRIVATE_ENV = {"OPENAI_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "GOOGLE_API_KEY",
               "GEMINI_API_KEY", "AGY_ADC_AUTH", "GOOGLE_APPLICATION_CREDENTIALS", "CODEX_API_KEY", "CODEX_ACCESS_TOKEN"}
GOOGLE_RULES = {
    "permissions": {"deny": [f"{tool}(*)" for tool in (
        "command", "run_command", "unsandboxed", "read_file", "write_file",
        "read_url", "execute_url", "download_url", "mcp",
    )]}, "toolPermission": "strict",
}


def env():
    return {key: value for key, value in os.environ.items() if key not in PRIVATE_ENV}


def invoke(command, cwd, *, input_text=None, timeout=12):
    return subprocess.run(command, cwd=cwd, env=env(), input=input_text, timeout=timeout,
                          capture_output=True, text=True)


def shorten_account(email):
    if not isinstance(email, str) or "@" not in email:
        return ""
    prefix, domain = email.rsplit("@", 1)
    return f"{prefix[:2]}…@{domain}"


def usage_window(minutes, reset, remaining, group=""):
    if isinstance(reset, (int, float)):
        reset = dt.datetime.fromtimestamp(reset, dt.timezone.utc).isoformat()
    return {"window": {300: "5 saatlik", 10080: "Haftalık"}.get(minutes, f"{minutes} dk"),
            "reset": reset or "", "remaining": round(max(0, min(100, remaining)), 1), "group": group}


def codex_metadata(binary, workspace):
    messages = [
        {"id": 0, "method": "initialize", "params": {"clientInfo": {"name": "kariyerorkestra", "version": "1.0.0"}}},
        {"method": "initialized"},
        {"id": 1, "method": "account/read", "params": {"refreshToken": False}},
        {"id": 2, "method": "model/list", "params": {"includeHidden": False, "limit": 100}},
        {"id": 3, "method": "account/rateLimits/read"},
    ]
    with subprocess.Popen([binary, "app-server", "--stdio", "--disable", "hooks", "--disable", "shell_tool"],
                          cwd=workspace, env=env(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True) as process:
        results = {}
        try:
            for message in messages:
                process.stdin.write(json.dumps(message) + "\n")
            process.stdin.flush()
            import selectors
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ)
                end = time.monotonic() + 12
                # Read bytes so pipe readiness and Python's line buffering agree.
                pending = b""
                while len(results) < 4 and time.monotonic() < end:
                    if not selector.select(max(0, end - time.monotonic())):
                        break
                    block = os.read(process.stdout.fileno(), 65536)
                    if not block:
                        break
                    pending += block
                    while b"\n" in pending:
                        line, pending = pending.split(b"\n", 1)
                        event = json.loads(line)
                        if isinstance(event.get("id"), int):
                            results[event["id"]] = event.get("result") or {}
        finally:
            if process.poll() is None:
                process.terminate()
    account = results.get(1, {}).get("account") or {}
    authenticated = account.get("type") == "chatgpt"
    models = [{"id": model["model"], "name": model.get("displayName") or model["model"],
               "efforts": [value["reasoningEffort"] for value in model.get("supportedReasoningEfforts", [])
                           if value.get("reasoningEffort") in EFFORTS],
               "default": model.get("defaultReasoningEffort", "")}
              for model in results.get(2, {}).get("data", []) if model.get("model")]
    snapshots = results.get(3, {})
    windows = []
    buckets = snapshots.get("rateLimitsByLimitId") or {"codex": snapshots.get("rateLimits") or {}}
    for bucket_id, bucket in buckets.items():
        group = bucket.get("limitName") or ("Codex" if bucket_id == "codex" else bucket_id)
        for name in ("primary", "secondary"):
            part = bucket.get(name) or {}
            if isinstance(part.get("usedPercent"), (int, float)) and isinstance(part.get("windowDurationMins"), int):
                windows.append(usage_window(part["windowDurationMins"], part.get("resetsAt"),
                                            100 - part["usedPercent"], group))
    return {"connected": authenticated, "account": shorten_account(account.get("email")),
            "plan": account.get("planType") or "", "models": models if authenticated else [], "windows": windows}


def agy_metadata(binary, workspace):
    authenticated = invoke([binary, "login", "--status"], workspace).returncode == 0
    models, windows = [], []
    if authenticated:
        result = invoke([binary, "models"], workspace)
        for line in result.stdout.splitlines():
            model_id, separator, label = line.partition("\t")
            if separator and re.fullmatch(r"[\w.-]{1,100}", model_id, re.ASCII):
                effort = model_id.rsplit("-", 1)[-1]
                models.append({"id": model_id, "name": label.strip(), "efforts": [effort] if effort in EFFORTS else [],
                               "default": effort if effort in EFFORTS else ""})
        usage = invoke([binary, "usage", "--json"], workspace)
        if usage.returncode == 0:
            data = json.loads(usage.stdout).get("command", {}).get("data") or {}
            for group in data.get("groups", []):
                for bucket in group.get("buckets", []):
                    fraction = bucket.get("remaining_fraction")
                    if isinstance(fraction, (int, float)):
                        period = bucket.get("window")
                        if period in {"5h", "weekly"}:
                            windows.append(usage_window({"5h": 300, "weekly": 10080}[period], bucket.get("reset_time"),
                                                        100 * fraction, group.get("name", "")))
    return {"connected": authenticated, "account": "", "plan": "", "models": models, "windows": windows}
