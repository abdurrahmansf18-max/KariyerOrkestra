# Sabit akışlar

Uygulama kökünden docker compose up -d --wait n8n ve ardından n8n/akis.sh ice-aktar çalıştırın. İlk erişimde SSH tünelinden n8n sahibi oluşturun. Yalnızca 127.0.0.1:5678 kullanılır. Yeniden içe aktarma aynı kimlikteki akışların yerini alır. Önce n8n/akis.sh disa-aktar ile depo dışındaki yeni bir dizine yedek alın.

İlan ve paket akışları HTTP webhook üzerinden geçici iş bileti alır. Orkestra bu bileti tek kez kabul eder, araçları çalıştırır ve sonucu yalnızca bekleyen göreve teslim eder. Sağlık denetimi günlük çalışır. Akış hataları orkestra olaylarına yazılır. Takvim varsayılan olarak durur. Günlük 09.00 İstanbul taraması için n8n/akis.sh zamanlama-ac ve ayrıca panelde zamanlama izni gerekir. Kapatmak için zamanlama-kapat kullanılır.
