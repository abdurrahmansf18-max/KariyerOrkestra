import { NextRequest } from "next/server"
import { COOKIE, biletGecerliMi, hostIzinliMi } from "../../../lib/oturum"

async function handle(req: NextRequest) {
  const host = req.headers.get("x-forwarded-host") || req.headers.get("host") || ""
  if (!hostIzinliMi(host)) return new Response(null, { status: 403 })
  if (!(await biletGecerliMi(req.cookies.get(COOKIE)?.value))) {
    return new Response(JSON.stringify({ hata: "Oturum gerekli" }), { status: 401, headers: { "content-type": "application/json" } })
  }
  const path = req.nextUrl.pathname.slice(4)
  if (!/^\/(profil|ayarlar|tercihler|saglayicilar|onay|csv|analiz|pdf|calistir|calistirmalar|sohbetler)(\/[a-zA-Z0-9_-]+)*$/.test(path)) return new Response(null, { status: 404 })
  const post = req.method === "POST"
  if (post && (req.headers.get("x-ajans") !== "panel" || !req.headers.get("content-type")?.startsWith("application/json") ||
      (req.headers.has("origin") && new URL(req.headers.get("origin")!).host !== host))) return new Response(null, { status: 403 })
  if (Number(req.headers.get("content-length")) > 36000000) return new Response(null, { status: 413 })
  const r = await fetch("http://orkestrator:8080" + path + (req.nextUrl.search || ""), {
    cache: "no-store", method: req.method,
    headers: { "content-type": "application/json" }, body: post ? await req.text() : undefined, signal: req.signal,
  })
  return new Response(r.body, {
    status: r.status,
    headers: { "content-type": r.headers.get("content-type") || "application/json", "cache-control": "no-store", "x-content-type-options": "nosniff" },
  })
}
export { handle as GET, handle as POST }
