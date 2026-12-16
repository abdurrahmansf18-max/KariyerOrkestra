const COOKIE = "ko_oturum"
const TTL_MS = 7 * 24 * 60 * 60 * 1000

function hex(buf: ArrayBuffer): string {
  return Array.from(new Uint8Array(buf), b => b.toString(16).padStart(2, "0")).join("")
}

export function esitMi(a: string, b: string): boolean {
  const ea = new TextEncoder().encode(a)
  const eb = new TextEncoder().encode(b)
  let diff = ea.length ^ eb.length
  const len = Math.max(ea.length, eb.length)
  for (let i = 0; i < len; i++) diff |= (ea[i] ?? 0) ^ (eb[i] ?? 0)
  return diff === 0
}

async function imzala(veri: string, sir: string): Promise<string> {
  const enc = new TextEncoder()
  const key = await crypto.subtle.importKey("raw", enc.encode(sir), { name: "HMAC", hash: "SHA-256" }, false, ["sign"])
  return hex(await crypto.subtle.sign("HMAC", key, enc.encode(veri)))
}

function gizliAnahtar(): string {
  return process.env.AUTH_SECRET || (process.env.ADMIN_PASSWORD ? process.env.ADMIN_PASSWORD + ":ko-oturum" : "")
}

export function sifreAyarliMi(): boolean {
  return Boolean(process.env.ADMIN_PASSWORD && process.env.ADMIN_PASSWORD.length >= 6)
}

export async function biletUret(): Promise<string> {
  const sir = gizliAnahtar()
  if (!sir) throw new Error("AUTH_SECRET veya ADMIN_PASSWORD tanımlı değil")
  const son = String(Date.now() + TTL_MS)
  const imza = await imzala(son, sir)
  return `${son}.${imza}`
}

export async function biletGecerliMi(bilet?: string): Promise<boolean> {
  if (!bilet || !sifreAyarliMi()) return false
  const sir = gizliAnahtar()
  if (!sir) return false
  const [son, imza] = bilet.split(".")
  if (!son || !imza || !/^\d+$/.test(son) || Number(son) <= Date.now()) return false
  const beklenen = await imzala(son, sir)
  return esitMi(imza, beklenen)
}

export function hostIzinliMi(host: string): boolean {
  if (!host) return false
  const temiz = host.toLowerCase().trim()
  if (/^(127\.0\.0\.1|localhost|panel|\[::1\])(:[0-9]+)?$/.test(temiz)) return true
  if (/^[a-z0-9-]+\.trycloudflare\.com(:443)?$/.test(temiz)) return true
  const izinli = (process.env.ALLOWED_HOSTS || "").split(",").map(s => s.trim().toLowerCase()).filter(Boolean)
  return izinli.includes(temiz) || izinli.includes(temiz.replace(/:[0-9]+$/, ""))
}

export { COOKIE, TTL_MS }
