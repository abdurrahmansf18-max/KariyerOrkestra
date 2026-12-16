# Codex ve Antigravity Uyumluluk Talimatları

Bu projede ana talimat dosyası `CLAUDE.md` dosyasıdır.

- Her göreve başlamadan önce proje kökündeki `CLAUDE.md` dosyasını tamamen oku ve uygula.
- Ardından `CLAUDE.md` dosyasının yönlendirdiği `context/README.md` haritasını kullan.
- Proje bağlamını, kaynak yönetimini, hafıza güncellemelerini, yetki sınırlarını ve doğrulama kurallarını `CLAUDE.md` dosyasındaki tanımlara göre yürüt.
- Kullanıcı “hafızayı güncelle”, “bağlamı denetle” veya “kaynakları denetle” dediğinde `.agents/skills/proje-hafizasi/SKILL.md` becerisini kullan.
- Kullanıcı “araç öner” dediğinde veya projeye özel Skill, MCP, Plugin, Hook, CLI önerisi istediğinde `.agents/skills/arac-onerisi/SKILL.md` becerisini kullan.
- Bu dosya yalnızca Codex ve Antigravity uyumluluk katmanıdır; ayrıntılı proje bilgisini veya `CLAUDE.md` içeriğini burada çoğaltma.

## Codex ve Antigravity'ye özel ek talimatlar

- Bu yerel çalışma alanı (`/home/abdurrahman/Desktop/projects/Kariyer_orkestra`, `main` dalı) yalnızca **proje hafızası** (`CLAUDE.md`, `AGENTS.md`, `context/`, `ciktilar/`, beceriler) içindir; buraya uygulama kodu, Docker dosyası veya canlı veri yazma.
- Tüm uygulama geliştirme, derleme, Docker ve test işlemleri **SSH üzerinden bulutta** yürütülür: `ssh kariyerorkestra-cloud` → `/workspace/KariyerOrkestra` (`feat/kariyer-ajansi-v2` dalı).
- Hafıza dosyaları (`context/`, `CLAUDE.md`) yalnızca yerel çalışma alanında güncellenir; bulutta `context/` üzerinde paralel değişiklik yapma (çakışmayı önlemek için). Kod değişiklikleri bulutta `feat/kariyer-ajansi-v2` dalında commit ve push edilir.
- Bulutta çalışırken canlı V1 konteynerine (`kariyerorkestra-v1-web-1`), `.env.v1` dosyasına ve canlı veri klasörüne (`CVO_DATA_DIR`) dokunma.

