# Staj ve İş Başvuru Orkestratörü — V1 Plan Değerlendirmesi ve Mimari Tasarım

> **Dosya amacı ve durumu:** Bu dosya, `https://github.com/bessar2004/cv-orkestra` kod tabanı incelemesine dayalı ayrıntılı V1 taslak değerlendirmesini ve mimari seçenek analizini içerir *(karar öncesi taslak; hızlı karar özeti için bkz. `v1-icin-okunmasi-gereken.md`)*.

## Amaç ve Kod Tabanı İnceleme Özeti

Bu belge, `https://github.com/bessar2004/cv-orkestra` deposunun kaynak koduna dayanarak elindeki **V1 Taslağı** dürüst ve teknik biçimde değerlendirir: nelerin V1 çekirdeğinde kalması, nelerin ertelenmesi/çıkması, nelerin güçlendirilmesi ve hangi kritik kararların netleştirilmesi gerektiğini ortaya koyar.

### `bessar2004/cv-orkestra` Kod Tabanından Doğrulanan Gerçekler

Depo doğrudan incelendiğinde şu somut durumlar doğrulandı:

1. **Zaten çok güçlü ve korunması gereken parçalar:**
   - **SQLite veri bütünlüğü (`sema.sql`):** `belge`, `gonderim_paketi`, `paket_eki`, `onay`, `onay_kalemi`, `gonderim` tabloları SHA-256 doğrulamalı ve SQLite `BEFORE UPDATE/INSERT` tetikleyicileriyle değişmez (`immutable`) yapıda.
   - **Uydurma engeli (`belgeler.py`):** CV içeriğindeki her maddenin onaylı profil kimliklerine bağlı olması ve kritik sorun varsa paket oluşturulmaması zaten Python kodunda uygulanmış.
   - **İlan tekilleştirme ve filtreleme (`ilanlar.py`):** Kanonik URL temizliği, şirket hukuki ek normalizasyonu (`A.Ş.`, `Ltd. Şti.`), parmak izi tabanlı benzerlik ve hariç şirket filtresi zaten mevcut.
   - **JobSpy izolasyonu (`jobspy_kaynak.py`):** JobSpy halihazırda ayrı alt süreçte (`240s` zaman aşımı, proxy yok, 429'da yeniden deneme yok) çalışıyor; hata verirse diğer kaynakları çökertmiyor.
   - **Yapılandırılabilir veri yolu (`ayarlar.py`):** `CV_ORKESTRA_VERI` ortam değişkeni zaten destekleniyor; Windows dışındaki sistemlerde `~/Documents/CV Orkestra` yedek yoluna düşüyor.
   - **Test kapsamı (`testler/`):** 129 birim ve uçtan uca akış testi bulunuyor.

2. **Gerçekten Windows / Claude Code / Anthropic'e bağlı olan (ve taslakta gizli tuzak barındıran) parçalar:**
   - **Onay mekanizması (`hooks/hooks.json` + `hooklar.py` + `gonderim.py`):** `onay_kaydet` güvenliği, Claude Code'un `PreToolUse` hook'unun `permissionDecision: "ask"` ile insan onay penceresi açıp tek kullanımlık `nonce` enjekte etmesine dayanıyor.
   - **Gmail gönderimi (`gmail.py` + `kurulum.py`):** Standart Gmail REST API değil, Google'ın MCP elicitation gerektiren `https://gmailmcp.googleapis.com/mcp/v1` uç noktası ve `keyring` (Windows Kimlik Bilgisi Yöneticisi) kullanılıyor.
   - **Planlı arama (`planlama.py`):** PowerShell `Register-ScheduledTask` ile arka planda `claude -p ... --strict-mcp-config` çalıştırıyor.
   - **Web ilan araştırması (`agents/ilan-arastirici.md`):** Claude Code'un yerleşik `WebSearch` ve `WebFetch` araçlarına dayanıyor; sunucu içinde bağımsız bir web arama motoru yok.
   - **Tek kullanıcı varsayımı (`sema.sql`, `profil.py`):** Tüm veritabanı ve klasör yapısı tek bir profil etrafında tasarlanmış.

---

## Kritik Mimari Uyarılar (User Review Required)

> [!CAUTION]
> **Tuzak 1 — "Hook güvenlik kurallarını MCP/backend içine taşıma" tek başına insan onayını korumaz:**
> `cv-orkestra`'da hook yalnızca doğrulama yapmıyor; Claude Code'un arayüzünde **LLM'in basamadığı bir insan onay penceresi** açıp `nonce` üretiyor. Claude Code olmadan herhangi bir ajan MCP sunucusuna bağlandığında, aynı ajan art arda `onay_kaydet` ve `eposta_gonder` çağırabilir — backend bunu insan onayı sanır.
> **Çözüm:** Gerçekten ajan-bağımsız insan onayı için onay **LLM'in erişemediği ayrı bir yüzeyden** (ör. yerel Web UI onay düğmesi veya terminal onayı) gelmeli — **ya da** V1'de canlı e-posta gönderimi hiç açılmayıp yalnızca hazır paket (`elle-gonderim`) üretilmelidir.

> [!WARNING]
> **Tuzak 2 — Tek V1'de hem MCP hem sıfırdan çok-ajanlı LLM çalışma zamanı + zamanlayıcı + Gmail + Docker TeX Live = aşırı kapsam:**
> Taslaktaki her maddeyi aynı anda V1'e koymak (9 alt ajan orkestratörü, provider-agnostic LLM yönlendirme, harici web arama sağlayıcısı, APScheduler worker, Google OAuth + `gmailmcp`, tam TeX Live 5 GB Docker imajı, Web UI) V1'i 2–3 haftalık uygulanabilir bir araçtan çok aylık bir ürün projesine dönüştürür.

> [!IMPORTANT]
> **Tuzak 3 — Yabancı uyruklu filtresi yalnızca ilan metnine bırakılamaz:**
> Türkiye/Ankara'daki birçok savunma sanayii, kamu iştiraki veya güvenlik soruşturmalı firma (ör. ASELSAN, TUSAŞ, ROKETSAN, HAVELSAN, STM vb.) her ilanda açıkça "T.C. vatandaşı" yazmasa bile fiilen yabancı uyruklu aday kabul etmez. Metin analizine ek olarak **düzenlenebilir firma/sektör kural listesi** şarttır.

---

## V1 Kapsam Değerlendirmesi: Kalsın / Çıksın / İyileştirilsin / Eklensin

### 1. Kesinlikle V1'de Kalsın (Çekirdek)

| Alan | Gerekçe ve V1 Kapsamı |
|---|---|
| **Docker + `DATA_DIR` (OS Bağımsızlığı)** | Tek `docker compose up` ile Windows/Linux/macOS uyumu; `CV_ORKESTRA_VERI` / `DATA_DIR` volume yönetimi; yerel makineye (host) paket kurulumu sıfır. |
| **Çekirdek SQLite Veri Modeli + Uydurma Engeli** | `cv-orkestra`'nın en değerli mühendislik mirası: profil doğrulaması, kanonik URL tekilleştirme, belge SHA-256 bütünlüğü ve `durum_gecmisi` izleme kaydı. |
| **Yabancı Uyruklu / Çalışma İzni Sınıflandırması** | `yabanci_uygunlugu: uygun \| kisitli \| belirsiz` + profil bazlı filtreleme veya düşük önceliklendirme. |
| **Üniversite Referansı ve Asistan Takip Akışı** | Yeni kanal (`universite_referansi`), yeni durumlar (`referans_bekleniyor`, `asistana_iletildi`, `gorusme`) ve asistana/danışmana götürülecek **PDF + Markdown/CSV özet tablo** çıktısı. |
| **Claude Code Bağımlılıklarının Sökülmesi** | `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}`, `hooks.json` ve PowerShell kodlarının çekirdekten tamamen ayrılması; standart MCP sunucusu + temiz Python çekirdek katmanı. |
| **Hazır Şablonlarla CV & Ön Yazı PDF Üretimi** | `cv-orkestra`'nın mevcut ATS-dostu `sade` ve `moderncv` şablonlarıyla minimal TeX Live imajında (~700 MB–1 GB) deterministik PDF derleme. |

### 2. V1'den Çıkarılsın veya V1.1'e Ertelensin (Sadeleştirme)

| Madde | Öneri | Neden? |
|---|---|---|
| **Arka Plan Planlı Arama (`APScheduler` / `cron`)** | **V1.1'e ertele** | Arka planda `ilan-arastirici` çalıştırmak bağımsız web arama API'si + otonom LLM işçisi gerektirir; ayrıca sık otomatik tarama LinkedIn/Indeed IP engelini tetikler. V1'de isteğe bağlı (on-demand) arama yeterli. |
| **Canlı Gmail Otomatik Gönderimi (`gmailmcp` + OAuth + `keyring`)** | **V1.1'e ertele** *(V1'de hazır e-posta paketi + ek klasörü üret)* | `cv-orkestra` standart Gmail API değil, MCP `elicitation` isteyen `gmailmcp` kullanıyor; Docker içinde tarayıcı OAuth + şifreli token + insan onay arayüzü yüksek karmaşıklık getirir. Türkiye staj aramalarının büyük kısmı zaten form/LinkedIn/üniversite referansı üzerinden yürüyor. V1.1'de standart Gmail REST API veya SMTP ile temiz biçimde eklenebilir. |
| **Özel Tasarımdan Şablon Uyarlama (`sablon-uyarlayici`)** | **V1.1'e ertele** | Kullanıcının rastgele `.tex`/PDF tasarımları tam TeX Live (~5 GB Docker imajı) ve karmaşık görsel yeniden çizim gerektirir. V1'de `sade` ve `moderncv` fazlasıyla yeterli. |
| **9 Ayrı Alt Ajan Yapısı** | **Sadeleştir (4–5 odak rol)** | 9 alt ajan Claude Code'un model/maliyet katmanlarına göre bölünmüş. V1'de **Profil/GitHub**, **İlan Keşfi**, **Uygunluk & Yabancı Kısıt Analizi**, **CV/Ön Yazı & Denetim** şeklinde sadeleştirilmeli. |

### 3. Taslaktaki Maddelere Önerilen İyileştirmeler

| Taslak Maddesi | İyileştirme Önerisi |
|---|---|
| **Yabancı Uyruklu Filtresi** | Tek başına LLM tahminine bırakma. **İki katmanlı** kur: (1) Deterministik Python kural/regex + **düzenlenebilir firma kara/beyaz listesi** (savunma sanayii, kamu, güvenlik soruşturması), (2) LLM bağlam teyidi. Ayrıca `yabanci_kanit` (ilandaki ilgili cümle veya firma kuralı) alanı sakla; kanıt yoksa `belirsiz` bırak. |
| **İlan Kaynağı Dayanıklılığı** | JobSpy zaten ayrı süreçte ve hatada çökertmiyor. Asıl eksik olan **toplu URL / toplu ilan metni yapıştırma** (tek seferde 10–20 ilan ekleme) ve **Ankara odaklı kariyer/teknokent firma listesi** (ODTÜ Teknokent, Bilkent Cyberpark, Hacettepe Teknokent vb.) takibi. |
| **Asistan Takip Akışı** | `referans_bekleniyor`, `asistana_iletildi`, `gorusme` durumlarına ek olarak kapanış/takip alanları ekle: `teklif`, `olumsuz`, `ilgili_asistan` (kime iletildi), `sonraki_takip_tarihi` ve `referans_notu`. |
| **TeX Live Docker İmajı** | `texlive-full` (~5 GB) yerine yalnızca `sade` + `moderncv` paketlerini içeren **minimal TeX Live** (~700 MB–1 GB) katmanı kullan (veya HTML→PDF / Typst alternatifini değerlendir). |

### 4. Taslakta Olmayan Ama V1'de Temeli Atılması Gerekenler

1. **Şema Düzeyinde Çoklu Profil Hazırlığı (`profile_id`):**
   - Taslakta çoklu profil "V1.1 (Opsiyonel)" olarak geçiyor. **UI/kimlik doğrulama V1.1'de kalabilir**, ancak SQLite şemasına ve klasör yapısına (`DATA_DIR/profiles/<profil_id>/`) **V1'in ilk gününden `profile_id` eklenmelidir**. Aksi hâlde 2. arkadaş/profil eklendiğinde tüm veritabanı ve sorgular baştan yazılır.
2. **İki Arayüzü Besleyen Tek Çekirdek Katman (`core/`):**
   - İş mantığı doğrudan MCP araçlarının içine gömülmemeli; `core/` Python servis katmanı yazılıp hem **MCP sunucusu** hem de **FastAPI Web API / Dashboard** bu katmanı çağırmalıdır.
3. **Ankara / Teknokent Firma & Kısıt Veritabanı (Seed YAML/JSON):**
   - Kullanıcı tarafından genişletilebilir, "bilinen savunma/T.C. şartlı firmalar" ve "öncelikli Ankara teknoloji firmaları" yapılandırma dosyası.

---

## Kritik Mimari Seçenek: V1 Nasıl Çalışsın?

Aşağıdaki üç mimari yaklaşım arasından birini seçmek V1'in süresini, maliyetini ve kullanım şeklini doğrudan belirler:

```mermaid
flowchart TD
    subgraph CORE["Çekirdek Katman (Docker · Python · SQLite · Minimal TeX Live)"]
        DB[("SQLite + profile_id<br/>İlan · Değerlendirme · Başvuru · Referans")]
        ENG["Deterministik Motor<br/>Dedup · Yabancı Kısıt Kuralı · CV/PDF · Asistan Raporu"]
    end

    subgraph OPT_A["Seçenek A: MCP-First + Hafif Web Paneli (Önerilen V1)"]
        MCP["Standart MCP Sunucusu<br/>(Antigravity · Codex · Claude · Cursor)"]
        WEB["Hafif Web Dashboard (FastAPI)<br/>Filtrele · Kanban · PDF Önizle · Asistan Çıktısı"]
    end

    subgraph OPT_B["Seçenek B: Bağımsız Web Uygulaması + LiteLLM"]
        LLM["Yerleşik LLM Orkestratörü (LiteLLM)<br/>OpenAI · Anthropic · Gemini · OpenRouter · Ollama"]
        SEARCH["Harici Web Arama Sağlayıcı<br/>(Firecrawl / Tavily / JobSpy)"]
    end

    MCP --> ENG
    WEB --> ENG
    LLM -. "V1.1'de eklenebilir" .-> ENG
    SEARCH -. "V1.1'de eklenebilir" .-> ENG
    ENG <--> DB
```

| Ölçüt | Seçenek A: MCP-First + Hafif Web Paneli *(Önerilen V1)* | Seçenek B: Tam Bağımsız Web App (LiteLLM + Web Arama) | Seçenek C: Aşamalı Hibrit *(V1 = A, V1.1 = B)* |
|---|---|---|---|
| **Ajan / IDE bağımsızlığı** | Tüm MCP istemcileriyle çalışır (Antigravity, Codex, Claude Code, Cursor) | Hiç IDE/ajan gerekmez; sadece tarayıcı | V1'de MCP + Web Paneli, V1.1'de tarayıcıdan tam bağımsız |
| **Model bağımsızlığı** | Bağlanan ajanın seçtiği modelle anında çalışır (ek API maliyeti yok) | `litellm` ile OpenAI/Anthropic/Gemini/Ollama (API anahtarı gerekir) | İkisini de destekler |
| **Web araması & PDF görsel denetimi** | Bağlı ajanın araçlarını (Firecrawl/WebSearch/Vision) kullanır | Harici arama API'si ve vision pipeline ayrıca yazılmalı | V1'de ajan aracı, V1.1'de yerleşik adaptör |
| **Teknik olmayan arkadaşın (ör. ortak kullanıcı) kullanımı** | Web panelinden takip/filtre/asistan çıktısı alabilir; AI adımı için ajan gerekir | Tarayıcıdan uçtan uca tek başına kullanabilir | V1'de Web'den ortak takip, V1.1'de tam otonom |
| **V1 geliştirme hızı ve riski** | **Yüksek hız / düşük risk** | **Düşük hız / yüksek karmaşıklık** | **En dengeli yol** |

---

## Karar Bekleyen Açık Sorular (Open Questions)

V1 kapsamını kilitleyip `staj_projesi` projesinin kalıcı talimatlarını (`CLAUDE.md` ve `context/` dosyaları) doğru şekilde yapılandırmam için şu 5 konuda tercihini belirtmen yeterli:

> [!IMPORTANT]
> **1. Çalışma mimarisi:** **Seçenek A/C** (V1: Standart MCP sunucusu + hafif yerel Web Dashboard; V1.1: yerleşik LiteLLM orkestratörü) mı, yoksa en baştan **Seçenek B** (hiç ajan/IDE gerektirmeyen, kendi `litellm` + harici web arama motoru olan bağımsız Web uygulaması) mı istiyorsun?
>
> **2. V1'den çıkarılması önerilen 3 özellik hakkında kararın:**
> - **Arka plan planlı arama (APScheduler/cron):** V1.1'e ertelensin mi?
> - **Canlı Gmail otomatik gönderimi:** V1'de yalnızca hazır e-posta metni + PDF paketi üretilsin, canlı gönderim V1.1'e mi ertelensin?
> - **Özel tasarımdan şablon çıkarma (`sablon-uyarlayici`):** V1'de hazır `sade` + `moderncv` şablonlarıyla yetinilip V1.1'e mi ertelensin?
>
> **3. Çoklu profil kapsamı:** V1'de şema ve klasör yapısını en baştan çoklu profile (`profile_id`) hazır yapıp, basit profil seçici (giriş/parola olmadan aynı yerel ortamda 2+ profil) ekleyelim mi?
>
> **4. CV PDF motoru tercihi:** `cv-orkestra`'nın mevcut LaTeX şablonlarını (`sade`, `moderncv`) minimal TeX Live Docker imajıyla (~700 MB–1 GB) aynen değerlendirelim mi, yoksa daha hafif bir motor (Typst / HTML→PDF) mı tercih edersin?
>
> **5. İlk kurulum ve `context/` dosyaları:** Bu kararlar netleştikten sonra `staj_projesi` içinde:
> - `CLAUDE.md` ("Projeye özel kalıcı talimatlar") + `context/proje-ozeti.md`, `context/hedefler.md`, `context/kurallar-ve-sinirlar.md`, `context/kararlar.md` dosyalarını güncelleyip,
> - `context/araclar-ve-eklentiler.md` evrensel araç envanterini işleyip ardından `arac-onerisi` becerisini çalıştırmamı onaylıyor musun? (Ve bu projeye eklenecek araç/kurallar yalnızca `staj_projesi`'ne özel mi olsun?)

---

## Onay Sonrası Önerilen Değişiklikler (Proposed Changes)

Kullanıcı yukarıdaki kararları netleştirdikten sonra iki aşamalı ilerlenecektir:

### Aşama 1: Proje Talimatları ve Hafıza Kurulumu (`staj_projesi`)
- #### [MODIFY] `CLAUDE.md`
  Yalnızca `## Projeye özel kalıcı talimatlar` bölümü kesinleşen V1 kapsamı, Docker/host kurulum yasağı, güvenlik/onay sınırı ve doğrulama kurallarına göre doldurulacak.
- #### [MODIFY] `context/proje-ozeti.md`, `context/hedefler.md`, `context/kurallar-ve-sinirlar.md`, `context/kararlar.md`
  Kesinleşen V1 kapsamı, ertelenen V1.1 maddeleri ve mimari kararlar kaydedilecek.
- #### [MODIFY] `context/araclar-ve-eklentiler.md`
  Aktif ajanla gelen evrensel Skill ve MCP bileşenleri kaydedilecek; ardından `arac-onerisi` becerisi çalıştırılıp onay alınmadan hiçbir kurulum yapılmayacak.

### Aşama 2: V1 Kod Uygulama Planı *(Aşama 1 ve mimari tercih kesinleşince detaylandırılacak)*
- `docker/` & `docker-compose.yml` (Python + `uv` + minimal TeX Live + `DATA_DIR` volume)
- `src/staj_orkestrator/` (`core/` şema + `profile_id`, ilan ingest/dedup, iki katmanlı yabancı kısıt sınıflandırıcı, üniversite referans + asistan PDF/CSV raporlayıcı, LaTeX CV derleyici, standart MCP sunucusu + hafif FastAPI Web Dashboard)
- `tests/` (SQLite bütünlük, yabancı kısıt kural/kanıt, referans akışı, PDF derleme testleri)

---

## Doğrulama Planı (Verification Plan)

### Aşama 1 Doğrulaması
- `staj_projesi/CLAUDE.md` içindeki evrensel bölümlerin bozulmadığı ve `AGENTS.md` / `.github/copilot-instructions.md` / beceri dosyalarının değiştirilmediği dosya karşılaştırmasıyla kontrol edilecek.
- `context/araclar-ve-eklentiler.md` tablosunun yalnızca aktif ajanın doğrulanmış evrensel bileşenlerini içerdiği teyit edilecek.

### Aşama 2 Doğrulaması *(Uygulama başladığında)*
- Docker konteyneri içinde `pytest` / `unittest` ile uçtan uca veritabanı, yabancı kısıt sınıflandırma, referans raporu ve LaTeX PDF derleme testleri çalıştırılacak (host makineye kurulum yapılmadan).
- Web paneli + MCP sunucusunun aynı `DATA_DIR` üzerinde çakışmadan (SQLite WAL) çalıştığı doğrulanacak.
