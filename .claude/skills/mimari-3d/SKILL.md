---
name: mimari-3d
description: Herhangi bir yazılım, web, mikroservis veya yapay zekâ/ajan projesinin gerçek mimarisini analiz ederek sıfır dış bağımlılıklı, çevrimdışı çalışan, etkileşimli tek dosya 3B Sistem Evreni HTML görseli oluşturur veya günceller. Kullanıcı “3B mimari oluştur”, “mimariyi görselleştir”, “sistem mimarisi HTML’i hazırla” veya “bu projenin mimarisini 3B göster” dediğinde kullan.
---

# 3B Sistem Mimarisi Görselleştirici (`mimari-3d`)

Bu beceri, incelediğin herhangi bir projenin **gerçek kod tabanına ve belgelerine** dayanarak tek dosyalık, harici kütüphane gerektirmeyen, tarayıcıda doğrudan (`file://`) açılabilen etkileşimli bir **3B Sistem Evreni HTML** belgesi üretir.

## Tetiklenme koşulları

1. Kullanıcı projenin mimarisini 3B HTML olarak görmek, sunmak veya güncellemek istediğinde (ör. “3B mimari oluştur”, “bu projenin mimarisini görselleştir”, “sistem mimarisi HTML’i çıkar”, “mimariyi güncelle”).
2. Mevcut bir `sistem-mimarisi-3d-*.html` dosyasının yeni eklenen servisler, ajanlar, ekranlar veya akışlarla senkronize edilmesi istendiğinde.

## Ortak ilkeler

- **Sıfır uydurma, gerçek kod tabanı esası:** Dosyada gösterilen her bileşen, port, akış, veritabanı, ajan, kuyruk ve dış servis yalnızca proje dosyalarından gerçekten doğrulanan yapılardır. Emin olunmayan bir bağlantı veya bileşeni tahminle ekleme.
- **Sıfır gizli bilgi ve kişisel veri:** API anahtarı, token, parola, `.env` değerleri, telefon numarası veya özel kişisel veriler HTML çıktısına asla yazılmaz.
- **Sıfır dış bağımlılık (tamamen çevrimdışı):** Harici CDN, npm paketi, Three.js bağlantısı veya dış font indirmesi kullanma. Tüm tasarım, 3B CSS sahnesi, Canvas animasyonları ve etkileşim tek bir öz-yeterli `.html` dosyasında çalışmalıdır.
- **Sunum ve anlatım odaklı sadelik (iki katmanlı bilgi):**
  - Tıklanan her bileşenin ana kartında yalnızca **sade, herkesin anlayacağı 1–2 cümlelik özet** (`ne`), 2–3 anahtar bilgi (`d`) ve varsa tıklanabilir **İçindekiler** (`ic`) çipleri gösterilir.
  - Port, dosya yolu, teknoloji yığını, CLI komutu veya şema adı gibi **teknik ayrıntılar** her zaman kapalı `<details class="detay"><summary>Teknik ayrıntı</summary>...</details>` içine saklanır.
  - Renk ve çizgi rehberi de yan panelin en altında kapalı `<details class="lejant-kutu">` içinde tutulur.
- **Doğru anlatım sırası:** Üstteki sabit sekme çubuğu (`nav#sekmeler`), birine sistemi baştan sona anlatırken izlenecek doğal hikâye sırasına göre dizilir: `Tüm evren` → ana sistem katmanları (merkezden kenara / girişten çıktıya) → `Etkileşim akışı` → `Nasıl kuruldu?` → `Durum / Yol haritası`.

## Çalışma adımları

### 1. Projeyi keşfet ve gerçek mimariyi çıkar

Kod tabanını ve varsa proje hafızasını hızlı ama eksiksiz tara:
- Varsa `CLAUDE.md`, `README.md`, `context/README.md`, `context/sistem-mimarisi.md`, `context/proje-ozeti.md` dosyalarını oku.
- Uygulama kökünde şu yapıları incele: `docker-compose.yml` / `compose*.yml`, `Dockerfile`, `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, klasör ağacı (frontend, backend/API, worker/kuyruk, veritabanı/önbellek, yapay zekâ ajanları, otomasyon akışları, harici API entegrasyonları).
- Şu 4 envanteri çıkar:
  1. **Sınır:** Sistemin çekirdek/yerel/kendi barındırdığı parçaları neler; dış internet/üçüncü parti servisleri neler?
  2. **Bölgeler (3–6 bölge):** Projenin doğal katmanlarına göre mantıklı bölgeler belirle (ör. *Arayüz*, *Çekirdek / API / Orkestrasyon*, *Ajanlar / Yapay Zekâ*, *Otomasyon / Kuyruk*, *Veri / Depolama*, *Servisler / Araçlar* + her zaman bir **Etkileşim Akışı** rampası bölgesi).
  3. **Bileşenler ve bağlantılar:** Her bölgenin içindeki somut parçalar, aralarındaki yerel köprüler ve dış servis bağlantıları.
  4. **Canlı etkileşim akışları (2–5 senaryo):** Projenin en önemli uçtan uca akışları (ör. kullanıcı isteği, veri/içerik üretimi, kimlik doğrulama, yayınlama, arka plan işi/analiz).

### 2. Mekânsal düzeni ve renk sistemini tasarla

Projeye göre 3B evren yerleşimini (`W = 3400`, `H = 2800`, `MERKEZ = [1700, 1400]`) planla:
- **Büyük sınır halkası (`sinir`, `R = 1330`, `z = -130`):** İçinde projenin kendi bileşenleri (yerel makine / sunucu / küme), dışında ise dış servisler (**gezegenler** `.gezegen`, 3B küre görünümünde, `uzak` kesikli çizgilerle bağlı).
- **Bölge diskleri (`bolge()`):**
  - En merkezi katmanı `[1700, 1400, z: 0]` noktasına yerleştir.
  - Diğer 3–5 bölgeyi merkez etrafında çakışmayacak biçimde farklı `z` yüksekliklerinde (`z: -60` ile `+140` arası) konumlandır; her bölgeye yarıçap (`r: 190–340`), çift ters yönde dönen kesikli yörünge halkası (`.yorunge` ve `.yorunge.ters`) ve ayrı bir tema rengi ata.
  - GPU, veritabanı veya güvenlik gibi özel alt kümeleri `slab: true` platform plakası üzerinde grupla; projede bilinçli olarak bulunmayan/kapalı bırakılan parçaları (gerekiyorsa) `ghost: true` yarı saydam kesikli kutuyla göster.
- **Renk değişkenleri (`:root`):** Koyu uzay zemini (`#03040c`), radyal nebula parıltıları, okunaklı koyu lacivert cam paneller (`#0d1330`, `#10183d`, çizgi `#26305e`, metin `#e8ebf8`, soluk `#9aa3c7`) ve bölge başına yüksek kontrastlı vurgu renkleri (`#3b82f6`, `#8b5cf6`, `#f59e0b`, `#14b8a6`, `#10b981`, `#e11d48`, `#0ea5e9`, `#cbd5e1`).
- **Kamera ön-ayarları (`KAM`):** `hepsi` (tüm evreni kadrajlayan `zoom: 0.27`, `rx: 50`, `rz: -22`) ve her bölge için yakınlaştırılmış (`zoom: 0.50–0.82`) odak koordinatları (`{fx, fy, fz, zoom, rx, rz, lift}`).

### 3. Tek dosya 3B HTML motorunu üret

Tek bir `.html` dosyasında şu zorunlu parçaların tamamını eksiksiz ve temiz biçimde kodla:

1. **Üst çubuk (`<header>`):**
   - Proje başlığı + tek satır alt bilgi (bölge sayısı, tarih, dal/sürüm bilgisi).
   - Anlatım sırasına göre dizilmiş sekme düğmeleri (`<nav id="sekmeler">`).
   - Yan paneli açıp kapatan düğme (`#panelBtn`: `Paneli gizle ▸` / `◂ Bilgi paneli`).
2. **Ana düzen (`<main id="ana">`):**
   - `grid-template-columns: 1fr 370px`; `main.panel-kapali` sınıfı eklendiğinde `1fr 0px` olur ve `<aside>` gizlenir.
   - Mobil/dar ekran uyumu (`@media (max-width:1000px)`): üstte `62vh` 3B sahne, altta bilgi paneli.
3. **3B sahne (`#viewport`):**
   - `perspective: 2600px; perspective-origin: 50% 42%;`
   - `<canvas id="yildizlar">` — kamerayla paralaks yapan 2B yıldız arka planı.
   - `<div id="world">` — `transform-style: preserve-3d`, CSS değişkenleriyle (`--rx`, `--rz`, `--zoom`, `--lift`, `--tx`, `--ty`, `--tz`) kontrol edilen 3B dünya ve 3B uzay tozu (`.toz`).
   - `<canvas id="iz">` — etkileşim akışı oynatılırken gerçek 3B bileşenler arasında parabolik yay çizerek uçan ışıklı kuyruklu yıldız izi.
   - `<div id="labels">` — 3B bağlantı noktalarının (`getBoundingClientRect()`) ekran koordinatına izdüşürülen, her zaman okunaklı etiketler ve gezegen küreleri.
   - `<div id="hizliKart">` — **yan panel kapalıyken** herhangi bir kutuya/gezegene tıklandığında sağ üstte beliren cam efektli özet kart (`Yan paneli aç` + `×` kapat düğmeli).
   - Alt sol ipucu şeridi (`.hint`: `Sürükle: döndür · Shift+sürükle: kaydır · Tekerlek: yakınlaştır · Tıkla: özet bilgi`) ve alt sağ araçlar (`.araclar`: `Döndür` otomatik tur + `Görünümü sıfırla`).
4. **3B yapı taşları (JS yardımcıları):**
   - `box(o)`: 5 yüzlü (`top`, `fr`, `bk`, `lf`, `rt`) CSS 3B prizma; `slab`, `disc`, `ghost`, `yildiz` kipleri; tıklama (`tikla(id)`) ve üzerine gelme (`vurgula(id, on)`) olayları; `pos[id] = [x + w/2, y + h/2, z + d]` kayıtları.
   - `bolge(o)`: dairesel bölge diski + 2 dönen kesikli yörünge halkası + `lvl: 1` bölge etiketi.
   - `gezegen(o)`: yerel sınır dışındaki dış servis küresi + halkası + etiketi.
   - `line(x1, y1, x2, y2, z, cls)` ve `line3d(p, q, cls)`: hareketli kesikli akış çizgileri (`akX` / `akK` / `akU`), 3B çizgilerde her açıdan görünürlük için `0°` ve `90°` çapraz iki düzlem.
   - `wEtiket(...)`: sınır ve köprü etiketleri.
5. **Veri modelleri (`BILGI`, `IZLER`, `SEKMELER`):**
   - `BILGI[id]`: `{ t, tur, c, ne, d: [[anahtar, değer]], ic?: [...altIdler], tek?: [[anahtar, değer]], oyna?: akisAnahtari }`.
   - `IZLER[key]`: `{ ad, adim: [[bilesenId, aciklamaMetni], ...] }` — her `bilesenId` mutlaka `pos` ve `BILGI` içinde tanımlı olmalıdır.
   - `SEKMELER`: her sekme için `{ key, ad, odak, kam?, yan: () => html }` — tıklanabilir `ogeListesi(...)` özet listesi, `OYNAT` akış düğmeleri ve kapalı `LEJANT` ile.
6. **Etiket yoğunluğu kontrolü (LOD — `gorunur(o)`):**
   - `Tüm evren` görünümünde (`odak === 'hepsi'`) yalnızca `lvl === 1` bölge, sınır ve gezegen etiketleri görünür (ekran asla etiket kalabalığına boğulmaz).
   - Bir bölgeye odaklanınca o bölgenin iç etiketleri (`reg === odak`) ve köprü etiketleri (`lvl === 2`) görünür.
   - Akış animasyonu oynarken (`odak === 'oyun'`) yalnızca o an aktif adımın (`o.id === secili`) etiketi öne çıkar.
7. **Etkileşim ve döngü (`requestAnimationFrame`):**
   - Sürükle: `rx` (`12°–85°`) ve `rz` döndürme; `Shift+sürükle` veya sağ tuş sürükle: yatay düzlemde kaydırma (`fx`, `fy`); tekerlek: yakınlaştırma (`0.12–1.8`); boşluğa tıklama veya `Escape`: seçimi temizleme; `#hash` ile sekme bağlantısı.
   - Akıcı kamera geçişi (`hedef` interpolasyonu), otomatik döndürme (`donuyor`), parabolik kuyruklu yıldız (`ilerlet` + `izCiz`) ve paralaks yıldızlar (`yildizCiz`).

### 4. Kaydet ve doğrula

1. **Çıktı konumu:**
   - Proje hafızası şablonu varsa: proje kökündeki `ciktilar/sistem-mimarisi-3d-<YYYY-AA-GG>.html` (aynı gün güncelleme yapılıyorsa mevcut dosya güncellenir; kullanıcı başka ad/yol isterse ona uyulur).
   - Şablon yoksa: projenin `docs/sistem-mimarisi-3d.html` veya kullanıcının belirttiği konum.
   - **Dikkat:** Bu dosya proje dokümantasyonu/çıktısıdır; açık ürün deposunun gizli/yönetim sınırları varsa ilgili repo kurallarına uy.
2. **Otomatik kontroller:**
   - `<script>` içindeki JavaScript sözdizimini doğrula (`node --check` ile geçici betik veya benzeri kontrol).
   - Referans bütünlüğünü doğrula: `IZLER` içindeki her adım kimliğinin, `BILGI[*].ic` içindeki her alt kimliğin ve `line3d(pos[...])` çağrılarındaki her kimliğin gerçekten `pos` / `BILGI` içinde tanımlı olduğunu denetle.
   - HTML içinde `.env` değeri, token, parola veya istenmeyen kişisel veri geçmediğini doğrula.
   - Ortamda tarayıcı/Playwright aracı varsa (veya proje Docker imajında hazırsa) dosyayı açıp **0 konsol/sayfa hatası**, sekme geçişi, yan panel açma/kapama, yüzer `#hizliKart` ve en az bir `IZLER` akışının oynatıldığını doğrula; doğrulayamıyorsan bunu açıkça belirt.

### 5. Kullanıcıya sun

- Oluşturulan HTML dosyasına tıklanabilir `file://` bağlantısı ver.
- Haritalanan bölgeleri, bileşen sayısını ve etkileşim akışlarını 3–5 satırda özetle.
- Yapılan doğrulama sonuçlarını (ve varsa doğrulanamayan noktaları) açıkça bildir.
