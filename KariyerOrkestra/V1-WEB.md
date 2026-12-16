# KariyerOrkestra V1 web uygulaması

V1 paneli giriş seviyesi yazılım stajlarını arar, üniversite için seçili firma listesini CSV olarak çıkarır ve onaylı profilden PDF hazırlar. Başvuru gönderimi yalnızca doğrulanmış ve yetkili bir işveren panosu yapılandırıldığında açılır. Uygulamanın veri klasörü ve geliştirme hafızası ayrıdır.

## Bulutta başlatma

Uygulama kökünde `.env.v1.example` dosyasını `.env.v1` olarak kopyalayın. `CVO_UID` ve `CVO_GID` çalıştıran hesabı, `CVO_DATA_DIR` o hesaba ait mevcut özel veri klasörünü göstermeli. Gerçek anahtarları erişimi kendi hesabınızla sınırlı olan `.env.v1` dosyasında tutun. İlk derleme Docker Hub, Debian ve Python paket depolarına erişim gerektirir. Compose, Python bağımlılıklarını `uv.lock` dosyasından ve TeX paketlerini Dockerfile'dan kurar.

```sh
docker compose --env-file .env.v1 up -d --build --wait
curl --fail http://127.0.0.1:8765/health
```

Kurumsal ağ geçidi için ek CA gerekiyorsa `.env.v1` içindeki `CVO_TRUSTED_CA_FILE` değerini doğrulanmış CA demetinin mutlak yoluna ayarlayın. Aşağıdaki komut demeti derlemede BuildKit üzerinden, çalışan panelde ise salt okunur bir dosya olarak kullanır.

```sh
docker compose -f compose.yml -f compose.ca.yml --env-file .env.v1 up -d --build --wait
```

Panel bulutun yerel adresine bağlıdır. VS Code Remote SSH ile `8765` numaralı portu özel olarak iletin veya SSH tünelini kullanın.

```sh
ssh -N -L 8765:127.0.0.1:8765 kariyerorkestra-cloud
```

Tarayıcıdan `http://127.0.0.1:8765/` adresine gidin. Özel CA ayarını kullanan bir dağıtımda güncelleme, yeniden başlatma ve geri yükleme için iki Compose dosyasını birlikte kullanın.

## İlan, ajan ve başvuru bağlantıları

- Türkiye staj dizini Dreamwork'ün GitHub'da yayımladığı [Türkiye görünümünü](https://github.com/dreamworkhq/Tech-Internships-2027/blob/main/international/turkiye.md) kullanır. Dizin kayıtları başlık ve konumdan filtrelenir. Yabancı öğrenci koşulları ve ilanın güncel başvuru kanalı ayrıca teyit edilir.
- Lever panosu için ilanları salt okunur uçtan alın. Kaynağa erişim yoksa elle ilan ekleyin veya indirilen Markdown görevinden gelen ilan dizisini içe aktarın. İlan kaynağı hem bağlantı hem metinle izlenir.
- İlan eklerken veya Markdown araştırma çıktısını aktarırken kaynakta belirtilen son başvuru tarihini ekleyebilirsiniz. Tarih panelde ve üniversite CSV’sinde görünür. Takvim günü Türkiye saatine göre değerlendirilir.
- **Ajanlar** sayfasından bağlantı yardımcısını indirin. Codex ve Antigravity'nin resmî CLI istemcileri kullanıcının bilgisayarında hazır olmalı. Mevcut panel SSH tüneli açıksa `python3 staj_ajan_istemci.py` çalıştırın. Panel tüneli kapalıysa aynı komuta `--panel-port 8765` ekleyerek iki bağlantıyı birlikte açın. Uygulama verisi standart dağıtım yolundan farklı bir yerdeyse `--remote-socket` için veri klasöründeki `ajan.sock` dosyasının mutlak yolunu verin.
- Panelde sağlayıcıyı seçin. Gerekirse **Resmî girişi aç** düğmesiyle kendi bilgisayarınızdaki CLI girişini başlatın. Oturum açıldıktan sonra modeli ve düşünme seviyesini kaydedin. Sayfa sağlayıcının döndürdüğü kalan kotaları gösterir. Hesap değiştirme resmî CLI girişini yeniden başlatır. Antigravity'de CLI önce mevcut oturumdan çıkar.
- Profil sayfasında PDF, DOCX veya TXT yüklenebilir. Metin çıkarıldıktan sonra Markdown görevi indirilebilir veya kullanıcının isteğiyle bağlı ajana gönderilir. Taslağı inceleyip sürümü onaylayın. İlan ekranındaki **Orkestrayı çalıştır** düğmesi seçili modelle iş sırasını belirler, gerekiyorsa koşulu inceler ve onaylı profilden PDF hazırlar. Başvuru için ayrı kullanıcı onayı alınır.
- Claude Code, resmî istemcide Markdown görevi açıp sonucu panele aktararak kullanılabilir. Panelin yerel abonelik bağlantısı Codex ve Antigravity için sunulur. [Codex App Server](https://learn.chatgpt.com/docs/app-server) · [Antigravity CLI](https://antigravity.google/docs/cli/headless/) · [Claude Code kullanım koşulları](https://code.claude.com/docs/en/legal-and-compliance)
- Yetkili bir Lever işveren panosu için `CVO_LEVER_APPLY_BOARD` ve `CVO_LEVER_APPLY_KEY` ayarlanabilir. İşveren yöneticisi bir ilanın ad, e-posta ve CV ile tamamlanabildiğini doğruladığında ilgili ilan kimliğini virgülle ayrılmış `CVO_LEVER_APPLY_POSTINGS` listesine ekleyin. Form değişirse ilanı listeden çıkarıp web servisini yeni ayarlarla yeniden oluşturun. Başka zorunlu yanıt, ek veya izin gerektiren formları aday doğrudan resmî sayfada tamamlar. Panel, her gönderim için görünen bilgileri ve eki tek tek onaylatır. Kesin başarı teyidi gelirse başvuruyu gönderildi olarak kaydeder. Sonuç belirsiz kalırsa yeniden gönderimi engeller. [Lever form alanları](https://github.com/Lever/postings-api#apply-to-a-job-posting)

## Bakım ve geri yükleme

Kaynak veya ajan bağlantısı değiştiğinde önce deneme verisiyle arama, CSV ve PDF akışını doğrulayın. Gerçek firmaya deneme başvurusu göndermeyin. Buluttaki aktif portu değiştirmeden güncelleme öncesi veri klasörünü panel kapalıyken birlikte yedekleyin. Etkin SQLite veritabanı, yan dosyaları ve belgeler aynı arşivde olmalı.

```sh
docker compose --env-file .env.v1 stop web
# CVO_DATA_DIR gerçek yolunu ve özel bir yedek hedefi kullanın.
tar -C "$CVO_DATA_DIR" -czf /private/backup/kariyerorkestra-v1.tar.gz .
docker compose --env-file .env.v1 up -d --wait
```

Geri yüklemede önce arşivi ayrı ve özel bir klasöre açın. SQLite `PRAGMA integrity_check` sonucu `ok` olmalı ve belgeler açılmalı. Ardından `CVO_DATA_DIR` değerini doğrulanan klasöre yönlendirip Compose ile yeniden başlatın. Eski veri klasörünü olduğu yerde tutun.
