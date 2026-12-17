# Hedefler

Bu dosya projenin aktif hedeflerini, önceliklerini ve başarı ölçütlerini içerir.

## Aktif hedefler

1. **Gerçek abonelik oturumu ve canlı kullanıcı testi:** Yeni V2 panelde (`http://127.0.0.1:3010/ayarlar`) kullanıcının gerçek **Codex**, **Google Antigravity (`agy`)** veya **Claude Code** aboneliğini bağlayarak Şefle dosya yükleme/profil doldurma ve gerçek ilan/CV akışıyla uçtan uca duman testi yapmak.
2. **Kullanıcı incelemesi ve `main` birleştirmesi:** Kullanıcı yeni V2 panelini ve `n8n` akışlarını gözle onayladıktan sonra `feat/kariyer-ajansi-v2` dalını `main` dalına birleştirmek ve istenirse bulut V1 konteynerinden geçişi tamamlamak.

## Öncelik sırası

1. **Gerçek sağlayıcı oturumuyla uçtan uca doğrulama (En yüksek):** Gerçek profil, ilan araması, CV PDF ve Onay Kutusu akışını gerçek abonelikle doğrulamak.
2. **`main` birleştirmesi ve canlı geçiş:** Onay sonrası `feat/kariyer-ajansi-v2` dalını ana dala alıp V2'yi varsayılan dağıtım hâline getirmek.
3. **İsteğe bağlı geliştirmeler:** Kullanım geri bildirimlerine göre ek ilan kaynakları, `agy` ikilisi kurulumu veya panel iyileştirmeleri.

## Başarı ölçütleri

- Sistemin tamamı (panel, orkestra, ajan sağlayıcıları, araçlar, TeX Live) yerel makineye paket kurmadan tek `docker compose` düzeniyle ayağa kalkar.
- Kullanıcı panelden sağlayıcı (**Codex / Google Antigravity / Claude Code**), model ve düşünme seviyesini değiştirdiğinde aynı `.md` alt ajan rolleri ek düzenleme gerekmeden çalışır.
- Destekleyen sağlayıcılarda kalan 5 saatlik/haftalık kullanım kotası ve hesap değiştirme panelde doğru görünür; desteklemeyen sağlayıcıda yanıltıcı veri üretilmez.
- Çalıştırma sırasında canlı ilerleme, hata durumunda kontrollü yeniden deneme/geri gönderme ve kullanıcı iptali çalışır.
- Üretilen her CV PDF'i yalnızca onaylı profil sürümündeki kimliklere dayanır (uydurma engeli) ve tüm çıktılar **Onay Kutusu**ndan geçmeden tamamlanmış/iletildi sayılmaz.
- Şefle yapılan sohbetten çıkan kalıcı tercihler ve onay/ret notları **yaşayan hafızaya** (`veri/hafiza/`) işlenir ve sonraki çalıştırmalarda dikkate alınır.
- Depoda hiçbir zaman `.env`, API anahtarı, oturum belirteci veya kişisel CV/başvuru verisi yer almaz.

## Zaman sınırları

- Belirlenmiş katı bir teslim tarihi kaydedilmemiştir; önce mimari ve orkestra tasarımı netleştirilecek, ardından aşamalı uygulamaya geçilecektir.

## Tamamlanan veya geçerliliğini yitiren hedefler

- **[Tamamlandı — 2026-12-17]** Kapsamlı model-bağımsız ajan `.md` rolleri, kanıtlı ilana özel CV + ön yazı + 1 sayfa taşma denetimi, ilansız **Genel CV (PDF)** indirme, Onay Kutusu **Notla revize et** ve tüm ajanlara bağlı aktif yaşayan hafıza (23/23 birim testi + 13 şema + canlı duman testi OK).
- **[Tamamlandı — 2026-12-17]** Açılır-kapanır yan panel, tüm alanları isteğe bağlı ve `?` açıklamalı `Profilim` / `Arama tercihleri`, Şef’e çoklu dosya yükleme + taslak doldurma + çakışma onayı, rol bazlı model/efor önerileri ve tek sabit marka rengiyle Koyu/Aydınlık mod (21 birim testi + 13 şema + canlı panel duman testi OK).
- **[Tamamlandı — 2026-12-17]** 4 katmanlı Kariyer Ajansı V2 sisteminin Faz 0–6 geliştirme, tam yığın Docker Compose kurulumu (`bc89c08`, `origin/feat/kariyer-ajansi-v2`), 13 JSON şeması, 17 servis birim testi, `n8n` akışları ve Chromium panel kabul testlerinin geçmesi.
- **[Tamamlandı — 2026-12-16]** İlk V1 web uygulamasının (`staj_web.py`, Docker/minimal TeX Live, Dreamwork + Lever arama, 148 test) bulutta çalışır hâle getirilmesi, `origin/work` (`364427f`) dalına pushlanması ve yerel hafıza güncellemeleriyle birlikte `origin/main` (`cbf3fc3`) dalında birleştirilmesi.
- **[Yerini yeni mimariye bıraktı — 2026-12-16]** İlk V1'deki yarı manuel Markdown görev indir-yapıştır akışı, yerel bilgisayar köprü scripti zorunluluğu ve dar Lever otomatik gönderim hedefi; 4 katmanlı, tam Docker içi **Kariyer Ajansı** hedefine evrildi.
