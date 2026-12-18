# Proje Özeti

Bu dosya projenin ne olduğunu, neden var olduğunu, kapsamını ve mevcut durumunu açıklar.

## Projenin adı

**KariyerOrkestra** *(hedef mimari: Kariyer Ajansı — `sosyal-medya-ajans-otomasyonu` 4 katmanlı ajans modelinin CV, iş ve staj uyarlaması)*

## Kısa tanım

KariyerOrkestra, Türkiye genelinde (Ankara öncelikli) giriş seviyesi yazılım stajı ve iş ilanlarını araştıran, yabancı öğrenci/çalışma izni koşullarını kanıtıyla değerlendiren, onaylı aday profilinden uydurmasız ilana özel CV PDF'i ve başvuru metni hazırlayan, tüm çıktıları tek bir **Onay Kutusu**nda kullanıcı onayına sunan ve **Şef + uzman alt ajanlar + yaşayan hafıza** düzeniyle çalışan Docker tabanlı yapay zekâ kariyer ajansıdır.

## Ana amaç

Yazılım stajı ve giriş seviyesi iş arayan adayların:

- Tek bir yönetim panelinden **Şefle sohbet ederek** hedeflerini ve tercihlerini yönetmesini,
- Tek tuşla (veya zamanlamayla) ilan keşfi, uygunluk/yabancı koşul analizi, ilana özel CV PDF ve başvuru metni üretimini canlı izleyerek çalıştırmasını,
- Tüm çıktıları **Onay Kutusu**nda önizleyip onaylamasını, reddetmesini veya not bırakmasını (notların yaşayan hafızaya işlenmesini),
- Üniversite/asistan takibi için düzenli firma listesi (CSV/özet) ve tek tıkla başvuru durum takibi elde etmesini,
- Tek bir yapay zekâ sağlayıcısına kilitlenmeden kendi aboneliğini (**Codex, Google Antigravity veya Claude Code**) Docker içinde bağlayıp model, düşünme seviyesi, kota ve hesap geçişini yönetmesini sağlamaktır.

## Kapsama dahil olanlar (Onaylanan Hedef Mimari)

### 1. Modern Yönetim ve Onay Paneli
- **Arayüz mimarisi:** Mevcut basit sayfa-yenilemeli V1 arayüzü yerine, `sosyal-medya-ajans-otomasyonu` modelinde modern web paneli (Next.js + Tailwind CSS + TypeScript; temiz sol menü, canlı akış, yan yana PDF önizleme).
- **Çalıştır & Canlı İzleme:** Akışı tek düğmeyle başlatma, adım adım canlı ilerleme izleme ve gerektiğinde iptal etme.
- **Onay Kutusu:** Bulunan ilan, yabancı öğrenci uygunluk kanıtı, ilana özel CV PDF önizlemesi ve başvuru/e-posta metnini tek ekranda inceleyip **Onayla / Reddet / Not bırak** akışı.
- **Şefle Sohbet (Tek Akıllı Giriş Kapısı + Çoklu Dosya):** Kullanıcı CV/belge/notlarını (`PDF, DOCX, TXT, MD, JSON, CSV`, mesaj başı en fazla 5 dosya / 10 MB, toplam 25 MB) veya serbest mesajlarını yalnızca Şef’e verir; Şef boş `Profilim` ve `Arama tercihleri` alanlarını **taslak** olarak otomatik doldurur, önceden kayıtlı alanlarla çelişen değişikliklerde üzerine yazmadan **Onayla / Vazgeç** onayı ister; ayrıca boş bölümlere göre kullanıcıyı yönlendirir, durum sorar ve çalıştırma başlatır.
- **Başvuru Takip / Geçmiş & Analiz:** Hazır başvuru paketleri (CV PDF + başvuru metni + başvuru bağlantısı + üniversite listesi), durum takibi (başvurdum, asistana iletildi, görüşme, teklif, olumsuz) ve başvuru dönüş analizi.
- **Ajanlar & Ayarlar (Dinamik Çoklu Abonelik, Rol Bazlı Model ve Efor Önerileri):** Kullanıcının **Codex, Google Antigravity veya Claude Code** aboneliğini Docker konteyneri içinde bağlaması; her sağlayıcı hangi yetenekleri destekliyorsa (model listesi, düşünme seviyesi/efor, 5 saatlik/haftalık kalan kullanım kotası, hesap değiştirme) panelde yalnızca onların dinamik olarak gösterilmesi; ayrıca her uzman rolünün yanında kota–kalite dengesi için isteğe bağlı **model/efor önerisi** sunulması (son karar kullanıcının kendi aboneliğine bağlıdır).
- **Aday Profili ve Arama Tercihleri (Tamamı İsteğe Bağlı, `?` Açıklamalı):** Tek aday odaklı; `Profilim` ve `Arama tercihleri ve kurallarım` sekmelerindeki tüm kullanıcı öznitelikleri isteğe bağlıdır (hiçbir boş alan kaydetmeyi veya onaylamayı kilitlemez). Her kutunun yanında `?` açıklaması bulunur; `Profilim` sadeleştirilmiş 7 kartla (Kişisel, Eğitim, Deneyim, Projeler, Beceriler, Diller, Sertifikalar — dağınık İngilizce kutuları ve çift CV yükleme kutusu kaldırıldı) manuel düzenleme ve taslak onay ekranı olarak çalışır; `Arama tercihleri` sekmesi sadeleştirilmiş ölçütler, hariç tutma/CV ayarları ve ilan kaynaklarını toplar.

### 2. İki Parçalı Orkestra, `.md` Alt Ajanlar ve İki Katmanlı Hafıza
- **Parça A — Sabit Orkestra Motoru (sağlayıcıdan bağımsız):** İş sırası (kuyruk), adım adım yürütme, canlı olay akışı, iptal, sınırlı yeniden deneme ve önceki ajana geri gönderme + gerekçeli karar kaydı, Şefle Sohbet ve Yaşayan Hafıza yönetimi.
- **Parça B — Tak-Çıkar Sağlayıcı Katmanı (Docker içinde):** İlgili `.md` rol dosyasını ve girdiyi seçili sağlayıcıda (**Codex, Google Antigravity veya Claude Code**) çalıştırıp sonucu Orkestra Motoruna döndüren adaptör katmanı.
- **Model-bağımsız `.md` rol dosyaları:** Şef ve 5 uzman alt ajan (**Profil & GitHub Uzmanı**, **İlan Araştırıcı**, **Uygunluk & Koşul Denetçisi**, **CV & Başvuru Metni Yazarı**, **Başvuru Analizcisi**) salt `.md` rol tanımlarıyla her sağlayıcıda aynı kurallarla çalışır.
- **İki katmanlı hafıza:**
  - *Temel hafıza (`context/`):* Sistem kuralları, ajan rolleri, onay kuralları (depo içinde; ekip değiştirir, şef salt okur).
  - *Yaşayan hafıza (`veri/hafiza/`):* Adayın onaylı profili, şehir/alan tercihleri, onay/ret notları, elenen firma kuralları ve başvuru dersleri (depoya girmez; şef yönetir).

### 3. Sabit İş Akışları ve Zamanlama (`n8n`)
- Tekrarlı/sabit iş akışları (zamanlı günlük/haftalık ilan tarama, sıralı araç çağırma, onaya sunma, kayıt ve sağlık kontrolü) yapay zekâya boşa kota harcatmadan **n8n** üzerinden yürütülür.

### 4. Bağımsız Araçlar (Korunacak Değerli Çekirdek)
- **Uydurma engelli CV & Profil PDF motoru:** Onaylı profil sürümündeki kimliklerden `sade` / `moderncv` minimal TeX Live ile deterministik PDF derleme.
- **İlan toplama ve tekilleştirme:** Türkiye + giriş seviyesi yazılım stajı/iş filtresi, son başvuru tarihi ve kopya ilan engelleme.
- **Kanıtlı yabancı öğrenci / uygunluk sınıflandırması:** İlan metnindeki doğrudan alıntı kanıtına göre `acik` / `kisit` / `teyit` ayrımı (+ geliştirilebilir bilinen savunma/kamu firma listesi).
- **Üniversite / asistan listesi:** Formül enjeksiyon korumalı CSV / özet çıktı.

## Kapsam dışında kalanlar ve kaldırılacak mevcut yükler

- **Kaldırılacak eski miras (`bessar2004/cv-orkestra` artıkları):** Kullanılmayan 9 eski alt ajan, eski slash komutları, Windows PowerShell zamanlayıcı, Windows `keyring` + `gmailmcp` parçaları ve özel tasarımdan şablon uyarlama (`sablon-uyarlayici`).
- **Kaldırılacak yarı manuel akışlar:** "Markdown görev indir → başka yerde çalıştır → JSON geri yapıştır" akışı ve kullanıcı bilgisayarına ayrıca kurulan yerel köprü scripti bağımlılığı.
- **Kaldırılacak dar başvuru gönderimi:** Yalnızca yazılı izinli tek şirket panosu tipine (Lever) özel otomatik form gönderim kodu.
- **Kapsam dışı:** Onaysız/otomatik toplu başvuru gönderimi, yetkisiz kazıma veya erişim sınırlarını aşma, host işletim sistemine doğrudan paket kurulumu.

## Mevcut durum

*Son güncelleme: 2026-12-17*

- **Çalışan V1 tabanı (bulutta canlı ve `main` dalında arşivlenmiş):** Buluttaki (`kariyerorkestra-cloud`) ilk V1 web paneli Docker Compose üzerinde çalışmaya devam ediyor (`127.0.0.1:8765`, `/health -> {"durum":"hazir"}`, `origin/main` `cbf3fc3`).
- **Yeni V2 Kariyer Ajansı (yerel Docker'a taşındı ve sertleştirildi — 2026-12-17):** `feat/kariyer-ajansi-v2` dalı yerel çalışma alanındaki `KariyerOrkestra/` altına çekildi ve mevcut `sosyal-medya-ajans-otomasyonu` konteynerleriyle (`3000`/`5678`) çakışmadan **6 konteynerle** ayağa kaldırıldı (`kariyer-ajansi-v2-panel-1` `127.0.0.1:3010`, `kariyer-ajansi-v2-n8n-1` `127.0.0.1:5688`, `kariyer-ajansi-v2-tunel-1` Cloudflare Tunnel, `orkestrator`, `cv-profil`, `ilan-servisi`).
- **Gerçek sağlayıcılar & güvenlik yükseltmeleri (2026-12-17):**
  - `Test` (`sahte`) sağlayıcısı arayüz ve normal çalışma zamanından tamamen kaldırıldı; yalnızca **OpenAI Codex**, **Google Antigravity (`1.5.32`, `compose.agy.yml` + `--no-browser` giriş + hesap değişiminde otomatik çıkış)** ve **Claude Code** sunuluyor.
  - Panel önüne **şifreli yönetici girişi** (`/giris`, HMAC-SHA256 `HttpOnly` oturum çerezi, hatalı deneme hız sınırı, çift katmanlı API/middleware koruması ve mobil iyileştirmeler) eklendi.
  - Telefondan güvenli dış erişim için izole **`cloudflare/cloudflared`** konteyneri (`tunel/compose.yml` Quick Tunnel + isteğe bağlı `tunel/compose.token.yml` kalıcı domain) kuruldu; tünel yalnızca şifre korumalı `panel:3000` servisine bağlanır (`n8n` ve iç servisler dışarıya kapalıdır).
  - İlan kaynakları **Dreamwork TR** ve **Lever** yanında resmî salt okunur **Greenhouse**, **Ashby**, **Workable**, isteğe bağlı **Remotive** (uzaktan yazılım staj/junior), hesapsız **LinkedIn & Indeed açık araması (`python-jobspy`)** ve yedek **Apify** (LinkedIn / Kariyer.net — `.env` içinde `APIFY_TOKEN` girilince devreye girer) bağlayıcılarıyla genişletildi.
  - **Kullanıcı deneyimi, Şef yönetimi ve tema yenilemesi (2026-12-17):** Açılır-kapanır sol yan panel (masaüstünde ikon şeridi, mobilde çekmece + `localStorage` hafızası); `Profilim` ve `Arama tercihleri` tüm alanları isteğe bağlı + `?` ipuçları + sadeleştirilmiş sekmeler; Şef’e tek giriş kapısı olarak çoklu dosya yükleme (`PDF, DOCX, TXT, MD, JSON, CSV`, maks. 5 dosya / 10 MB / toplam 25 MB), boş alanları taslağa otomatik doldurma ve kayıtlı bilgi çakışmasında **Onayla / Vazgeç** onayı; `Ajanlar ve ayarlar` ekranında rol bazlı model/efor önerileri; tek sabit marka rengiyle (`#118a74`) **Koyu ve Aydınlık mod** desteği uygulandı.
  - **Ajan kalitesi, ilana özel + Genel CV, 1 sayfa denetimi ve yaşayan hafıza yükseltmesi (2026-12-17):** Şef + 5 uzman alt ajanın (`.md`) ve `ajans/context/` kurallarının tamamı kapsamlı ve model-bağımsız olarak güçlendirildi; `cv-basvuru-yazari` sabit kalıp yerine onaylı profil kimliklerine dayalı ilana özel `ozet`, uyarlanmış `maddeler` ve gerçek `basvuru_metni` üretir; `cv-profil` `pymupdf` ile 1 sayfa taşma denetimi yapar (taşarsa tek tur otomatik kısaltma geri gönderimi); `Profilim` ekranına ilansız tek tıkla **Genel CV (PDF)** indirme (`GET /api/profil/cv`) ve `Onay kutusu` ekranına **Notla revize et** (`paket-revize`) eklendi; yaşayan hafıza (`aday-tercihleri`, `elenen-firmalar`, `basvuru-dersleri`) reddetme/revizyon notlarını kaydedip İlan Araştırıcı, Uygunluk Denetçisi, CV Yazarı ve Analizciye aktif olarak besler (`ilan-servisi` 9/9, `cv-profil` 7/7, `orkestrator` 7/7 = 23 birim testi + 13 şema + canlı panel duman testi geçti).
  - **Dinamik Şef orkestrasyonu, profil fotoğrafı ve canlı test düzeltmeleri (2026-12-18):** Gerçek Codex (`gpt-6.3-astra`) canlı denemesinde yakalanan 4 eksiklik giderildi ve isteğe bağlı profil fotoğrafı eklendi: (1) Şef artık GitHub depolarını + ilk 8 özgün deponun README özetlerini otomatik tarayıp `Projeler` ve `Beceriler` taslağına işler (`LIVE_GITHUB_OK`: 17 depo, 5 README); (2) `C / C++ / C# / .NET` beceri normalizasyon çakışması giderildi; (3) Şef sohbette düz metin CV yerine gerçek LaTeX PDF derleyip indirme/önizleme kartıyla (`GET /api/profil/cv/<imza>`) sunar (`LIVE_REAL_PDF_OK`); (4) Şef dinamik `eylemler` (`github_tara`, `genel_cv`, `ilan_kesfi`, `analiz`) ile orkestrayı yönetir ve taslak güncellendiğinde sohbet içinde tek tık **"Taslağı onayla, CV hazırla ve ilan ara"** (`POST /sohbetler/{id}/devam`) akışını açar; (5) `Profilim` ve `Şefle sohbet` üzerinden `JPG/PNG/WebP` profil fotoğrafı yüklenebilir ve `fotograf_goster` ayarıyla `sade`/`moderncv` PDF'lerinde açılıp kapatılabilir (`cv-profil` 8/8, `ilan-servisi` 9/9, `orkestrator` 7/7 = 24 birim testi + `LIVE_PHOTO_CV_SMOKE_OK` + `LIVE_JOBSPY_OK` geçti).
  - Güncel V2 mimarisi için etkileşimli 3B görsel `ciktilar/sistem-mimarisi-3d-2026-12-17.html` üretildi.
- **Bulut geliştirme ortamı (`kariyerorkestra-cloud`):** 5 CPU, 30 GB boş RAM, 21 GB boş disk (%66 dolu — güvenli önbellek temizliği sonrası), Docker 29.9.2 ve Compose v2.40.3. Dolu sistem portlarına (`8000`, `8001`, `8080`, `8081`, `8082`, `8085`) bağlanılmadı; yalnızca `127.0.0.1:3000` (V2 panel), `127.0.0.1:5678` (V2 n8n) ve `127.0.0.1:8765` (V1) yerel portları açık.
- **Faz 0 geçti** (2026-12-16, `f2bbb3f`, push doğrulandı): `sozlesme/` içinde 13 Draft 2020-12 şeması, sentetik örnekler, Dockerfile, README ve doğrulayıcı var (`13 şema, 13 dosya, 16 kayıt geçerli`).
- **Faz 1 geçti** (2026-12-16, `7611447` ve `587c0f5`, push doğrulandı): `araclar/cv-profil` (5 birim testi OK) ve `araclar/ilan-servisi` (7 birim testi OK) izole servislere ayrıldı; eski web/MCP/Lever gönderim/masaüstü bağımlılıkları V2 dalından çıkarıldı.
- **Faz 2 geçti** (2026-12-16, `c69c452`, push doğrulandı): `ajans/` (Şef + 5 `.md` rol + iki katmanlı hafıza şablonu) ve `orkestrator/` (sabit motor + `codex`, `claude`, `agy`, `sahte` sağlayıcı adaptörleri, 5 birim testi + `tests/kabul.py` OK). Not: Bulut ağ politikasında Google yükleyicisi HTTP 403 verdiği için `agy` ikilisi imaja kurulamadı; sözleşmesi test edildi ve isteğe bağlı `orkestrator/compose.agy.yml` hazırlandı.
- **Faz 3 geçti** (2026-12-16, `ae33a4f`, push doğrulandı): `n8n` (`2.50.14`, `127.0.0.1:5678`) kuruldu; `n8n/akis.sh ice-aktar` ile 5 sabit akış aktarıldı, 4 akış etkin (`ilan-kesfi`, `paket-hazirlama`, `saglik-kontrolu`, `akis-hatasi`), `zamanlama` varsayılan kapalı.
- **Faz 4 geçti** (2026-12-16, `bf3317d`, push doğrulandı): `panel/` (Next.js + Tailwind + TypeScript) içinde JSON'suz kartlarla Aday Profili + onay, Arama Tercihleri ve dinamik Ajanlar/Ayarlar kuruldu; Chromium (`panel/tests/form.sh`) testi geçti.
- **Faz 5 geçti** (2026-12-16, `28e5b63`, push doğrulandı): Panelin tüm 9 rotası, SSE canlı izleme, PDF önizlemeli Onay Kutusu, Şefle Sohbet, Başvuru Takip + formül korumalı CSV ve Analiz ekranları Chromium (`panel/tests/akis.mjs`) ve şema doğrulamasıyla geçti.
- **Faz 6 tam yığın kurulumu ve doğrulaması geçti** (2026-12-16 / 2026-12-17, `bc89c08`, push doğrulandı): Kök `docker-compose.yml`, `compose.ca.yml`, `.env.example` ve `README.md` tamamlandı. Canlı V2 yığınında `sozlesme/dogrula.py` (13 şema, 16 kayıt), 17 servis birim testi (`ilan-servisi` 7, `cv-profil` 5, `orkestrator` 5), 4 etkin `n8n` akışı, `http://127.0.0.1:3000` (HTTP 200) ve `http://127.0.0.1:5678/healthz` (HTTP 200) doğrulandı.
- **Kalan kullanıcı adımları (uygulama kodu tamam):** (1) Panelde (`http://127.0.0.1:3000/ayarlar`) kullanıcının kendi gerçek **Codex** veya **Claude Code** abonelik oturumunu bağlayıp 1 gerçek duman testi yapması (ve isterse `AGY_BINARY` ile `compose.agy.yml` üzerinden `agy` bağlaması), (2) panel görsel incelemesinden sonra kullanıcı onayıyla `feat/kariyer-ajansi-v2` dalının `main`'e birleştirilmesi.

## Önemli konumlar

- **GitHub deposu:** `https://github.com/abdurrahmansf18-max/KariyerOrkestra.git` (`main` + `feat/kariyer-ajansi-v2`)
- **Referans mimari deposu:** `https://github.com/abdurrahmansf18-max/sosyal-medya-ajans-otomasyonu`
- **Yerel çalışma alanı (`main` + `feat/kariyer-ajansi-v2`):** `/home/abdurrahman/Desktop/projects/Kariyer_orkestra` (`CLAUDE.md`, `AGENTS.md`, `context/`, `ciktilar/`, `.agents/`, `.claude/`, ve V2 uygulama kodu `KariyerOrkestra/`)
- **Yerel V2 Panel ve n8n adresleri:** Panel `http://127.0.0.1:3010` *(şifreli giriş: `/giris`)* · n8n `http://127.0.0.1:5688` · Cloudflare Tunnel konteyneri `kariyer-ajansi-v2-tunel-1`
- **Güncel 3B Sistem Mimarisi:** `ciktilar/sistem-mimarisi-3d-2026-12-17.html`
- **Bulut çalışma alanı (arşiv/önceki ortam):** `ssh kariyerorkestra-cloud` → `/workspace/KariyerOrkestra/KariyerOrkestra`
- **Eski canlı V1 web paneli ve tüneli:** `http://127.0.0.1:8765/` (`ssh -N -L 8765:127.0.0.1:8765 kariyerorkestra-cloud`)
