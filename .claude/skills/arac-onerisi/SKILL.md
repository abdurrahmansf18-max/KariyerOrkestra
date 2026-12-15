---
name: arac-onerisi
description: Proje özeti, hedefler ve sınırlar belirlendikten sonra veya kullanıcı “araç öner” dediğinde projeye özel Skill, MCP, Plugin, Hook ve CLI araçlarını GitHub ve dış kaynaklardan araştırır, doğrular, kapsam onayı alarak kurar ve envantere kaydeder.
---

# Araç Önerisi

Bu beceri, mevcut `proje-hafizasi` kurallarını bozmadan ve değiştirmeden projenin somut hedeflerine uygun ek araçları tespit etmek ve `context/araclar-ve-eklentiler.md` envanterini doğru biçimde güncel tutmak için çalışır.

## Tetiklenme koşulları

1. `ILK-PROMPT.txt` adımlarıyla `context/proje-ozeti.md`, `context/hedefler.md` ve `context/kurallar-ve-sinirlar.md` doldurulduktan hemen sonra.
2. Kullanıcı açıkça araç, eklenti, MCP, CLI, hook veya skill önerisi istediğinde (örneğin “araç öner”, “bu proje için hangi eklentileri kuralım?”).

## Ortak ilkeler

- Önce proje kökündeki `CLAUDE.md`, `context/README.md` ve `context/araclar-ve-eklentiler.md` dosyalarını oku.
- Her öneriyi `context/hedefler.md` içindeki somut bir hedefe veya iş akışına dayandır; hedefle bağlantısı olmayan genel araçları önerme.
- `context/kurallar-ve-sinirlar.md` içindeki bütçe, gizlilik, platform veya teknoloji yasaklarıyla çelişen hiçbir aracı önerme.
- `context/araclar-ve-eklentiler.md` içinde zaten kayıtlı olan veya oturumda hazır bulunan araçları tekrar önerme.
- Dosya okuma/yazma ve terminal gibi temel çekirdek ajan araçlarını ve projede kullanılmayan sistem CLI programlarını envantere doldurma.
- Birden fazla ajan kullanıldığında başka bir ajan tarafından kaydedilmiş araçları kendi oturumunda göremediğin için silme; gerekirse `bu oturumda doğrulanamadı` notuyla koru.
- Kullanıcı açıkça onay vermeden ve kurulum kapsamını (**evrensel** / **projeye özel**) netleştirmeden hiçbir kurulum komutu çalıştırma ve ayar dosyalarını değiştirme.
- **CLI ve yerel kurulum gerektiren araçlarda Docker zorunluluğu:** Yerel makineye (host işletim sistemine) doğrudan CLI, paket veya ek çalışma zamanı/servis kurulumu yasaktır. Bu tür araçlar önerilirken Docker konteyneri üzerinden çalıştırılacağı baştan belirtilir; kullanıcı onayladığında yerel makine yerine proje içi Docker ortamında (`docker-compose.yml` / `docker/`) araca uygun izole bir konteyner açılarak (veya mevcut proje konteyneri içinde yapılandırılarak) kurulur ve ne yapıldığı kullanıcıya açıkça bildirilir.
- Reddedilen önerileri hafızaya veya herhangi bir dosyaya kaydetme.
- API anahtarı, token veya parolaları kesinlikle dosyalara yazma.

## Çalışma adımları

1. **Bağlamı incele ve otomatik gelen araçları doğrula:**
   - `context/proje-ozeti.md`, `context/hedefler.md`, `context/kurallar-ve-sinirlar.md` ve `context/araclar-ve-eklentiler.md` dosyalarını oku.
   - Aktif ajanla birlikte otomatik gelen veya global tanımlı `Skill`, `MCP`, `Plugin` ve `Hook` bileşenlerini (temel çekirdek araçlar ve kullanılmayan sistem CLI'ları hariç) kontrol et; eksik kayıt varsa `context/araclar-ve-eklentiler.md` içindeki **Otomatik gelen ve evrensel araçlar (Her projede geçerli)** tablosuna `Tür`, `Konum / Ajan` ve `Kapsam` bilgileriyle işle.
   - Bağlam dosyaları henüz boşsa öneri üretme; önce eksik proje bilgilerinin doldurulmasını iste.

2. **GitHub ve dış kaynaklardan araştır ve doğrula (Sıfır halüsinasyon):**
   - `context/araclar-ve-eklentiler.md` dosyasındaki **Araç araştırması ve doğrulama kaynakları** bölümünde yer alan hem **GitHub kaynaklarını** (resmî MCP/skill depoları ve aracın kendi GitHub deposu) hem de **dış kaynakları** (resmî dokümantasyonlar ve PyPI, npm, Homebrew, crates.io gibi paket kayıtları) tarayarak uygun seçenekleri belirle.
   - Önereceğin her aracın gerçekten var olduğunu, geliştiricisini/kaynağını, aktif bakım durumunu ve güncel kurulum komutunu bu kaynaklardan doğrula.
   - Varlığından veya kurulum komutundan emin olmadığın hiçbir aracı önerme. Doğrulama yapılamıyorsa açıkça `doğrulanamadı` olarak belirt.

3. **Önerileri sun (En fazla 5 öneri):**
   Her öneri için şu bilgileri kısa ve net biçimde paylaş:
   - **Araç adı ve türü:** (`Skill`, `MCP`, `Plugin`, `Hook` veya `CLI`)
   - **Önerilen kapsam:** (`Her projede geçerli` mi, `Sadece bu proje` mi?)
   - **Kurulum şekli (CLI veya yerel çalışma zamanı gerektiriyorsa):** Yerel makineye kurulum yasak olduğu için araç onaylandığında proje içi Docker ortamında hangi yeni konteynerin açılacağı veya mevcut hangi proje konteynerine ekleneceği açıkça belirtilir.
   - **Doğrulandığı kaynak:** (GitHub deposu ve/veya resmî dış kaynak bağlantısı)
   - **Hizmet ettiği hedef:** (`hedefler.md` içindeki ilgili hedef)
   - **Maliyet ve gereksinimler:** (Ücretsiz/ücretli durumu, hesap veya API anahtarı gereksinimi)
   - **İstediği izinler / erişim:** (Dosya sistemi, ağ, harici hesap vb.)
   - **Alternatifi ve güven düzeyi:** (Varsa alternatifi + doğrulama durumu)

4. **Onay ve kapsam seçimi al, kur ve kaydet:**
   - Kullanıcı hangi araçların kurulmasını istediğini onaylayana kadar bekle.
   - Onaylanan her araç için kullanıcıya **evrensel (tüm projelerde geçerli / global)** mi, yoksa **projeye özel (sadece bu proje)** mi kurulup kaydedilmesini istediğini sor (kullanıcı zaten açıkça belirttiyse tekrar sorma).
   - **CLI veya yerel çalışma zamanı/servis gerektiren araçlarda:** Yerel makineye (host sisteme) kesinlikle kurulum yapma. Kullanıcı onayı sonrası proje içi Docker ortamında (`docker-compose.yml` / `docker/`) araca uygun bir konteyner açarak (veya mevcut proje konteynerinde yapılandırarak) kur, çalıştığını doğrula ve **hangi Docker konteynerinin açıldığını/kullanıldığını ve yerel makineye hiçbir şey kurulmadığını kullanıcıya açıkça bildir**.
   - **Diğer araçlarda (`Skill`, bulut `MCP`, `Plugin`, `Hook`):** Seçilen kapsama uygun konuma (global ayarlar veya proje içi klasör) kur ve çalıştığını doğrula.
   - Yalnızca onaylanıp kurulan araçları `context/araclar-ve-eklentiler.md` dosyasında seçilen kapsama karşılık gelen tabloya (`Otomatik gelen ve evrensel araçlar` veya `Projeye özel araçlar`) **Araç, Tür, Konum / Ajan, Kullanım Amacı, Kapsam, Durum** sütunlarıyla eksiksiz kaydet.
