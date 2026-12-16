# Hedefler

Bu dosya projenin aktif hedeflerini, önceliklerini ve başarı ölçütlerini içerir.

## Aktif hedefler

1. **Yeni "Kariyer Ajansı" mimari ve geçiş planını son kez kilitlemek (Kodlama öncesi):** İki parçalı orkestra (Orkestra Motoru + Tak-Çıkar Sağlayıcı Katmanı + rol bazlı model atama), `n8n` otomasyon akışları, tek aday odaklı modern yönetim & onay paneli ve eksiksiz kullanıcı girdi ekranları (Aday Profili + Arama Tercihleri) için aşamalı geçiş planını hazırlamak.
2. **Sadeleştirme ve temizlik (Kaldırılacakları ayıklamak):** Eski `bessar2004/cv-orkestra` eklenti artıklarını, yarı manuel dosya indir-yapıştır akışlarını, yerel bilgisayar köprü zorunluluğunu ve tek firmaya özel Lever gönderim kodunu kaldırmak; değerli çekirdeği (CV PDF, ilan temizleme, kanıtlı yabancı koşul, üniversite CSV) **Araçlar** katmanına taşımak.
3. **4 katmanlı Kariyer Ajansı sistemini tamamen Docker içinde kurmak:** Modern Yönetim & Onay Paneli (Next.js + Tailwind CSS + TypeScript: Çalıştır, Canlı İzleme, Onay Kutusu, Şefle Sohbet, Başvuru Takip/Geçmiş, Analiz, dinamik Ajanlar/Ayarlar), iki parçalı Orkestra + `.md` Şef/5 uzman alt ajan + Yaşayan Hafıza ve `n8n` sabit iş akışlarını hayata geçirmek.
4. **Dinamik çoklu abonelik yönetimini Docker içinde sağlamak:** Kullanıcının **Codex, Google Antigravity veya Claude Code** aboneliğini panelden bağlayabilmesi; her sağlayıcının gerçekten desteklediği yeteneklerin (model, düşünme seviyesi/efor, 5 saatlik/haftalık kota-limit, hesap değiştirme) otomatik ve dürüst biçimde gösterilmesi.

## Öncelik sırası

1. **Orkestra ve mimari netlik (En yüksek):** Kod yazmaya başlamadan önce orkestra akışı, zamanlama yaklaşımı ve sağlayıcı sınırlarının kesinleştirilmesi.
2. **Temiz çekirdek + çoklu sağlayıcı Docker temeli:** Gereksiz yüklerin atılması, değerli araçların korunması ve `.md` rol dosyalarının tüm sağlayıcılarla (Codex, Antigravity, Claude Code) çalışması.
3. **Yönetim & Onay Paneli deneyimi:** Tek tuşla çalıştırma, canlı izleme, Onay Kutusu, Şefle Sohbet ve başvuru/asistan takibi.
4. **Analiz ve otomatik zamanlama:** Başvuru dönüş analizi ve isteğe bağlı günlük/haftalık zamanlı tarama.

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

- **[Tamamlandı — 2026-12-16]** İlk V1 web uygulamasının (`staj_web.py`, Docker/minimal TeX Live, Dreamwork + Lever arama, 148 test) bulutta çalışır hâle getirilmesi, `origin/work` (`364427f`) dalına pushlanması ve yerel hafıza güncellemeleriyle birlikte `origin/main` (`cbf3fc3`) dalında birleştirilmesi.
- **[Yerini yeni mimariye bıraktı — 2026-12-16]** İlk V1'deki yarı manuel Markdown görev indir-yapıştır akışı, yerel bilgisayar köprü scripti zorunluluğu ve dar Lever otomatik gönderim hedefi; 4 katmanlı, tam Docker içi **Kariyer Ajansı** hedefine evrildi.
