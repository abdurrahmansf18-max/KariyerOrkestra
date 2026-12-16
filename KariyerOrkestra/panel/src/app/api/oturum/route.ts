import { NextRequest, NextResponse } from "next/server"
import { COOKIE, TTL_MS, biletUret, esitMi, hostIzinliMi, sifreAyarliMi } from "../../../lib/oturum"

const denemeler = new Map<string, number[]>()
const PENCERE = 5 * 60 * 1000
const LIMIT = 8

function kimlik(req: NextRequest): string {
  return req.headers.get("cf-connecting-ip") || req.headers.get("x-forwarded-for")?.split(",")[0]?.trim() || "yerel"
}

export async function POST(req: NextRequest) {
  const host = req.headers.get("x-forwarded-host") || req.headers.get("host") || ""
  if (!hostIzinliMi(host)) return NextResponse.json({ hata: "İzin verilmeyen adres" }, { status: 403 })
  if (req.headers.get("x-ajans") !== "panel") return NextResponse.json({ hata: "Geçersiz istek" }, { status: 403 })
  if (!sifreAyarliMi()) {
    return NextResponse.json({ hata: "ADMIN_PASSWORD ortam değişkeni (.env) ayarlanmamış." }, { status: 503 })
  }
  const k = kimlik(req)
  const simdi = Date.now()
  const gecmis = (denemeler.get(k) || []).filter(t => simdi - t < PENCERE)
  if (gecmis.length >= LIMIT) {
    return NextResponse.json({ hata: "Çok fazla hatalı deneme. 5 dakika sonra tekrar deneyin." }, { status: 429 })
  }
  let body: { parola?: string }
  try {
    body = await req.json()
  } catch {
    return NextResponse.json({ hata: "Geçersiz istek" }, { status: 400 })
  }
  const parola = String(body.parola || "")
  if (!esitMi(parola, process.env.ADMIN_PASSWORD || "")) {
    gecmis.push(simdi)
    denemeler.set(k, gecmis)
    return NextResponse.json({ hata: "Parola hatalı." }, { status: 401 })
  }
  denemeler.delete(k)
  const bilet = await biletUret()
  const guvenli = req.headers.get("x-forwarded-proto") === "https" || req.nextUrl.protocol === "https:"
  const res = NextResponse.json({ giris: true }, { headers: { "cache-control": "no-store" } })
  res.cookies.set(COOKIE, bilet, {
    httpOnly: true,
    sameSite: "lax",
    secure: guvenli,
    path: "/",
    maxAge: Math.floor(TTL_MS / 1000),
  })
  return res
}

export async function DELETE() {
  const res = NextResponse.json({ cikis: true }, { headers: { "cache-control": "no-store" } })
  res.cookies.set(COOKIE, "", { httpOnly: true, sameSite: "lax", path: "/", maxAge: 0 })
  return res
}
