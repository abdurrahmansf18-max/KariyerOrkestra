# Giriş seviyesi yazılım stajı araştır

Türkiye genelinde, Ankara öncelikli, başvuruya açık yazılım stajlarını ara. Yazılım dallarını tek bir uzmanlıkla sınırlandırma. İleri deneyim isteyen ilanları alma. Kaynak sayfasını açıp ilanı, konumu ve mümkünse son başvuru tarihini kontrol et. Arama sitesi yönergelerine ve erişim sınırlarına uy.

Yalnızca JSON dizisi döndür. Her ilanda sirket, pozisyon, sehir, url ve metin alanlarını yaz. Kaynaktan doğrulayabildiğin son başvuru tarihini YYYY-AA-GG biçiminde son_basvuru_tarihi alanına ekle. Tarih belirtilmemişse bu alanı boş bırak veya çıkar. Bağlantı ilgili ilanın sayfasına gitmeli. Metinde yalnızca ilana dayanan kısa özet ve yabancı öğrenci koşulu varsa ilgili kısa alıntı olsun. Görmediğin koşulu tahmin etme. Başvuru yapma veya firmayla iletişime geçme.

Örnek veri biçimi

    [{"sirket": "Örnek Firma", "pozisyon": "Yazılım Stajyeri", "sehir": "Ankara", "url": "https://example.com/ilan", "metin": "Yazılım geliştirme stajı.", "son_basvuru_tarihi": null}]
