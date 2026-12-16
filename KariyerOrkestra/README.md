# Kariyer Orkestra

Tek aday için ilan keşfi, onaylı profil sürümlerinden CV hazırlama ve başvuru takibi. Paketler kullanıcı onayı bekler. Dışarıya başvuru gönderilmez.

## Kurulum

Komutlar SSH ile bulutta, /workspace/KariyerOrkestra/KariyerOrkestra altında çalışır. Docker ve include destekli Compose gerekir. V1 için kullanılan ayar, konteyner ve veri birimleri ayrıdır. V2 projesinin adı kariyer-ajansi-v2 olarak sabittir.

```sh
cd /workspace/KariyerOrkestra/KariyerOrkestra
# Yalnızca özel CA gerektiren bu bulutta
export CVO_TRUSTED_CA_FILE="$CODEX_PROXY_CERT"
export COMPOSE_FILE=docker-compose.yml:compose.ca.yml

docker compose config --services
docker compose up -d --build --wait
# Yeni, boş n8n kurulumunda bir kez
n8n/akis.sh ice-aktar
docker compose ps
```

Kurumsal CA gerekmiyorsa iki export satırını atlayın. .env.example yalnızca ayar adlarını gösterir. Proxy sertifikası imaja kopyalanmaz. Docker vfs kullanıldığında her katman disk üzerinde tam kopya maliyeti oluşturabilir. Yeni derleme öncesi df -h /workspace ve docker system df ile boş alanı kontrol edin. Paylaşılan Docker ortamında toplu temizleme kullanmayın.

Yerel bilgisayarda tünel açın.

```sh
ssh -N -L 127.0.0.1:3000:127.0.0.1:3000 -L 127.0.0.1:5678:127.0.0.1:5678 kariyerorkestra-cloud
```

[Panel](http://127.0.0.1:3000) ve [n8n](http://127.0.0.1:5678) yalnızca güvenilen tek kullanıcının erişimine yöneliktir. İlk erişimde n8n sahip hesabını tamamlayın. Panelde ayrıca kullanıcı parolası yoktur. Portları dış ağa veya ortak önizlemeye açmayın.

## Kullanım

1. [Ajanlar ve ayarlar](http://127.0.0.1:3000/ayarlar) ekranında sağlayıcıyı seçin. Test sağlayıcısı yapay zekâ kotası harcamaz. Profil çıkarma kabul testi yalnızca sentetik aday kullanır. Gerçek CV için önce bağlantı kurun. Kod ve yetki bağlantılarını yalnızca sağlayıcının sayfasında ve özel panelinizde kullanın. [Sağlayıcı kurulumu](orkestrator/README.md).
2. [Aday profili](http://127.0.0.1:3000/profil) üzerinde kişisel bilgileri ve ilgilendiğiniz kayıtları doldurun. Taslak kaydedildikten sonra görüntülenen sürümü onaylayın. Düzenlemeler yeni bir onay gerektirir. Tercihlerde çalışma durumunuzu, hariç tutulan firmaları, sektörleri, dili ve şablonu seçin. Lever panoları isteğe bağlıdır. Kaynağın sektör belirtmediği ilanlarda sektör tahmin edilmez.
3. Genel bakışta özel ilan ekleyin veya ilan arayın. /canli ve /calistirmalar üzerinden süreci izleyin. İptal, tamamlanmış paketleri geri almaz. Onay kutusunda kanıtı, PDF ve metni inceleyin. Onaylanan paketi Başvurular ekranında indirin, resmî kanaldan başvurduğunuzda durumunu güncelleyin.
4. Analiz raporları takip bilgilerine dayanır. Şefle sohbet ve notlar sağlayıcı değişse de özel birimde kalır. [Sabit akışlar ve kapalı zamanlama](n8n/README.md).

## Doğrulama

```sh
docker compose exec -T orkestrator python sozlesme/dogrula.py
for servis in ilan-servisi cv-profil orkestrator; do
  docker compose exec -T "$servis" python -m unittest discover -s tests -v
done
docker build --secret id=ca,src="$CVO_TRUSTED_CA_FILE" -t ko-tarayici panel/tests
panel/tests/form.sh
```

[JSON ve JSONL kuralları](sozlesme/README.md). Aşağıdaki test sadece boş geçici birimlerde sentetik onay ve ret üretir. Ana sistemi kurduktan sonra benzersiz proje adıyla ayrı bir kabukta çalıştırın. Test ortamı host portu açmaz.

```sh
export COMPOSE_PROJECT_NAME="ko-test-$(date +%s)"
export COMPOSE_FILE=docker-compose.yml:orkestrator/tests/compose.yml
docker compose up -d --no-build --wait
n8n/akis.sh ice-aktar
docker compose exec -T -e IZOLE_KABUL=1 orkestrator python tests/kabul.py
docker compose exec -T cv-profil python sozlesme/dogrula.py /veri
docker run --rm -i --network "${COMPOSE_PROJECT_NAME}_default" --cap-drop ALL --security-opt=no-new-privileges -e NO_PROXY=panel -e no_proxy=panel ko-tarayici node --input-type=module < panel/tests/akis.mjs
docker compose exec -T orkestrator python sozlesme/dogrula.py /veri
docker compose down
```

## Bakım ve yedekleme

CV servisi ve orkestra kendi /veri birimlerini kullanır. n8n veritabanı ve şifreleme anahtarı /home/node/.n8n içindedir. Birimleri görmek için ana kurulum kabuğunda docker volume ls --filter label=com.docker.compose.project=kariyer-ajansi-v2 çalıştırın. V1 birimlerini bağlamayın.

Bakım için yeni iş başlatmayı durdurup aktif işleri bitirin. Tutarlı yedek almak için yalnızca V2 projesinde docker compose stop çalıştırın. Her birimi ayrı, salt okunur bağlayan bir yedekleme konteyneriyle korumalı ve şifreli depoya arşivleyin. Oturum dizini için yeniden giriş tercih edin. n8n veritabanı ve şifreleme anahtarını birlikte koruyun. Yedekleri git dışında tutun, farklı boş birimde geri okuma kontrolü yapın. Mevcut birime geri yüklemeden önce kullanıcı onayı alın. docker compose start ile servisleri yeniden başlatın. Veri silen -v seçeneğini kullanmayın.

Hata tanısında yalnızca ilgili V2 hizmetinin durumunu ve sansürlenmiş hata kodunu inceleyin. Kalıcı bir kilit dizini varsa önce aktif yazıcı olmadığını ve son geçerli JSON sürümünü doğrulayın.
