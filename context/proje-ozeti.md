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
- **Şefle Sohbet:** Tercih belirtme ("Ankara dışını ele", "şu projeyi öne çıkar"), durum sorma ve çalıştırma isteme; kalıcı tercihlerin yaşayan hafızaya işlenmesi.
- **Başvuru Takip / Geçmiş & Analiz:** Hazır başvuru paketleri (CV PDF + başvuru metni + başvuru bağlantısı + üniversite listesi), durum takibi (başvurdum, asistana iletildi, görüşme, teklif, olumsuz) ve başvuru dönüş analizi.
- **Ajanlar & Ayarlar (Dinamik Çoklu Abonelik ve Rol Bazlı Model Yönetimi):** Kullanıcının **Codex, Google Antigravity veya Claude Code** aboneliğini Docker konteyneri içinde bağlaması; her sağlayıcı hangi yetenekleri destekliyorsa (model listesi, düşünme seviyesi/efor, 5 saatlik/haftalık kalan kullanım kotası, hesap değiştirme) panelde yalnızca onların dinamik olarak gösterilmesi; ayrıca kullanıcının varsayılan model yanında isterse her alt ajan rolüne esnek biçimde ayrı model/efor atayabilmesi.
- **Aday Profili ve Arama Tercihleri (JSON'suz Kurulum ve Düzenleme):** Tek aday odaklı; CV yükleme + GitHub bağlantısıyla otomatik profil taslağı çıkarma, ardından tüm bölümleri (kişisel/bağlantılar, eğitim, deneyim, projeler, beceriler, diller, sertifikalar) normal kart/form ekranıyla istediği zaman düzenleyip onaylama; ek olarak vatandaşlık/çalışma izni, staj/iş türü ve dönem, şehir/uzaktan tercihi, hedef roller, hariç tutulacak firmalar ve CV dili/şablonu gibi arama tercihlerinin ayrı ve net bir ekrandan (veya Şefle sohbetle) yönetilmesi.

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

*Son güncelleme: 2026-12-16*

- **Çalışan V1 tabanı (bulutta canlı ve `main` dalında arşivlenmiş):** Buluttaki (`kariyerorkestra-cloud`) ilk V1 web paneli Docker Compose üzerinde çalışıyor (`127.0.0.1:8765`, `/health -> {"durum":"hazir"}`, 148 test geçti) ve yerel hafıza güncellemeleriyle birlikte `origin/main` (`cbf3fc3`) dalında birleştirildi.
- **Yeni yön kararı ve yol haritası hazır (uygulamaya henüz başlanmadı):** Mevcut V1'deki gereksiz/karmaşık parçaların temizlenip projenin `sosyal-medya-ajans-otomasyonu` modelindeki **4 katmanlı Kariyer Ajansı** yapısına dönüştürülmesi onaylandı. Başka bir kodlama ajanına (Codex) doğrudan devredilebilecek 6 fazlı tam uygulama planı ve bulut ortamı denetimi `context/kariyer-ajansi-yol-haritasi.md` dosyasına işlendi.
- **Bulut geliştirme ortamı uygunluğu (`kariyerorkestra-cloud`):** 5 CPU, 30 GB boş RAM, 49 GB boş disk (%19 dolu — ön temizlikle 28 GB açıldı), Docker 29.9.2 ve Compose v2.40.3 ile hedef mimariye hazırdır; dolu host portları (`8000`, `8001`, `8080`, `8081`, `8082`, `8085` kesinlikle kullanılmamalı) ve headless bulut giriş akışı kısıtlarına uyulmalıdır. Bulut çalışma alanı `feat/kariyer-ajansi-v2` dalında, `context/` görünür ve ölü Claude eklenti klasörleri temizlenmiş hâlde doğrudan geliştirme başlangıcına hazırdır.
- **Sıradaki aşama:** Hazırlanan yol haritasını (`context/kariyer-ajansi-yol-haritasi.md`) kodlama ajanına (Codex) verip Faz 0'dan itibaren aşamalı geçişi başlatmak.

## Önemli konumlar

- **GitHub deposu:** `https://github.com/abdurrahmansf18-max/KariyerOrkestra.git` (`main` dalı)
- **Referans mimari deposu:** `https://github.com/abdurrahmansf18-max/sosyal-medya-ajans-otomasyonu`
- **Yerel çalışma alanı (hafıza şablonu — `main` dalı):** `/home/abdurrahman/Desktop/projects/Kariyer_orkestra` (`CLAUDE.md`, `AGENTS.md`, `context/`, `ciktilar/`, `.agents/`, `.claude/`)
- **Bulut çalışma alanı (mevcut V1 kodu):** `ssh kariyerorkestra-cloud` → `/workspace/KariyerOrkestra/KariyerOrkestra`
- **VS Code Remote SSH:** `code --new-window --remote ssh-remote+kariyerorkestra-cloud /workspace/KariyerOrkestra/KariyerOrkestra`
- **Mevcut V1 web paneli ve tünel:** `http://127.0.0.1:8765/` (`ssh -N -L 8765:127.0.0.1:8765 kariyerorkestra-cloud`)
