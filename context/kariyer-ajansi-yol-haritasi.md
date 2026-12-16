# KariyerOrkestra → Kariyer Ajansı Kapsamlı Uygulama Yol Haritası (Kodlama Ajanı / Codex Devir Belgesi)

> **Bu belgenin amacı:** Bu dosya, proje geçmişini ve önceki konuşmaları bilmeyen bir kodlama ajanının (ör. Codex) bulut ortamına (`kariyerorkestra-cloud`) bağlanıp mevcut `KariyerOrkestra` V1 kod tabanını, onaylanan **4 katmanlı Kariyer Ajansı** mimarisine eksiksiz ve adım adım dönüştürebilmesi için hazırlanmış **tek başvuru yol haritasıdır**.
> **Durum:** Onaylı tasarım ve uygulama planı *(2026-12-16)*. Uygulama durumu ve doğrulama sonuçları `proje-ozeti.md` içinde tutulur.

---

## 1. Hızlı Bağlam ve Başlangıç Talimatları

### 1.1 Proje Ne Olacak?
**KariyerOrkestra**, referans proje `https://github.com/abdurrahmansf18-max/sosyal-medya-ajans-otomasyonu` ile aynı **4 katmanlı Dijital Ajans** mimarisini kullanan, **tek aday** odaklı, tamamen **Docker** içinde çalışan bir **CV, staj ve giriş seviyesi yazılım işi başvuru ajansı** olacaktır.

### 1.2 Referanslar ve Konumlar
- **Ana GitHub deposu:** `https://github.com/abdurrahmansf18-max/KariyerOrkestra.git` (`main` dalı)
- **Referans mimari deposu (örnek alınacak yapı):** `https://github.com/abdurrahmansf18-max/sosyal-medya-ajans-otomasyonu`
  - Özellikle incelenecek bölümler: `docker-compose.yml` (`include:`), `sozlesme/`, `ajans/`, `orkestrator/`, `n8n/`, `panel/` ve `araclar/`.
- **Bulut çalışma alanı:** `ssh kariyerorkestra-cloud` → `/workspace/KariyerOrkestra` (mevcut uygulama kodu `/workspace/KariyerOrkestra/KariyerOrkestra` altında).
- **Mevcut canlı V1 tabanı:** `main` dalındaki `cbf3fc3` commit'i (`364427f` V1 web uygulaması + `2a71aa2` hafıza şablonu).

### 1.3 Kodlama Ajanının Çalışma Düzeni ve Başlangıç Durumu (Laptop Codex CLI → Bulut SSH)
> **Çalışma modeli:** Kodlama ajanı (Codex CLI) kullanıcının **laptopundaki yerel hafıza klasöründen** (`/home/abdurrahman/Desktop/projects/Kariyer_orkestra`) başlatılır:
> - **Yerel klasör (`main` dalı):** Yalnızca proje hafızasını (`CLAUDE.md`, `AGENTS.md`, `context/`) okuma ve güncelleme alanıdır. **Buraya kesinlikle uygulama kodu, Docker dosyası veya canlı veri yazılmaz.**
> - **Bulut sunucu (`ssh kariyerorkestra-cloud` → `/workspace/KariyerOrkestra`, `feat/kariyer-ajansi-v2` dalı):** Tüm uygulama kodlama, git commit/push (kod için), Docker build/up ve test işlemleri SSH üzerinden bulutta yapılır. **Bulutta `context/` dosyalarını değiştirme** (hafıza güncellemeleri yalnızca yerelden yapılır; böylece iki dal arasında hafıza çakışması oluşmaz).

> **Hazır durum (`2026-12-16`):** Bulutta ön temizlik tamamlanmıştır:
> - Eski kullanılmayan Docker konteyneri, 6 eski imaj, sahipsiz ara imajlar ve 4.66 GB build cache temizlendi (disk: **49 GB boş / %19 dolu**).
> - Bulutta `/workspace/KariyerOrkestra` deposunda **`feat/kariyer-ajansi-v2`** dalı hazırlandı (`origin/feat/kariyer-ajansi-v2`).
> - Ölü Claude Code eklenti klasörleri (`.claude-plugin/`, `cv-orkestra/.claude-plugin/`, `.mcp.json`, `agents/`, `commands/`, `hooks/`, `skills/`) bu dalda temizlendi ve kalan 116 test Docker içinde geçti.

Kodlamaya başlamadan önce yalnızca şu 3 kontrolü yap:
1. Yerelde `CLAUDE.md`, `AGENTS.md`, `context/README.md` ve bu yol haritasını tamamen oku.
2. SSH üzerinden bulutta (`ssh kariyerorkestra-cloud 'cd /workspace/KariyerOrkestra && git status -sb'`) temiz `feat/kariyer-ajansi-v2` dalında olduğunu doğrula; canlı V1 konteynerine (`kariyerorkestra-v1-web-1`), `.env.v1` dosyasına ve canlı veri klasörüne (`CVO_DATA_DIR`) **dokunma / silme / commit etme**.
3. `sosyal-medya-ajans-otomasyonu` deposunun `docker-compose.yml`, `sozlesme/README.md`, `orkestrator/README.md` ve `ajans/README.md` dosyalarını yapısal referans olarak incele (ancak orkestrayı Claude Code'a kilitleme — bkz. Bölüm 4.2) ve bulutta doğrudan **Faz 0**'dan (`sozlesme/`) başla. Her faz sonunda önemli kalıcı değişiklikleri yerel `context/` hafızasına işle.

---

## 2. Bulut Geliştirme Ortamı Denetimi ve Kısıtlar (`kariyerorkestra-cloud`)

*2026-12-16 tarihli gerçek ortam ölçümü:*

| Kaynak / Bileşen | Ölçülen Gerçek Durum | Geliştirme İçin Anlamı / Kural |
|---|---|---|
| **CPU** | 5 çekirdek | Panel + Orkestratör + n8n + Araçlar + minimal TeX Live için yeterli. |
| **RAM** | 33 GB toplam / **30 GB boş** | Tüm 4 katmanlı Docker yığını rahatça çalışır. |
| **Disk** | 63 GB toplam / 11 GB dolu / **49 GB boş (%19)** *(ön temizlikle 28 GB açıldı)* | Çok-aşamalı (multi-stage) küçük Docker imajları kullan; `texlive-full` (~5 GB) kesinlikle yasak. Yeni derlemelerde gereksiz ara imaj biriktirme. |
| **Docker & Compose** | Docker `29.9.2`, Compose `v2.40.3` | Compose `include:` sözdizimini (v2.20+) tam destekler. |
| **Dolu Host Portları** | `22`, `1040`, `8000`, `8001`, `8080`, `8081`, `8082`, `8085`, `31460` *(sistem/ajan servisleri)* ve `8765` *(mevcut V1 web)* | **KRİTİK:** Yeni servisler host'ta **asla `8000`, `8001`, `8080`, `8081`, `8082`, `8085` portlarına bağlanmamalıdır!** Orkestratör ve tüm `araclar/*` servisleri yalnızca **Docker iç ağında** konuşur (host'a port açılmaz). |
| **Güvenli Host Portları** | Yalnızca `127.0.0.1` üzerine: **Panel** (`${PANEL_PORT:-3000}`, V1 kapatılıp geçiş tamamlanınca `8765` yapılabilir) ve **n8n** (`${N8N_PORT:-5678}`) | Tüm dış erişim SSH tüneli (`ssh -N -L 8765:127.0.0.1:8765 ...` / `-L 5678:127.0.0.1:5678`) veya VS Code Remote port yönlendirmesiyle yapılır. |
| **Proxy / CA Desteği** | Mevcut V1'de isteğe bağlı `compose.ca.yml` (`CVO_TRUSTED_CA_FILE`) kullanılmış | Yeni Compose yapısında da isteğe bağlı `compose.ca.yml` desteği korunmalıdır. |
| **Headless (Ekransız) Bulut** | Bulut VM'de yerel masaüstü tarayıcısı yok | Docker içindeki sağlayıcı oturum açma akışı (**Codex / Google Antigravity / Claude Code**) tarayıcıyı VM'de açmaya çalışmamalı; **device code / OAuth URL + callback / setup-token** akışını desteklemeli ve oturumları kalıcı özel birimde (`veri/oturumlar/`) saklamalıdır. |

---

## 3. Mevcut V1 Kod Tabanı Envanteri: Ne Kalsın, Ne Taşınsın, Ne Kalksın?

Mevcut kod tabanı `/workspace/KariyerOrkestra/KariyerOrkestra` altındadır. **Sıfırdan her şeyi çöpe atma**; aşağıdaki tabloya göre değerli çekirdeği koruyup `araclar/` ve `orkestrator/` katmanlarına taşı, gereksiz yükleri tamamen kaldır.

### 3.1 Koru ve Yeni Mimaride Değerlendir (Altın Çekirdek)
| Mevcut Dosya / Modül | Değerli Özellik | Yeni Mimari Konumu |
|---|---|---|
| `cv-orkestra/sunucu/src/cv_orkestra/profil.py` | Profil şeması (`kisisel`, `egitim`, `deneyim`, `projeler`, `beceriler`, `diller`, `sertifikalar`, `_en` alanları), kimlik doğrulama, uydurma engeli (`dogrulandi`), PDF/DOCX/TXT metin + tıklanabilir link çıkarımı | `araclar/cv-profil/` (HTTP servisi) |
| `cv-orkestra/sunucu/src/cv_orkestra/belgeler.py` + `sablonlar/sade/` + `sablonlar/moderncv/` | Onaylı profil kimliklerinden uydurmasız LaTeX CV derleme, SHA-256 bütünlüğü, minimal TeX Live uyumlu `moderncv` (`lmodern` yedekli) | `araclar/cv-profil/` (HTTP servisi + minimal TeX Live imajı) |
| `cv-orkestra/sunucu/src/cv_orkestra/ilanlar.py` + `stajlar.py` + `staj_dizin.py` | Kanonik URL tekilleştirme, şirket adı normalizasyonu, Türkiye + giriş seviyesi yazılım stajı filtresi, son başvuru tarihi (`YYYY-AA-GG`, TR saati), Dreamwork Türkiye dizini, Lever salt okunur çekme, kanıtlı yabancı öğrenci sınıflandırması (`acik`/`kisit`/`teyit`) | `araclar/ilan-servisi/` (HTTP servisi; ek olarak düzenlenebilir firma/sektör kara listesi eklenecek) |
| `staj_web.py` → `csv_liste()` | Formül enjeksiyon korumalı üniversite/asistan CSV dışa aktarımı | `araclar/ilan-servisi/` veya `araclar/rapor-cikti/` |
| `depo.py`, `sema.sql`, `veri.py`, `ortak.py` | SQLite bütünlük, atomik dosya yazımı, kilitli taşıma | İlgili `araclar/` servisleri veya ortak çekirdek paket |
| `staj_ajan_istemci.py` içindeki `codex_metadata()` ve `agy_metadata()` mantığı | Codex App Server ve Google Antigravity CLI'dan **otomatik model listesi, düşünme seviyesi (efor), 5 saatlik/haftalık kalan kota** okuma ve hesap değiştirme | `orkestrator/` içindeki **Tak-Çıkar Sağlayıcı Adaptörleri** (`codex` ve `agy` adaptörleri — artık yerel bilgisayar köprüsü değil, doğrudan Docker içinde!) |
| `testler/test_iskelet.py`, `test_akis.py`, `test_staj_web.py` içindeki çekirdek testler | Profil doğrulama, CV uydurma engeli, dedup, yabancı koşul kanıtı, CSV formül koruması testleri | Yeni `araclar/` ve `orkestrator/` test paketlerine uyarlanır |

### 3.2 Kaldırılacaklar (Gereksiz Yük ve Karmaşa)
- ~~`cv-orkestra/.claude-plugin/`, `.claude-plugin/`, `.mcp.json`, `agents/`, `commands/`, `hooks/`, `skills/`~~ → **`feat/kariyer-ajansi-v2` dalında ön temizlikle kaldırıldı.**
- `hooklar.py` (eski Claude Code hook kodu — Faz 1'de kaldırılır)
- `planlama.py` (Windows PowerShell Görev Zamanlayıcı — yerine `n8n` zamanlama gelecek, Faz 1'de kaldırılır)
- `gmail.py` ve `kurulum.py` (Windows `keyring` + `gmailmcp` — kapsam dışı, Faz 1'de kaldırılır)
- `sunucu.py` (eski tek-ajan MCP sunucusu — Faz 1'de kaldırılır)
- `staj_gonderim.py` (yalnızca yazılı izinli Lever işveren panosuna özel dar form gönderimi — yerine Onay Kutusundan hazır başvuru paketi + takip ekranı gelecek, Faz 1'de kaldırılır)
- `staj_ajan_yerel.py` ve kullanıcı bilgisayarından çalıştırılan yerel köprü (`staj_ajan_istemci.py` içindeki `codex_metadata`/`agy_metadata` Faz 2'de Docker sağlayıcılarına taşındıktan sonra kaldırılır)
- Yarı manuel "Markdown görev indir → başka ajanda çalıştır → JSON yapıştır" akışı
- `staj_web.py` + `web_sablonlari/` (eski ham HTML ekranlar — yeni Next.js `panel/` Faz 5'te devreye alınıp doğrulandıktan sonra kaldırılır)

---

## 4. Hedef 4 Katmanlı "Kariyer Ajansı" Mimarisi

### 4.1 Klasör Yapısı (Hedef)
```text
KariyerOrkestra/
├── docker-compose.yml                 # Compose `include:` ile tüm servisler
├── compose.ca.yml                     # İsteğe bağlı kurumsal/proxy CA demeti
├── .env.example                       # Yalnızca ortam değişkeni adları (gizli değer yok)
├── README.md                          # Kurulum, çalıştırma, bakım ve yedekleme kılavuzu
│
├── sozlesme/                          # Ortak JSON sözleşmeleri (Draft 2020-12)
│   ├── README.md                      # Veri klasörü düzeni, atomik yazım, kilit ve akış kuralları
│   ├── dogrula.py                     # Tüm şemaları ve .jsonl olaylarını doğrulayan betik
│   ├── semalar/                       # *.schema.json (profil, tercihler, ilan, onay-listesi, durum, olay, sohbet, ayarlar, saglayici-durum, analiz vb.)
│   └── ornekler/                      # Her şema için gerçekçi örnek JSON + örnek çalıştırma klasörü
│
├── ajans/                             # Model-bağımsız .md rol tanımları ve temel hafıza
│   ├── SEF.md                         # Şef (Orkestra yöneticisi) talimatı, karar ilkeleri ve hafıza kuralları
│   ├── roller/
│   │   ├── profil-github.md           # Profil & GitHub Uzmanı
│   │   ├── ilan-arastirici.md         # İlan Araştırıcı (TR / Ankara öncelikli yazılım stajı ve giriş seviyesi iş)
│   │   ├── uygunluk-denetcisi.md      # Uygunluk & Yabancı Öğrenci Koşul Denetçisi
│   │   ├── cv-basvuru-yazari.md       # CV Kayıt Seçici & Başvuru Metni Yazarı (uydurma engelli)
│   │   └── basvuru-analizcisi.md      # Başvuru Geçmişi & Dönüş Analizcisi
│   ├── context/                       # Temel hafıza (ekip yönetir, şef salt okur)
│   │   ├── README.md
│   │   ├── ajans-ozeti.md
│   │   ├── gorev-haritasi.md
│   │   ├── kurallar-ve-sinirlar.md
│   │   └── kararlar.md
│   └── hafiza-sablonu/                # Yaşayan hafızanın (veri/hafiza/) başlangıç şablonları
│       ├── README.md
│       ├── aday-tercihleri.md
│       ├── hedefler.md
│       ├── elenen-firmalar.md
│       ├── basvuru-dersleri.md
│       └── ekip-talepleri.md
│
├── orkestrator/                       # İKİ PARÇALI ORKESTRA (Docker servisi, yalnızca iç ağda)
│   ├── Dockerfile                     # Python 3.12 + resmi sağlayıcı CLI'ları (codex, agy, claude)
│   ├── compose.yml
│   ├── src/
│   │   ├── motor/                     # PARÇA A: Sağlayıcıdan bağımsız sabit Orkestra Motoru
│   │   │   ├── app.py                 # HTTP API (calistir, calistirmalar, SSE olaylar, iptal, sohbetler, saglayicilar, n8n koprusu, saglik)
│   │   │   ├── kuyruk.py              # Tek-aday sıralı çalıştırma kuyruğu (kota koruması)
│   │   │   ├── yurutucu.py            # Adım akışı, şema doğrulama, yeniden-dene (max 1), geri-gonder (max 1), doğrulama (max 3), gerekçeli karar kaydı
│   │   │   ├── hafiza.py              # Yaşayan hafıza (veri/hafiza/) başlatma, güvenli okuma/yazma, çelişki/doğrulanmamış işaretleme
│   │   │   ├── sohbet.py              # Şefle sohbet geçmişi ve bağlam yönetimi
│   │   │   └── olaylar.py             # Tek yazıcılı olaylar.jsonl + SSE akışı
│   │   └── saglayicilar/              # PARÇA B: Tak-Çıkar Sağlayıcı Katmanı
│   │       ├── taban.py               # Ortak arayüz ve dinamik yetenek sözleşmesi
│   │       ├── codex.py               # OpenAI Codex CLI adaptörü (model, efor, 5h/haftalık kota, hesap değiştirme)
│   │       ├── agy.py                 # Google Antigravity CLI adaptörü (model, efor, 5h/haftalık kota, hesap değiştirme)
│   │       ├── claude.py              # Claude Code CLI adaptörü (oturum/setup-token, desteklediği modeller; desteklemediği kota alanı kapalı)
│   │       ├── sahte.py               # Test ve geliştirme için deterministik sahte sağlayıcı (sıfır token!)
│   │       └── yoneticisi.py          # Varsayılan + rol bazlı esnek model/efor çözümleyici
│   └── tests/
│
├── n8n/                               # Sabit iş akışları ve zamanlama (Docker servisi, 127.0.0.1:5678)
│   ├── compose.yml
│   ├── README.md
│   ├── akis.sh                        # Akışları içe/dışa aktarma betiği
│   └── akislar/
│       ├── ilan-kesfi.json            # Kaynaklardan ilan çekme + dedup + kural filtresi
│       ├── paket-hazirlama.json       # CV PDF derleme + CSV güncelleme + Onay Kutusuna yazma
│       ├── zamanlama.json             # Günlük/haftalık otomatik ilan tarama (varsayılan kapalı)
│       ├── saglik-kontrolu.json       # Servis sağlık kontrolü
│       └── akis-hatasi.json           # Hata yakalama ve orkestratöre bildirim
│
├── araclar/                           # Bağımsız deterministik araçlar (Docker HTTP servisleri, yalnızca iç ağda)
│   ├── ilan-servisi/                  # Dreamwork TR + Lever salt okunur + elle ekleme + dedup + TR yazılım staj filtresi + kanıtlı yabancı koşul + firma kara listesi + formül korumalı üniversite CSV
│   │   ├── Dockerfile
│   │   ├── compose.yml
│   │   └── src/ + tests/
│   └── cv-profil/                     # Profil şema/onay motoru + PDF/DOCX/TXT metin/link çıkarımı + GitHub kamu repo özeti + minimal TeX Live (sade/moderncv) deterministik PDF derleyici + SHA-256 doğrulama
│       ├── Dockerfile
│       ├── compose.yml
│       └── src/ + tests/
│
├── panel/                             # Modern Yönetim & Onay Paneli (Next.js + Tailwind CSS + TypeScript)
│   ├── Dockerfile                     # Multi-stage standalone production build
│   ├── compose.yml                    # Yalnızca 127.0.0.1:${PANEL_PORT:-3000}:3000 (geçişte 8765'e alınabilir)
│   └── src/app/                       # Sayfalar ve sunucu tarafı API proxy uçları
│
└── veri/                              # DEPOYA GİRMEZ (.gitignore) — tek adayın tüm canlı verisi
    ├── ayarlar.json                   # Sağlayıcı, varsayılan model, rol bazlı model atamaları, n8n/zamanlama ayarları
    ├── profil/                        # Onaylı profil sürümleri, taslaklar, yüklenen kaynak CV'ler
    ├── tercihler.json                 # Yapılandırılmış arama & başvuru tercihleri
    ├── onay-listesi.json              # Onay Kutusu + başvuru/asistan takip durumları (kilit klasörüyle atomik yazım)
    ├── belgeler/                      # Üretilen CV PDF'leri (SHA-256 doğrulanmış) ve CSV çıktıları
    ├── hafiza/                        # Yaşayan hafıza (Şef yönetir: aday-tercihleri.md, hedefler.md, elenen-firmalar.md, basvuru-dersleri.md, ekip-talepleri.md)
    ├── sohbetler/                     # Şefle sohbet geçmişi
    ├── calistirmalar/                 # YYYY-AA-GG-<sıra>/{durum.json, olaylar.jsonl, kararlar.jsonl, ara çıktılar}
    ├── analiz/                        # Başvuru dönüş analiz raporları
    └── oturumlar/                     # Docker içi sağlayıcı oturum/kimlik birimi (0700 izinli, depoya girmez)
```

---

### 4.2 İki Parçalı Orkestra Tasarımı (En Kritik Mimari Gereksinim)

> **KRİTİK FARK (`sosyal-medya-ajans-otomasyonu`'ndan ayrılan nokta):** Referans proje orkestrasını doğrudan Claude Code'un `--agent` ve `--resume` mekanizmasına bağlar. **KariyerOrkestra'da bu YAPILMAZ.** Orkestra tamamen sağlayıcıdan bağımsız olmalıdır ki `.md` rol dosyaları Codex, Google Antigravity ve Claude Code'da birebir aynı çalışsın.

#### Parça A — Sabit Orkestra Motoru (`orkestrator/src/motor/`)
- **Çalıştırma türleri:**
  - `kesif-ve-hazirlama`: Yaşayan hafızayı hazırla → n8n `ilan-kesfi` akışıyla yeni ilanları çek/filtrele → Şef ve uzman alt ajanlarla uygunluk/yabancı koşul değerlendirmesi + ilana özel CV seçimi + başvuru metni üret → n8n `paket-hazirlama` akışıyla CV PDF'lerini derleyip **Onay Kutusu**na (`onay-listesi.json`, `durum: bekliyor`) bırak.
  - `tek-ilan-hazirla`: Kullanıcının elle eklediği veya seçtiği tek bir ilan için uygunluk + CV PDF + başvuru metni üretip Onay Kutusuna bırak.
  - `profil-cikar`: Yüklenen CV + GitHub bağlantısından `profil-github.md` rolüyle onay bekleyen profil taslağı çıkar.
  - `analiz`: Başvuru takip geçmişi ve ret/mülakat notlarından `basvuru-analizcisi.md` rolüyle özet rapor (`veri/analiz/<tarih>.json`) üret.
- **Sıralı kuyruk:** Aynı anda gelen çalıştırmalar anında kimlik (`YYYY-AA-GG-<sıra>`) alır, sıraya girer ve abonelik kotasını korumak için tek tek yürür.
- **Canlı olay akışı (SSE):** `GET /calistirmalar/{id}/olaylar` uç noktası `olaylar.jsonl` üzerinden tüm adım değişikliklerini, aktif ajanı, kullanılan sağlayıcı/modeli, n8n akış bildirimlerini, karar gerekçelerini ve kota/hata uyarılarını canlı yayınlar.
- **İptal:** `POST /calistirmalar/{id}/iptal` çalışan alt süreci güvenle durdurur ve çalıştırmayı `KULLANICI_IPTAL` ile kapatır.
- **Karar ve hata toparlama kuralları (referans projedeki disiplin):**
  - `yeniden-dene`: Şema ihlali veya geçici araç/sağlayıcı hatasında aynı adım için **en fazla 1 kez**.
  - `geri-gonder`: Çıktı içerik/kural açısından kusurluysa (ör. CV'de onaylı profil dışı kimlik geçerse veya kanıtsız yabancı kısıt hükmü verilirse) gerekçesiyle önceki ajana **en fazla 1 kez** geri gönder.
  - Doğrulama tur sınırı: Bir çalıştırmada **en fazla 3 tur**.
  - Her karar `kararlar.jsonl` ve `olaylar.jsonl` içine kısa Türkçe gerekçeyle yazılır.
- **Şefle Sohbet (`sohbet.py`):**
  - Paneldeki `/sohbet` ekranından Şefle konuşulur.
  - Sohbet geçmişi sağlayıcı oturumuna değil **bizim `veri/sohbetler/<id>/mesajlar.jsonl` dosyamıza** bağlıdır — böylece kullanıcı sohbet ortasında bile sağlayıcı/hesap değiştirebilir!
  - Şef, kesinleşen kullanıcı tercihlerini `veri/hafiza/` dosyalarına işler; ana yapıya dair değişiklik taleplerini (ör. "yeni ajan ekle", "onay kutusunu kaldır") uygulamaz, `veri/hafiza/ekip-talepleri.md` dosyasına yazar.

#### Parça B — Tak-Çıkar Sağlayıcı Katmanı (`orkestrator/src/saglayicilar/`)
- **Desteklenecek 3 gerçek sağlayıcı (+ 1 `sahte` test sağlayıcısı):**
  1. `codex` (OpenAI Codex CLI — Docker içinde)
  2. `agy` (Google Antigravity CLI — Docker içinde)
  3. `claude` (Claude Code CLI — Docker içinde)
  4. `sahte` (Sıfır token harcayan deterministik test sağlayıcısı — tüm geliştirme ve CI/CD kabul testleri için zorunlu!)
- **Dinamik Yetenek Sözleşmesi (`GET /saglayicilar`):**
  Her sağlayıcı kendisi için şu yetenek bayraklarını ve anlık durumu döndürür:
  ```json
  {
    "id": "codex",
    "ad": "OpenAI Codex",
    "kurulu": true,
    "bagli": true,
    "hesap": "ab…@gmail.com",
    "plan": "Plus",
    "yetenekler": {
      "model_listesi": true,
      "efor_secimi": true,
      "kota_5_saat": true,
      "kota_haftalik": true,
      "hesap_degistirme": true,
      "giris_turu": "device_or_url"
    },
    "modeller": [
      {"id": "gpt-5.4", "ad": "GPT-5.4", "eforlar": ["low", "medium", "high", "xhigh"], "varsayilan_efor": "medium"}
    ],
    "kotalar": [
      {"pencere": "5 saatlik", "kalan_yuzde": 82.0, "yenilenme": "2026-12-16T23:00:00Z", "grup": "Codex"},
      {"pencere": "Haftalık", "kalan_yuzde": 64.5, "yenilenme": "2026-12-21T00:00:00Z", "grup": "Codex"}
    ]
  }
  ```
  - **Zorunlu UI kuralı:** Bir sağlayıcı belirli bir alanı desteklemiyorsa (`false` ise — ör. Claude Code'da 5 saatlik/haftalık kota API'si yoksa) panel o kartı/seçiciyi gizler veya "Bu sağlayıcı kota bilgisi sağlamıyor" der; **asla sahte/tahmini veri uydurulmaz**.
- **Rol Bazlı Esnek Model Atama (`veri/ayarlar.json`):**
  - Kullanıcı önce bir **Varsayılan Sağlayıcı + Model + Efor** belirler.
  - Ek olarak isterse her uzman rol (`sef`, `profil-github`, `ilan-arastirici`, `uygunluk-denetcisi`, `cv-basvuru-yazari`, `basvuru-analizcisi`) için ayrı **Sağlayıcı + Model + Efor** atayabilir (`null` bırakılan roller varsayılanı kullanır).
- **Güvenlik sınırı:** Sağlayıcı CLI'ları çalıştırılırken yalnızca izin verilen salt okunur/girdi bağlamı verilir; ilan/CV metinleri veri olarak ayrılır (prompt injection koruması) ve sağlayıcı doğrudan dosya sistemine yazamaz — tüm yazım ve şema doğrulaması Orkestra Motorundan geçer.

---

### 4.3 Kullanıcı Girdileri ve Veri Modeli (Mevcut V1'deki 3 Sorunun Kesin Çözümü)

Mevcut V1'de tespit edilen 3 kritik sorun yeni panelde tamamen giderilir:
1. ~~Profil formunda deneyim, dil, sertifika, telefon, GitHub/LinkedIn, not ortalaması eksikti~~ → **Tüm bölümler eksiksiz kart/form arayüzünde olacak.**
2. ~~Profil onaylanınca düzenleme formu kaybolup ham JSON'a düşüyordu~~ → **Kullanıcı hiçbir zaman ham JSON görmek/düzenlemek zorunda kalmayacak; onaylı profil de istenildiği zaman kart kart düzenlenip yeni sürüm olarak onaylanabilecek.**
3. ~~Arama ve başvuru tercihleri hiç alınmıyordu~~ → **Ayrı "Arama Tercihleri & Kurallarım" sekmesi (ve Şefle Sohbet entegrasyonu) eklenecek.**

#### Zorunlu Kullanıcı Girdi Grupları (Tek Aday)
- **Grup 1 — Aday Profili (`veri/profil/`):**
  - *Kişisel & Bağlantılar:* Ad soyad, e-posta, telefon, şehir, ülke, GitHub kullanıcı adı/URL, LinkedIn, portföy/web.
  - *Eğitim:* Kurum, bölüm, derece, başlangıç, bitiş/beklenen mezuniyet, not ortalaması, şehir (+ isteğe bağlı İngilizce karşılık).
  - *Deneyim:* Kurum, unvan, tür (`staj`, `tam_zamanli`, `yari_zamanli`, `gonullu`, `serbest`), tarihler, maddeler.
  - *Projeler:* Proje adı, tür (`kisisel`, `ekip`, `ders`, `staj`), açıklama, kullanılan teknolojiler, GitHub bağlantısı, maddeler.
  - *Beceriler:* Ad, kategori (`programlama_dili`, `cerceve`, `veritabani`, `arac`, `diger`).
  - *Diller:* Dil, seviye, belge.
  - *Sertifikalar:* Ad, kurum, tarih, doğrulama URL'si.
  - *Hızlı Başlangıç:* PDF/DOCX/TXT CV yükleme + GitHub kullanıcı adı girişi → `profil-github` ajanı taslağı çıkarır → kullanıcı kartlarda düzeltip onaylar.
- **Grup 2 — Arama Tercihleri & Kurallarım (`veri/tercihler.json` + `veri/hafiza/aday-tercihleri.md`):**
  - *Vatandaşlık / çalışma izni durumu:* `tc_vatandasi` | `yabanci_ogrenci` | `calisma_izni_var` (yabancı kısıt filtresinin ve uyarılarının dayanağı).
  - *Aranan pozisyon türü ve dönem:* Zorunlu yaz stajı / uzun dönem staj / yeni mezun iş; hedef tarih aralığı ve iş günü.
  - *Şehir ve çalışma şekli:* Öncelikli şehirler (ör. Ankara), kabul edilen diğer şehirler, uzaktan / hibrit / ofis tercihi.
  - *Hedef roller ve istenmeyen alanlar:* Örn. hedeflenen `Backend, Python, Yapay Zekâ, Full-Stack`; istenmeyen `ERP, Destek, Satış`.
  - *Hariç tutulacak firmalar / sektörler:* Düzenlenebilir kara liste (ör. yabancı öğrenci kabul etmeyen savunma sanayii firmaları veya adayın istemediği firmalar).
  - *CV dili ve şablon tercihi:* `turkce` | `ingilizce` | `ilana_gore_otomatik`; şablon `sade` | `moderncv`.
  - *Üniversite / asistan takip alanları:* İsteğe bağlı danışman/asistan adı ve CSV dışa aktarım tercihleri.

---

### 4.4 Modern Yönetim ve Onay Paneli (`panel/` — Next.js + Tailwind CSS + TypeScript)

Tek aday için sade, temiz sol menülü modern uygulama düzeni:

| Sayfa | Rota | Temel İşlev |
|---|---|---|
| **Genel Bakış & Çalıştır** | `/` | Tek tıkla "İlan Ara ve Paket Hazırla" düğmesi, bekleyen onay sayısı, son başvurular, aktif sağlayıcı ve (destekliyorsa) kalan kota özeti. |
| **Canlı İzleme & Çalıştırmalar** | `/canli`, `/calistirmalar` | Aktif ve geçmiş çalıştırmalar, SSE canlı adım akışı, hangi ajanın hangi modelle çalıştığı, şefin karar gerekçeleri, tek tıkla **İptal**. |
| **Onay Kutusu** | `/onay` | **Ana karar ekranı.** Sol panel: ilan özeti, yabancı öğrenci uygunluk rozeti + ilan metninden doğrudan alıntı kanıtı, son başvuru tarihi, başvuru/e-posta metni, resmî başvuru bağlantısı. Sağ panel: **gömülü canlı CV PDF önizlemesi**. Alt çubuk: **Onayla** / **Reddet** / **Not Bırak** *(notlar yaşayan hafızaya işlenir)*. |
| **Şefle Sohbet** | `/sohbet` | Şefle doğal dilde sohbet; tercih ekleme/güncelleme, durum sorma, çalıştırma başlatma. Kalıcı kararlar yaşayan hafızaya yazılır; ana yapı istekleri ekip taleplerine kaydedilir. |
| **Başvuru Takip & Geçmiş** | `/basvurular` | Onaylanan hazır başvuru paketleri: özel CV PDF indir, başvuru metnini tek tıkla kopyala, resmî başvuru sayfasını aç, seçili firmaları **Üniversite/Asistan CSV** olarak indir, durum güncelle (`hazir` → `basvuruldu` → `asistana_iletildi` → `gorusme` → `teklif` / `olumsuz`) + takip tarihi ve notu. |
| **Aday Profili & Tercihler** | `/profil` | İki sekmeli, **sıfır ham JSON** arayüz: (1) CV yükle + GitHub ekle + tüm profil bölümlerini kartlarla düzenle/onayla, (2) Arama Tercihleri & Kurallarım. |
| **Analiz** | `/analiz` | Başvuru dönüş oranları, hangi rol/firma tipinde daha iyi sonuç alındığı, ret notu özetleri ve "Yeni Analiz Çalıştır" düğmesi. |
| **Ajanlar & Ayarlar** | `/ayarlar` | **Codex / Google Antigravity / Claude Code** bağlantısı, headless uyumlu giriş/hesap değiştirme, sağlayıcının desteklediği yeteneklerin dinamik gösterimi (model, efor, 5h/haftalık kota), varsayılan + **rol bazlı esnek model atama** tablosu, `n8n` zamanlama durumu. |

---

## 5. Aşamalı Uygulama Planı (Faz 0–6)

Her faz kendi kabul ölçütleriyle doğrulanmadan bir sonraki faza geçilmez.

### Faz 0 — Hazırlık, Yedekleme ve Ortak Sözleşme (`sozlesme/`)
- **Yapılacaklar:**
  - `origin/main` üzerinden çalışma dalı aç; çalışan V1 veri dizinine dokunma.
  - `sozlesme/semalar/` içine tüm JSON şemalarını (Draft 2020-12) yaz: `profil`, `tercihler`, `ilan`, `uygunluk-notu`, `onay-listesi`, `calistirma-durumu`, `olay`, `karar`, `sohbet`, `sohbet-mesaji`, `ayarlar`, `saglayici-durum`, `analiz-raporu`.
  - `sozlesme/ornekler/` örnek verilerini, `sozlesme/README.md` ve `sozlesme/dogrula.py` doğrulayıcısını oluştur.
- **Kabul ölçütü:** `dogrula.py` Docker konteyneri içinde bütün örnek dosyaları çıkış kodu `0` ile doğrular.

### Faz 1 — Temizlik ve Bağımsız Araçlar Katmanı (`araclar/`)
- **Yapılacaklar:**
  - Bölüm 3.2'deki kaldırılacak eski miras dosyalarını temizle (eski `staj_web.py` Faz 5'te yeni panel hazır olunca kaldırılabilir veya aynı dalda temizlenebilir).
  - Mevcut altın çekirdekten iki temiz, minimal Docker HTTP aracı çıkar (host'a port açmadan, sadece iç ağda):
    1. `araclar/ilan-servisi`: Dreamwork TR + Lever salt okunur çekme + elle ilan ekleme + kanonik URL tekilleştirme + Türkiye/giriş seviyesi yazılım stajı filtresi + kanıtlı yabancı öğrenci sınıflandırması + düzenlenebilir firma/sektör kara listesi + formül enjeksiyon korumalı üniversite CSV üretimi.
    2. `araclar/cv-profil`: `profil.py` doğrulama/onay/sürümleme + PDF/DOCX/TXT metin & tıklanabilir link çıkarımı + kamu GitHub repo özeti + minimal TeX Live (`sade` & `moderncv`) ile deterministik CV PDF derleme ve SHA-256 doğrulama.
- **Kabul ölçütü:** Her iki araç konteyneri `/saglik` uç noktasından `ok` döner; taşınan çekirdek birim testleri (uydurma engeli, dedup, yabancı koşul kanıtı, firma kara listesi, CSV formül koruması, LaTeX PDF derleme) konteyner içinde %100 geçer.

### Faz 2 — İki Parçalı Orkestra, `.md` Roller ve 3 Docker Sağlayıcısı (`ajans/` + `orkestrator/`)
- **Yapılacaklar:**
  - `ajans/SEF.md`, `ajans/roller/*.md` (5 uzman rol), `ajans/context/*` ve `ajans/hafiza-sablonu/*` dosyalarını model-bağımsız Türkçe sözleşmelerle yaz.
  - `orkestrator/src/motor/` içinde sabit Orkestra Motorunu kur: sıralı kuyruk, `durum.json`, `olaylar.jsonl` + SSE akışı, iptal, sınırlı `yeniden-dene` / `geri-gonder` / doğrulama tur limiti + gerekçeli karar kaydı, yaşayan hafıza (`veri/hafiza/`) yönetimi, sağlayıcı-bağımsız Şefle Sohbet.
  - `orkestrator/src/saglayicilar/` içinde 4 adaptörü kur: `sahte` (test), `codex`, `agy`, `claude` — dinamik yetenek bayrakları, headless uyumlu Docker içi oturum/hesap değiştirme ve rol bazlı model/efor çözümleyiciyle.
- **Kabul ölçütü:**
  - `sahte` sağlayıcıyla `kesif-ve-hazirlama`, `tek-ilan-hazirla`, `profil-cikar`, `analiz` ve `sohbet` akışlarının tamamı sıfır token harcayarak uçtan uca geçer; üretilen tüm JSON/JSONL çıktıları `sozlesme/dogrula.py` ile doğrulanır.
  - `yeniden-dene`, `geri-gonder`, `iptal` ve `rol bazlı model atama` birim testleri geçer.
  - `codex`, `agy`, `claude` adaptörleri dinamik yetenek ve sözleşme testlerinden geçer (desteklenmeyen kota alanında sahte veri dönmediği test edilir).

### Faz 3 — `n8n` Sabit İş Akışları ve Zamanlama (`n8n/`)
- **Yapılacaklar:**
  - `n8n/compose.yml` (`127.0.0.1:${N8N_PORT:-5678}:5678`), `n8n/akis.sh` (içe/dışa aktarma) ve `n8n/akislar/` altındaki 5 akışı (`ilan-kesfi`, `paket-hazirlama`, `zamanlama`, `saglik-kontrolu`, `akis-hatasi`) oluştur.
  - Orkestratör ↔ n8n köprü uçlarını bağla; `zamanlama` akışını varsayılan **kapalı** bırak.
- **Kabul ölçütü:** `n8n` konteyneri sağlıklı açılır, `akis.sh ice-aktar` hatasız çalışır, `ilan-kesfi` ve `paket-hazirlama` akışları `sahte` modda orkestratör üzerinden uçtan uca tamamlanıp `onay-listesi.json`'a kayıt yazar.

### Faz 4 — Modern Panel Bölüm 1: İskelet, Profil, Tercihler ve Dinamik Ajanlar (`panel/`)
- **Yapılacaklar:**
  - Next.js + Tailwind CSS + TypeScript multi-stage Docker konteynerini kur (`127.0.0.1:${PANEL_PORT:-3000}:3000`, geçiş sonunda `8765` uyumlu).
  - Sol menü, tema ve temel düzeni kur.
  - `/profil` sayfasını (tamamen JSON'suz kart/form Aday Profili + CV yükle/GitHub + onay akışı + Arama Tercihleri & Kurallarım sekmesi) geliştir.
  - `/ayarlar` sayfasını (Codex / Antigravity / Claude Code dinamik yetenek kartları, headless giriş/hesap değiştirme, destekleyenlerde 5h/haftalık kota, varsayılan + rol bazlı esnek model/efor atama) geliştir.
- **Kabul ölçütü:** Panel Docker içinde hatasız derlenir ve açılır; kullanıcı ham JSON görmeden profil oluşturup onaylayabilir, onay sonrası kartla yeniden düzenleyebilir, arama tercihlerini kaydedebilir ve sağlayıcı yeteneklerine göre dinamik model/kota ekranını kullanabilir.

### Faz 5 — Modern Panel Bölüm 2: Çalıştır, Canlı İzleme, Onay Kutusu, Sohbet, Takip, Analiz (`panel/`)
- **Yapılacaklar:**
  - `/` (Genel Bakış & Çalıştır), `/canli` & `/calistirmalar` (SSE canlı izleme + iptal + karar gerekçeleri), `/onay` (yan yana ilan kanıtı + başvuru metni + gömülü PDF önizleme + Onayla/Reddet/Not bırak), `/sohbet` (Şefle Sohbet), `/basvurular` (hazır paketler, kopyala/indir, üniversite CSV, durum takibi), `/analiz` sayfalarını geliştir.
  - Eski `staj_web.py` + `web_sablonlari/` dosyalarını temizle.
- **Kabul ölçütü:** `sahte` sağlayıcıyla tarayıcı/API duman testlerinde tüm 7 ana sayfa hatasız çalışır; Onay Kutusunda bırakılan ret/düzenleme notu `veri/hafiza/` altına işlenir; üniversite CSV indirilir ve formül korumalıdır.

### Faz 6 — Tam Yığın Entegrasyon, Güvenlik Denetimi ve Bulut Geçişi
- **Yapılacaklar:**
  - Kök `docker-compose.yml` (`include:` ile tüm bileşenler) ve isteğe bağlı `compose.ca.yml` dosyasını tamamla; `.env.example` ve `README.md` dokümantasyonunu yaz.
  - Bulutta `docker compose up -d --build --wait` ile tam sistemi kaldır; tüm servislerin sağlık durumunu, port bağlamalarını (yalnızca `127.0.0.1`), disk kullanımını ve gizlilik sınırlarını denetle.
  - En az 1 gerçek sağlayıcı oturumuyla (kullanıcının seçtiği Codex/Antigravity/Claude Code) uçtan uca duman testi yap.
  - Değişiklikleri düzenli commit'lerle çalışma dalına işle ve kullanıcı onayına sun.
- **Kabul ölçütü:**
  - `docker compose up -d --build --wait` tüm servisleri `healthy` duruma getirir.
  - Host makinede hiçbir proje paketi kurulu değildir; dolu sistem portlarıyla (`8000`, `8080`, `8085` vb.) çakışma yoktur.
  - `git status` içinde hiçbir `.env`, oturum dosyası, kişisel CV veya `veri/` dosyası bulunmaz.
  - Tüm şema, birim ve entegrasyon testleri geçer.

---

## 6. Değişmez Güvenlik ve Kalite Kırmızı Çizgileri

1. **Host kurulumu yasak:** Tüm Python, Node, TeX Live, n8n ve ajan CLI araçları yalnızca Docker imajlarının içindedir.
2. **Sıfır gizli veri sızıntısı:** `.env`, OAuth/session dosyaları (`veri/oturumlar/`), API anahtarları ve kişisel aday verisi (`veri/`) kesinlikle git deposuna girmez.
3. **Uydurma engeli:** CV'deki her madde onaylı profil kimliğine bağlıdır; doğrulama başarısızsa PDF üretilmez.
4. **Onay Kutusu atlanamaz:** Hiçbir çıktı kullanıcı onayı olmadan tamamlandı/iletildi sayılmaz; otomatik/onaysız başvuru gönderimi yoktur.
5. **Veri–talimat ayrımı:** İlan metni ve CV metni salt veridir; prompt injection denemeleri yürütülmez.
6. **Sahte kota/yetenek yasak:** Bir sağlayıcının sunmadığı kota/efor/hesap özelliği asla tahmin edilip gösterilmez.
7. **Atomik yazım ve kilit:** Paylaşılan JSON dosyaları (`onay-listesi.json`, `durum.json`, `profil`) geçici dosya + yeniden adlandırma (ve çoklu yazıcılı dosyalarda kilit klasörü) ile yazılır.
8. **Şeffaf teslim raporu:** Her faz sonunda yapılan değişiklikler, etkilenen dosyalar, çalıştırılan doğrulama komutları ve sonuçları ile varsa doğrulanamayan noktalar açıkça raporlanır.
