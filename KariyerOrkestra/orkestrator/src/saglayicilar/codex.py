from .metadata import codex_metadata as bilgi

giris = ["codex", "login", "--device-auth"]


def komut(model, efor):
    args = ["codex", "exec", "--ignore-user-config", "--disable", "shell_tool",
            "--disable", "hooks", "-c", 'web_search="disabled"', "-c", 'approval_policy="never"',
            "--sandbox", "read-only", "--skip-git-repo-check", "--ephemeral", "--model", model]
    if efor:
        args += ["-c", f'model_reasoning_effort="{efor}"']
    return args + ["-"]
