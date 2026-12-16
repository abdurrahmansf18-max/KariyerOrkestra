"""Kısa ömürlü giriş istemi yalnızca bellekte tutulur."""
import asyncio
import re
from .taban import ADAPTOR
from .metadata import env

aktif = {}


async def izle(id, p):
    try:
        async with asyncio.timeout(300):
            while ham := await p.stdout.read(4096):
                yazi = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", ham.decode(errors="replace"))
                yazi = re.sub(r"(?i)(bearer |token[:= ]+|sk-)[^\s]+", "[gizlendi]", yazi)
                aktif[id]["istem"] = (aktif[id]["istem"] + yazi)[-4096:]
            await p.wait()
    except TimeoutError:
        pass
    finally:
        if p.returncode is None:
            p.kill()
            await p.wait()
        aktif.pop(id, None)


async def iptal(id):
    kayit = aktif.pop(id, None)
    if kayit and kayit["proc"].returncode is None:
        kayit["proc"].kill()
        await kayit["proc"].wait()
    return {"iptal": True}


async def giris(id, data):
    if id not in ADAPTOR:
        raise ValueError()
    if data.get("iptal"):
        return await iptal(id)
    if id not in aktif:
        if data.get("degistir") and hasattr(ADAPTOR[id], "cikis"):
            try:
                out = await asyncio.create_subprocess_exec(
                    *ADAPTOR[id].cikis, cwd="/tmp", env=dict(env(), BROWSER="false"),
                    stdin=-3, stdout=-3, stderr=-3,
                )
                await asyncio.wait_for(out.wait(), 12)
            except (OSError, TimeoutError):
                pass
        p = await asyncio.create_subprocess_exec(
            *ADAPTOR[id].giris, cwd="/tmp", env=dict(env(), BROWSER="false"),
            stdin=-1, stdout=-1, stderr=-2,
        )
        aktif[id] = dict(proc=p, istem="")
        aktif[id]["task"] = asyncio.create_task(izle(id, p))
    elif data.get("kod"):
        p = aktif[id]["proc"]
        p.stdin.write(data["kod"].strip().encode() + b"\n")
        await p.stdin.drain()
    return {"basladi": True}
