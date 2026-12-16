import { NextRequest, NextResponse } from "next/server"
import { COOKIE, biletGecerliMi } from "./lib/oturum"

export async function middleware(req: NextRequest) {
  const { pathname } = req.nextUrl
  if (
    pathname === "/giris" ||
    pathname === "/api/oturum" ||
    pathname === "/api/saglik" ||
    pathname.startsWith("/_next/") ||
    pathname === "/favicon.ico"
  ) {
    return NextResponse.next()
  }
  const ok = await biletGecerliMi(req.cookies.get(COOKIE)?.value)
  if (ok) return NextResponse.next()
  if (pathname.startsWith("/api/")) {
    return NextResponse.json({ hata: "Oturum gerekli" }, { status: 401 })
  }
  const url = req.nextUrl.clone()
  url.pathname = "/giris"
  return NextResponse.redirect(url)
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
}
