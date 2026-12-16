"use client"
import { useState } from "react"
import { Lock, Orbit } from "lucide-react"

export default function Giris() {
  const [parola, setParola] = useState("")
  const [hata, setHata] = useState("")
  const [mesgul, setMesgul] = useState(false)

  async function gonder(e: React.FormEvent) {
    e.preventDefault()
    setMesgul(true)
    setHata("")
    try {
      const r = await fetch("/api/oturum", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Ajans": "panel" },
        body: JSON.stringify({ parola }),
      })
      const d = await r.json().catch(() => ({}))
      if (!r.ok) throw new Error(d.hata || "Giriş yapılamadı.")
      location.href = "/"
    } catch (err) {
      setHata(err instanceof Error ? err.message : "Giriş başarısız.")
    } finally {
      setMesgul(false)
    }
  }

  return (
    <div className="login-wrap">
      <section className="login-card">
        <div className="login-brand">
          <Orbit size={30} />
          <div>
            <h1>Kariyer Orkestra</h1>
            <p>Yönetici girişi</p>
          </div>
        </div>
        <form onSubmit={gonder} className="login-form">
          <label>
            Yönetici parolası
            <input
              type="password"
              autoComplete="current-password"
              required
              autoFocus
              value={parola}
              onChange={e => setParola(e.target.value)}
              placeholder="Parolanızı girin"
            />
          </label>
          {hata && <div className="notice danger">{hata}</div>}
          <button className="primary w-full" disabled={mesgul || !parola}>
            <Lock size={16} />
            {mesgul ? "Kontrol ediliyor…" : "Giriş yap"}
          </button>
        </form>
      </section>
    </div>
  )
}
