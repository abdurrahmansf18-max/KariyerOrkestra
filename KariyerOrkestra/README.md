# Kariyer Ajansı V2

Uygulama bu dizindeki docker-compose.yml ile çalışır. V1 kurulum, veri ve ortam dosyalarından bağımsızdır. Uygulama geçmişinde V1 tabanı 50b26d2 kaydından incelenebilir.

```sh
docker compose up -d --build --wait
docker compose exec -T ilan-servisi python -m unittest discover -s tests -v
docker compose exec -T cv-profil python -m unittest discover -s tests -v
```

Kurumsal CA gerekiyorsa CVO_TRUSTED_CA_FILE değişkeni güvenilir CA demetinin tam yolunu göstermeli. Komutlarda docker compose sonrasına -f docker-compose.yml -f compose.ca.yml ekleyin. [Sözleşme denetimi](sozlesme/README.md).

Her iki araç da yalnızca Compose ağı üzerinden 8080 portunda hizmet verir. GET /saglik her araçta kullanılabilir. İlan servisi POST /elle ve /kesif ile ilanlar, tercihler ve önceki ilan kimliklerinden oluşan haric listesini alır. POST /csv paketler listesini işler. CV servisi GET /profil, POST /metin, /github, /taslak, /onayla, /derle ve GET /pdf/{sha256}.pdf yollarını sunar. Profil ve PDF verisi özel Docker birimindedir.
