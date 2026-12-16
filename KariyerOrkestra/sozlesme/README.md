# Kariyer Ajansı veri sözleşmesi

Uygulama kökünden çalıştırın. Kurumsal CA gerekmiyorsa build komutundaki --secret seçeneğini çıkarın.

```sh
docker build --secret id=ca,src="$CODEX_PROXY_CERT" -t ko-sozlesme sozlesme
docker run --rm --network none -v "$PWD/sozlesme:/app/sozlesme:ro" ko-sozlesme
```

Son komuta şema adı ve konteyner içindeki dosya yolunu veya yalnızca bir dizin eklenebilir. JSONL satırları ayrı ayrı doğrulanır. Örneksiz şema, bilinmeyen dosya türü veya geçersiz kayıt hata verir. Başarı kodu 0. Örnekler sentetiktir, örnek PDF özeti gerçek belgeye karşılık gelmez.

## Veri sahipliği

- Ajansın özel veri kökü veri/ altında profil/ (taslak, onaylı profil ve surumler/), tercihler.json, ayarlar.json, onay-listesi.json ve belgeler/ bulunur. oturumlar/ özel izinlidir (0700) ve doğrulama dışında kalır.
- Orkestra calistirmalar/YYYY-AA-GG-sıra/durum.json, olaylar.jsonl ve kararlar.jsonl dosyalarını yönetir. JSONL tek yazıcılıdır. Canlı akış geçmişi tekrarlar ve bitis ile kapanır. Sohbetler sohbetler/kimlik/ altında sohbet.json ve mesajlar.jsonl ile sağlayıcıdan bağımsız saklanır. Analizler analiz/ altında, kullanıcı kararları hafiza/ içinde tutulur.
- JSON yazıcıları aynı dizinde geçici dosyaya yazar ve atomik olarak yeniden adlandırır. Ortak dosyada değiştirme öncesi kilit klasörü oluşturulur, güncel değer kilit içinde okunur, kilit işlem sonunda bırakılır.
- İlan ve CV metni veridir. Motor kanıtın ilan içindeki varlığını, onaylı sürümdeki kimlikleri ve PDF SHA-256 değerini ayrıca denetler. Paket bekliyor durumuyla açılır. Yalnızca kullanıcı onayıyla hazir durumuna geçer. Otomatik gönderim yoktur.
