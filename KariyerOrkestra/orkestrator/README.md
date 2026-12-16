# Orkestra

Tek uvicorn işçisi kullanılır. Bütün sağlayıcılar iş sırasını paylaşır. Şefin temel bağlamı ajans/ altında, yaşanan kararlar /veri/hafiza altında tutulur. Kalıcı veriler servisler arasında birim paylaşmadan HTTP ile okunur. Test sağlayıcısı sentetik profil oluşturur. Gerçek profil yüklemeden önce sağlayıcıyı değiştirin.

Codex ve Claude Code imajla gelir. Bulut politikasında Google indirme alanı kapalıysa agy kurulu görünmez. Google tarafından dağıtılan Linux agy yürütülebilir dosyasını kullanmak için yetkili ortamda AGY_BINARY ile dosya yolunu belirtip Compose komutuna -f orkestrator/compose.agy.yml ekleyin. Oturumlar konteynerde /veri/oturumlar içindedir. Cihaz kodu ve tarayıcı onaylarını yalnızca kendi sağlayıcınızda kullanın.

Kabul testi yalnızca boş ve izole Compose projesinde sentetik onay işlemi yapar. Önce docker compose -p ko-kabul up -d --build --wait çalıştırın. Kurumsal CA seçeneklerini gerekiyorsa ekleyin.

```sh
docker compose -p ko-kabul exec -T orkestrator python -m unittest discover -s tests -v
docker compose -p ko-kabul exec -T -e IZOLE_KABUL=1 orkestrator python tests/kabul.py
docker compose -p ko-kabul exec -T cv-profil python sozlesme/dogrula.py /veri
```
