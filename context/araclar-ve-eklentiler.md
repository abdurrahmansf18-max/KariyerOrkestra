# Araçlar ve Eklentiler

Bu dosya projede kullanılan veya ajanla birlikte otomatik gelen **Skill, MCP, Plugin, Hook (Kanca) ve CLI** araçlarının envanterini ve yeni araç araştırılırken başvurulacak güvenilir **GitHub ile dış kaynakları** içerir.

## Kullanım ve güvenlik kuralları

- Bu dosyaya kesinlikle API anahtarı, erişim belirteci (token) veya parola yazmayın; kimlik bilgilerini yalnızca ortam değişkenlerinde (`.env` veya sistem değişkenleri) tutun.
- Dosya okuma/yazma, metin arama ve terminal çalıştırma gibi her ajanda standart bulunan temel çekirdek araçları bu listeye yazmayın; yalnızca eklenti/yetenek katmanını (`Skill`, `MCP`, `Plugin`, `Hook`) ve projede fiilen kullanılan veya kurulan `CLI` araçlarını kaydedin.
- `CLI` araçları ajanla otomatik gelmez; bilgisayar genelindeki tüm CLI programları taranıp listeye doldurulmaz, yalnızca projede gerçekten kullanılan veya sonradan kurulanlar eklenir.
- **CLI ve yerel çalışma zamanı gerektiren araçlarda Docker konteyneri zorunluluğu:** Yerel makineye (host işletim sistemine) doğrudan CLI, paket veya ek servis kurulumu yasaktır. Kullanıcı bir CLI aracının (veya yerel kurulum gerektiren bir MCP/aracın) kurulumunu onayladığında, araç yerel makineye değil proje içi Docker ortamında (`docker-compose.yml` / `docker/`) o araca uygun izole bir konteyner açılarak (veya mevcut proje konteynerinde yapılandırılarak) kurulur; açılan/kullanılan konteyner ile yerel makineye kurulum yapılmadığı hem öneri aşamasında hem de kurulum tamamlandığında kullanıcıya açıkça bildirilir.
- Her kayıt için **Tür** (`Skill`, `MCP`, `Plugin`, `Hook`, `CLI`), **Konum / Ajan** (hangi ajanda veya klasörde tanımlı olduğu) ve **Kapsam** (`Her projede geçerli` veya `Sadece bu proje`) açıkça belirtilir.
- Birden fazla ajan kullanıldığında bir ajan, başka bir ajanın veya ortamın kaydettiği aracı kendi oturumunda göremiyorsa silmez; gerekirse `bu oturumda doğrulanamadı` notuyla korur.
- Otomatik tespit ve envanter güncellemesi her rastgele konuşmada değil; yalnızca yeni proje kurulumunda (`ILK-PROMPT.txt`), kullanıcı `"araç öner"` / `"hafızayı güncelle"` / `"bağlamı denetle"` dediğinde veya yeni bir araç kurulduğunda yapılır.
- Yeni bir araç kurulmadan önce kullanıcıya **evrensel (her projede geçerli / global) mi, yoksa sadece bu projeye özel mi** kurulup kaydedileceği mutlaka sorulur; kurulum yeri ve aşağıdaki tablo seçimi buna göre yapılır.
- Yalnızca doğrulanmış kurulu araçları veya kullanıcı tarafından onaylanıp kurulan araçları kaydedin; reddedilen önerileri buraya eklemeyin.
- Ajan, bir aracın kapsamını veya kurulum durumunu kesin doğrulayamıyorsa tahmin etmez; `doğrulanamadı` olarak belirtir.

## Araç araştırması ve doğrulama kaynakları

`arac-onerisi` becerisi projeye özel Skill, MCP, Plugin, Hook veya CLI ararken ve kurulum komutlarını doğrularken aşağıdaki **GitHub** ve **dış kaynakları** esas alır:

### A. GitHub kaynakları

| Kaynak | Bağlantı | Ne için kontrol edilir? |
|---|---|---|
| MCP Resmî Sunucu Deposu | `https://github.com/modelcontextprotocol/servers` | Referans ve topluluk destekli MCP sunucularını bulmak ve doğrulamak |
| Anthropic Resmî Beceriler (Skills) | `https://github.com/anthropics/skills` | Hazır, doğrulanmış skill şablonlarını ve yapısını incelemek |
| Claude Code Resmî Deposu | `https://github.com/anthropics/claude-code` | Claude Code eklenti, MCP ve yapılandırma kurallarını kontrol etmek |
| OpenAI Codex CLI Deposu | `https://github.com/openai/codex` | Codex CLI ve `.agents/skills` uyumluluk standartlarını doğrulamak |
| Aracın Kendi Resmî GitHub Deposu | *(Önerilen araca göre doğrulanır)* | `README.md`, son sürüm (`Releases`), bakım durumu ve lisans kontrolü |

### B. Dış kaynaklar (Resmî dizinler, dokümantasyonlar ve paket kayıtları)

| Kaynak | Bağlantı | Ne için kontrol edilir? |
|---|---|---|
| MCP Resmî Dokümantasyonu | `https://modelcontextprotocol.io` | Protokol standartları ve doğrulanmış entegrasyon rehberleri |
| Anthropic / Claude Dokümantasyonu | `https://docs.anthropic.com` | Resmî kurulum, MCP bağlantı ayarları ve güvenlik belgeleri |
| PyPI (Python Paket Kaydı) | `https://pypi.org` | Python tabanlı CLI ve MCP paketlerinin (`pip` / `uvx`) gerçek adlarını doğrulamak |
| npm (Node.js Paket Kaydı) | `https://www.npmjs.com` | Node.js tabanlı MCP sunucuları ve CLI araçlarının (`npx` / `npm`) güncel sürümlerini doğrulamak |
| Homebrew Formulae | `https://formulae.brew.sh` | macOS ve Linux için CLI araçlarının resmî kurulum adlarını doğrulamak |
| crates.io (Rust Paket Kaydı) | `https://crates.io` | Rust tabanlı CLI araçlarının (`cargo install`) doğruluğunu kontrol etmek |
| zengin bir dis kaynak `https://www.aitmpl.com/` 
Üreticinin Resmî Web Sitesi / API Belgeleri | *(İlgili servise göre doğrulanır)* | Üçüncü taraf servislerin (ör. Notion, GitHub, veri tabanları) resmî entegrasyonlarını teyit etmek |

## Otomatik gelen ve evrensel araçlar (Her projede geçerli)

<!--
Bu tablo şablonda başlangıçta boştur. Yeni bir projeye başlandığında
(ILK-PROMPT.txt) ya da denetimde aktif ajan; kendisiyle otomatik gelen veya
global tanımlı Skill, MCP, Plugin ve Hook bileşenlerini (temel çekirdek araçlar
ve kullanılmayan sistem CLI'ları hariç) buraya eksiksiz kaydeder.
Kullanıcı onayıyla evrensel (global) kurulan yeni araçlar da buraya eklenir.
-->

| Araç | Tür | Konum / Ajan | Kullanım Amacı | Kapsam | Durum |
|---|---|---|---|---|---|
| `agy-customizations` | Skill | Antigravity (yerleşik / builtin) | Antigravity beceri, kural, eklenti, kanca ve MCP yapılandırma rehberi | Her projede geçerli | aktif |
| `antigravity-guide` | Skill | Antigravity (yerleşik / builtin) | Antigravity özellikleri, CLI ve dokümantasyon rehberi | Her projede geçerli | aktif |
| `conversations` | Skill | Antigravity (yerleşik / builtin) | Yerel Antigravity oturumlarını yönetme | Her projede geçerli | aktif |
| `run-workflow` | Skill | Antigravity (yerleşik / builtin) | Çoklu ajan Python iş akışlarını (`run_workflow`) yazma ve yürütme | Her projede geçerli | aktif |
| `firecrawl` | MCP | Antigravity (MCP) | Web sayfası kazıma, arama ve haritalama (araştırma gerektiğinde) | Her projede geçerli | aktif |

## Projeye özel araçlar (Sadece bu proje)

<!--
Bu tablo şablonda başlangıçta boştur. Proje hedefleri ve sınırları belirlendikten
sonra yalnızca bu projeye özel (workspace içi) kurulan veya benimsenen Skill, MCP,
Plugin, Hook ve CLI araçları kullanıcı onayıyla buraya eklenir.
-->

| Araç | Tür | Konum / Ajan | Kullanım Amacı | Kapsam | Durum |
|---|---|---|---|---|---|
| `proje-hafizasi` | Skill | `.claude/skills/proje-hafizasi` · `.agents/skills/proje-hafizasi` | Proje bağlamını ve kaynak kayıtlarını güncelleme ve denetleme | Sadece bu proje | aktif |
| `arac-onerisi` | Skill | `.claude/skills/arac-onerisi` · `.agents/skills/arac-onerisi` | GitHub ve dış kaynaklardan doğrulanmış araç/eklenti önerisi üretme | Sadece bu proje | aktif |
| `mimari-3d` | Skill | `.claude/skills/mimari-3d` · `.agents/skills/mimari-3d` | Tek dosya etkileşimli 3B sistem mimarisi HTML'i üretme | Sadece bu proje | aktif |
| `docker` / `docker compose` | CLI | Bulut sunucu (`kariyerorkestra-cloud` · `compose.yml` / `compose.ca.yml`) | V1 web panelini ve testlerini izole konteynerde derleme ve çalıştırma | Sadece bu proje | aktif |
| `uv` (`0.13.9`) | CLI | Docker imajı içi (`Dockerfile` `bagimliliklar` katmanı) | `uv.lock` kilidine göre Python bağımlılıklarını kurma | Sadece bu proje | aktif |
| `latexmk` / minimal TeX Live | CLI | Docker imajı içi (`Dockerfile` `sistem` katmanı) | `sade` ve `moderncv` LaTeX şablonlarından ATS-dostu CV PDF derleme | Sadece bu proje | aktif |
| `ssh` | CLI | Kullanıcı bilgisayarı → `kariyerorkestra-cloud` | Bulut sunucu erişimi, `8765` web paneli tüneli ve `ajan.sock` yönlendirmesi | Sadece bu proje | aktif |
| `codex` / `agy` | CLI | Kullanıcı bilgisayarı (isteğe bağlı · `staj_ajan_istemci.py`) | Resmî yerel abonelik CLI'larını SSH soket köprüsüyle V1 paneline bağlama | Sadece bu proje | isteğe bağlı / yapılandırılabilir |
| `codex` ve `claude` | CLI | Bulutta V2 orkestrator Docker imajı | Sağlayıcı adaptörleri, gerçek oturum kullanıcıya ait | Sadece bu proje | Sürüm denetimi geçti |
| `agy` | CLI | V2 orkestrator, `orkestrator/compose.agy.yml` (`AGY_BINARY`, salt okunur) | Google Antigravity adaptörü (`1.5.32`, `--no-browser` giriş ve kota) | Sadece bu proje | aktif (yerel Docker) |
| `cloudflared` | Docker servisi | `KariyerOrkestra/tunel/compose.yml` (`cloudflare/cloudflared:latest`) | Şifre korumalı panel için izole Cloudflare HTTPS tüneli (mobil erişim) | Sadece bu proje | aktif (yerel Docker) |
| `python-jobspy` (`1.5.0`) | Kütüphane (Docker içi) | `KariyerOrkestra/araclar/ilan-servisi/Dockerfile` | Hesapsız LinkedIn & Indeed açık ilan araması (izole alt süreç, aç-kapa) | Sadece bu proje | aktif (yerel Docker) |
| `Apify` REST bağlayıcısı | Harici yedek API | `araclar/ilan-servisi/src/apify_kaynak.py` (`APIFY_TOKEN` `.env`'de) | İsteğe bağlı yedek Kariyer.net / LinkedIn aktör entegrasyonu | Sadece bu proje | yedek / yapılandırılabilir |
| `n8n` | CLI ve servis | Bulut, `n8n/compose.yml` | Beş sabit akış | Sadece bu proje | 2.50.14, zamanlama kapalı |
| Chromium ve Playwright Core | Tarayıcı testi | Bulut, `panel/tests/Dockerfile` | İzole panel kabulü | Sadece bu proje | aktif |
