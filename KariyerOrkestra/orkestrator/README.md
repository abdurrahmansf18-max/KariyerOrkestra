# Orkestra

Tek uvicorn işçisi kullanılır. Bütün sağlayıcılar iş sırasını paylaşır. Şefin temel bağlamı ajans/ altında, yaşanan kararlar /veri/hafiza altında tutulur. Kalıcı veriler servisler arasında birim paylaşmadan HTTP ile okunur. Test sağlayıcısı sentetik profil oluşturur. Gerçek profil yüklemeden önce sağlayıcıyı değiştirin.

Codex ve Claude Code imajla gelir. Bulut politikasında Google indirme alanı kapalıysa agy kurulu görünmez. Google tarafından dağıtılan Linux agy yürütülebilir dosyasını kullanmak için yetkili ortamda AGY_BINARY ile dosya yolunu belirtip Compose komutuna -f orkestrator/compose.agy.yml ekleyin. Oturumlar konteynerde /veri/oturumlar içindedir. Cihaz kodu ve tarayıcı onaylarını yalnızca kendi sağlayıcınızda kullanın.

Uçtan uca test için [ana kılavuzdaki](../README.md) izole kurulum adımlarını izleyin. n8n akışları içe aktarılmış olmalıdır.
