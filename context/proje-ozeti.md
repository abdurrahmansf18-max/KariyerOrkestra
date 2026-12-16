# Proje Özeti

Bu dosya projenin ne olduğunu, neden var olduğunu, kapsamını ve mevcut durumunu açıklar.

## Projenin adı

**KariyerOrkestra** (çekirdek kod tabanı: `bessar2004/cv-orkestra` üzerine kurulu V1 Staj Web Uygulaması)

## Kısa tanım

KariyerOrkestra, Türkiye genelinde (Ankara öncelikli) giriş seviyesi yazılım stajlarını araştıran, yabancı öğrenci ve çalışma izni koşullarını ilan metnindeki doğrudan kanıta göre sınıflandıran, üniversite/asistan takibi için seçili firma listesini CSV olarak dışa aktaran, onaylı aday profilinden ATS-dostu LaTeX CV PDF'i üreten ve yalnızca yazılı yetkili/doğrulanmış işveren panolarında tekil insan onayıyla başvuru gönderimine izin veren Docker tabanlı web uygulamasıdır.

## Ana amaç

Yazılım stajı arayan (özellikle Türkiye'de okuyan yabancı uyruklu veya giriş seviyesi) adayların:

- Türkiye'deki giriş seviyesi yazılım stajı ilanlarını tek panelde toplayıp tekilleştirmesini,
- İlanlardaki yabancı öğrenci / vatandaşlık kısıtlarını metin kanıtıyla şeffaf biçimde ayırmasını,
- Üniversite/asistan referans sürecine uygun seçili firma listesini güvenli CSV çıktısıyla üretmesini,
- Onaylı profil kayıtlarına sıkı sıkıya bağlı kalarak uydurmasız, ilana özel LaTeX CV PDF'leri hazırlamasını,
- Yapay zekâ ajanlarını (yerel abonelik CLI köprüsü, HTTP API veya çevrimdışı Markdown görevleri üzerinden) satıcı/IDE kilidi olmadan orkestre etmesini sağlamaktır.

## Kapsama dahil olanlar

- **V1 Web Paneli (`staj_web.py` + `web_sablonlari/`):** Python standart kütüphanesi (`ThreadingHTTPServer`) + Jinja2 şablonlarıyla hafif, yerel porta (`127.0.0.1:8765`) bağlı web arayüzü (`/` Stajlar, `/profil`, `/cv/<id>`, `/ajanlar`, `/health`).
- **Docker & Minimal TeX Live Dağıtımı (`Dockerfile`, `compose.yml`, `compose.ca.yml`):** Python 3.12 + `uv==0.13.9` (`uv.lock` kilidi) + minimal TeX Live (`latexmk`, `lmodern`, `texlive-fonts-recommended`, `texlive-lang-european`, `texlive-latex-extra`), salt-okunur konteyner dosya sistemi (`read_only: true`), non-root kullanıcı ve ayrı `CVO_DATA_DIR` veri birimi (`/veri`).
- **İlan Keşfi ve Filtreleme (`stajlar.py`, `staj_dizin.py`, `ilanlar.py`):**
  - Dreamwork Türkiye staj dizini (`dreamworkhq/Tech-Internships-2027/international/turkiye.md`) taraması,
  - Lever salt okunur pano API'sinden (`api.lever.co` / `api.eu.lever.co`) ilan çekme,
  - Elle ilan ekleme ve indirilen Markdown araştırma görevinden JSON dizi aktarımı,
  - Son başvuru tarihi (`YYYY-AA-GG`, Türkiye saati) kaydı, panel ve CSV gösterimi,
  - Türkiye ve giriş seviyesi yazılım stajı filtresi (uzman/kıdemli, 2+ yıl deneyim ve alan dışı başlıkların elenmesi),
  - Kanıtlı yabancı öğrenci koşul sınıflandırması (`acik`, `kisit`, `teyit`) ve `web_ilan_ajan_notu` tablosuyla ajan kanıt notu saklama.
- **Üniversite / Asistan Çıktısı:** Seçili firmalar için formül enjeksiyon korumalı CSV dışa aktarımı (`/liste.csv`).
- **Profil ve CV PDF Üretimi (`staj_cv.py`, `profil.py`, `belgeler.py`, `sablonlar/`):**
  - PDF, DOCX veya TXT CV yükleyip metin çıkarma ve profil taslağı oluşturma,
  - Taslak inceleme ve sürüm onaylama (yalnızca onaylı profil sürümünden CV üretimi, uydurma engeli),
  - Mevcut `sade` ve `moderncv` (eksik `fontawesome5` için `lmodern` yedekli) LaTeX şablonlarıyla ilana özel PDF derleme.
- **Esnek Ajan Bağlantısı (`staj_ajan.py`, `staj_ajan_yerel.py`, `staj_ajan_istemci.py`, `v1_rolleri/`):**
  - 5 odak V1 rol sözleşmesi (`ilan-arastirma.md`, `ilan-degerlendirme.md`, `orkestra.md`, `profil-cikar.md`, `profil-cv.md`),
  - Kullanıcı bilgisayarındaki resmî Codex ve Google Antigravity CLI aboneliklerini SSH + Unix socket (`ajan.sock`) üzerinden panele bağlayan `staj_ajan_istemci.py` yardımcısı (oturum, model/düşünme seviyesi seçimi ve kalan kota görünümü),
  - İsteğe bağlı OpenAI / Anthropic uyumlu HTTP uç desteği (`CVO_AGENT_*`),
  - Ajan bağlantısı olmadan veya Claude Code ile kullanım için indirilebilir Markdown görev + JSON aktarım akışı.
- **Yetkili Başvuru Gönderimi (`staj_gonderim.py`):** Yalnızca yazılı yetki ve doğrulanmış ilan listesi (`CVO_LEVER_APPLY_BOARD`, `CVO_LEVER_APPLY_KEY`, `CVO_LEVER_APPLY_POSTINGS`) tanımlı Lever panolarında tekil, paket SHA-256 + `onay_kodu` doğrulamalı insan onayıyla gönderim; belirsiz HTTP sonucunda yeniden gönderimin engellenmesi.

## Kapsam dışında kalanlar

- Arka planda otomatik/planlı web tarama (`APScheduler`, `cron`, Windows Görev Zamanlayıcı).
- Canlı Gmail otomatik gönderimi (`gmailmcp` + OAuth + `keyring`).
- Kullanıcının rastgele PDF/LaTeX tasarımından yeni şablon çıkarma (`sablon-uyarlayici` / 5 GB tam TeX Live).
- Onaysız, toplu veya yetkisiz işveren formlarına otomatik başvuru gönderimi.
- Türkiye dışı veya kıdemli/uzman seviye iş ilanları.
- Çok kullanıcılı kimlik doğrulama/oturum yönetimi (mevcut V1 tek veri klasörü / tek profil akışı üzerindedir).
- Claude Code için doğrudan yerel abonelik soket köprüsü (kullanım koşulları gereği yalnızca Markdown görev aktarımı).

## Mevcut durum

*Son doğrulama tarihi: 2026-12-16*

- **Bulut dağıtımı (çalışır durumda):** V1 web uygulaması `kariyerorkestra-cloud` sunucusunda Docker Compose (`kariyerorkestra-v1-web-1`, imaj `kariyerorkestra-v1-web:local`) üzerinde sağlıklı çalışmaktadır (`127.0.0.1:8765`, `/health` yanıtı `{"durum":"hazir"}`).
- **Uygulama kodu (V1 çekirdeği tamamlandı, geliştirmeye açık):** `/workspace/KariyerOrkestra/KariyerOrkestra` altında `staj_web.py`, `stajlar.py`, `staj_dizin.py`, `staj_cv.py`, `staj_gonderim.py`, `staj_ajan.py`, `staj_ajan_yerel.py`, `staj_ajan_istemci.py`, `v1_rolleri/` (5 rol), `web_sablonlari/` (5 şablon), `Dockerfile`, `compose.yml`, `compose.ca.yml`, `V1-WEB.md` ve `test_staj_web.py` geliştirilmiştir. Docker konteyneri içinde tam test paketi (`test_*.py`) **148 testin tamamıyla (19 V1 web + 129 çekirdek, 4 platforma bağlı atlanan, 0 hata)** geçmektedir.
- **Depo ve dal yapısı:** Yerel makinede `main` dalı yalnızca hafıza şablonunu (sparse-checkout), bulutta `work` dalı yalnızca `KariyerOrkestra/` uygulama kodunu (sparse-checkout) tutmaktadır. Buluttaki 29 dosyalık V1 çalışması (`364427f`, `origin/work`) ile yerel hafıza güncellemeleri `origin/main` dalında birleştirilmiştir. V1 öncesi plan değerlendirme belgeleri (`v1-plan-degerlendirme.md`, `v1-icin-okunmasi-gereken.md/.html`) tarihsel taslak olarak korunmaktadır.
- **Sıradaki aşama:** V1 web panelinin gerçek staj arama akışıyla uçtan uca doğrulanması ve V1.1 ihtiyaçlarının (çoklu profil, ek asistan takip alanları, firma kısıt listesi vb.) netleştirilmesi.

## Önemli konumlar

- **GitHub deposu:** `https://github.com/abdurrahmansf18-max/KariyerOrkestra.git`
- **Yerel çalışma alanı (hafıza şablonu — `main` dalı):** `/home/abdurrahman/Desktop/projects/Kariyer_orkestra` (`CLAUDE.md`, `AGENTS.md`, `context/`, `ciktilar/`, `.agents/`, `.claude/`)
- **Bulut çalışma alanı (uygulama kodu — `work` dalı):** `ssh kariyerorkestra-cloud` → `/workspace/KariyerOrkestra/KariyerOrkestra`
- **VS Code Remote SSH:** `code --new-window --remote ssh-remote+kariyerorkestra-cloud /workspace/KariyerOrkestra/KariyerOrkestra`
- **Web paneli ve SSH tüneli:** `http://127.0.0.1:8765/` (`ssh -N -L 8765:127.0.0.1:8765 kariyerorkestra-cloud`)
- **V1 kurulum ve işletim kılavuzu (bulutta):** `KariyerOrkestra/V1-WEB.md`
- **V1 uygulama modülleri (bulutta):** `KariyerOrkestra/cv-orkestra/sunucu/src/cv_orkestra/staj*.py`, `v1_rolleri/`, `web_sablonlari/`
- **Testler (bulutta):** `KariyerOrkestra/cv-orkestra/sunucu/testler/` (`test_staj_web.py`, `test_iskelet.py`, `test_akis.py`)
