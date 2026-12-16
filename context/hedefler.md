# Hedefler

Bu dosya projenin aktif hedeflerini, önceliklerini ve başarı ölçütlerini içerir.

## Aktif hedefler

1. **V1 web panelini gerçek staj arama akışıyla doğrulamak:** SSH tüneli üzerinden (`127.0.0.1:8765`) profil yükleme/onay, Türkiye staj dizini + Lever/Markdown ilan aktarımı, yerel abonelik ajan köprüsü (`staj_ajan_istemci.py`), üniversite CSV dışa aktarımı ve LaTeX CV PDF üretimini uçtan uca sınamak.
2. **V1.1 kapsamını netleştirmek:** V1 kullanımı sonrasında çoklu profil (`profile_id`), gelişmiş asistan takip durumları/raporları ve firma/sektör kısıt listesi gibi genişlemelerin önceliğini kesinleştirmek.

## Öncelik sırası

1. **Veri ve kod kaybını önleme (En yüksek):** Buluttaki tamamlanmış V1 çalışmasının sürüm kontrolüne alınıp uzak depoya aktarılması ve gizli ayarların (`.env.v1`, özel veri klasörü) kesinlikle dışarıda tutulması.
2. **V1 iş akışının kararlı kullanımı:** İlan keşfi, kanıtlı yabancı öğrenci sınıflandırması, üniversite CSV listesi ve onaylı profilden PDF CV derlemesinin sorunsuz çalışması.
3. **V1.1 genişlemeleri (V1 sabitlendikten sonra):** Çoklu profil, ek takip durumları/raporlar veya isteğe bağlı yeni ilan kaynakları.

## Başarı ölçütleri

- Bulut web konteyneri (`kariyerorkestra-v1-web-1`) `http://127.0.0.1:8765/health` ucundan `{"durum":"hazir"}` yanıtı döndürür.
- V1 web test paketi (`test_staj_web.py` — 19 test) ve çekirdek test paketi Docker konteyneri içinde hatasız geçer.
- Üretilen CV PDF'leri yalnızca onaylı profil sürümündeki kimliklerden oluşur; uydurma içerik kabul edilmez.
- CSV dışa aktarımı formül enjeksiyonuna karşı korumalıdır ve seçili firmaları son başvuru tarihiyle birlikte doğru verir.
- Başvuru gönderimi yalnızca yazılı yetkili ve doğrulanmış Lever ilanlarında, tekil insan onayı ve paket bütünlüğü doğrulamasıyla çalışır; belirsiz ağ yanıtında yinelenen gönderim yapılmaz.
- Depoda hiçbir zaman `.env.v1`, API anahtarı, token veya kişisel CV/veri dosyası yer almaz.

## Zaman sınırları

- Belirlenmiş katı bir teslim tarihi kaydedilmemiştir; proje Türkiye yazılım stajı başvuru dönemine paralel olarak pratik kullanım odaklı ilerlemektedir.

## Tamamlanan veya geçerliliğini yitiren hedefler

- **[Tamamlandı — 2026-12-16]** `bessar2004/cv-orkestra` çekirdeği üzerine Docker tabanlı V1 web uygulamasının kurulması (`Dockerfile`, `compose.yml`, `compose.ca.yml`, `V1-WEB.md`, `staj_web.py`).
- **[Tamamlandı — 2026-12-16]** Minimal TeX Live imajı ile `sade` ve `moderncv` (yedek `lmodern` destekli) LaTeX CV PDF derlemesinin konteyner içinde çalıştırılması.
- **[Tamamlandı — 2026-12-16]** Dreamwork Türkiye staj dizini, Lever salt okunur arama, elle ekleme, Markdown araştırma JSON aktarımı, son başvuru tarihi ve kanıtlı yabancı öğrenci sınıflandırmasının (`acik`/`kisit`/`teyit`) uygulanması.
- **[Tamamlandı — 2026-12-16]** Codex ve Google Antigravity için yerel abonelik ajan köprüsünün (`staj_ajan_istemci.py`, `staj_ajan_yerel.py`), OpenAI/Anthropic uyumlu HTTP uç desteğinin (`staj_ajan.py`) ve 5 V1 rol sözleşmesinin (`v1_rolleri/`) eklenmesi.
- **[Tamamlandı — 2026-12-16]** Yetkili Lever panosu için tekil onaylı gönderim akışı (`staj_gonderim.py`) ve 148 testlik tam doğrulama paketinin (`test_staj_web.py` 19 + çekirdek 129, 4 atlanan, 0 hata) geçmesi.
- **[Tamamlandı — 2026-12-16]** Buluttaki 29 dosyalık V1 web uygulaması değişikliklerinin `origin/work` (`364427f`) dalına pushlanması, yerel proje hafızasının bulut durumuyla hizalanması ve her ikisinin `origin/main` dalında birleştirilmesi.
- **[Ertelendi / V1 kapsam dışı — 2026-12-16]** Arka plan planlı arama, canlı Gmail otomatik gönderimi ve özel tasarımdan şablon uyarlama (`sablon-uyarlayici`) V1 dışında bırakılmıştır.
