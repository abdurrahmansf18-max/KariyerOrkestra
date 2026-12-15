# V1 İçin Okunması Gerekenler (Kısa Karar Özeti)

Bu dosya, `v1-plan-degerlendirme.md` içindeki ayrıntılı V1 değerlendirmesinin **1 dakikada okunacak karar özetidir** *(karar öncesi taslak; tüm teknik detaylar ve kod tabanı bulguları `v1-plan-degerlendirme.md` dosyasındadır)*.

## 1. Kritik 3 Mimari Uyarı (Tuzaklar)

1. **Hook'u backend'e taşımak tek başına insan onayını korumaz:** `cv-orkestra`'da Claude Code hook'u, LLM'in basamadığı bir onay penceresiyle tek kullanımlık `nonce` üretiyor. Claude Code olmadan herhangi bir ajan MCP'ye bağlandığında `onay_kaydet` + `eposta_gonder` çağrılarını peş peşe yapabilir. Gerçek ajan-bağımsız onay için **LLM'in erişemediği ayrı bir yüzey** (Web UI onay düğmesi / terminal onayı) gerekir — ya da V1'de canlı gönderim açılmayıp yalnızca hazır e-posta paketi üretilir.
2. **Aşırı kapsam riski:** Aynı V1 içine hem MCP, hem 9 ajanlık sıfırdan LLM motoru, hem APScheduler worker, hem `gmailmcp` OAuth, hem 5 GB `texlive-full` Docker imajı koymak V1'i çok aylık bir ürüne çevirir.
3. **Yabancı uyruklu filtresi yalnızca ilan metnine bırakılamaz:** Savunma sanayii ve kamu iştirakleri (ASELSAN, TUSAŞ, ROKETSAN, HAVELSAN, STM vb.) her ilanda "T.C. vatandaşı" yazmasa da yabancı aday kabul etmez. Metin taramasına ek olarak **düzenlenebilir firma/sektör kara listesi** gerekir.

## 2. V1'den V1.1'e Ertelenmesi Önerilen 3 Alan

| Madde | Öneri | Kısa Gerekçe |
|---|---|---|
| **Arka plan planlı arama (`APScheduler`/`cron`)** | V1.1'e ertele | Bağımsız web arama API'si + otonom LLM işçisi ister; sık çalışmada IP engeli riski artar. V1'de elle tetiklenen arama yeterli. |
| **Canlı Gmail otomatik gönderim (`gmailmcp` + OAuth)** | V1.1'e ertele *(V1'de hazır paket üret)* | `gmailmcp` MCP elicitation ister; Docker içi OAuth + insan onay akışı yüksek karmaşıklık getirir. TR staj başvurularının çoğu zaten form/LinkedIn/referans. |
| **Özel tasarımdan şablon çıkarma (`sablon-uyarlayici`)** | V1.1'e ertele | 5 GB tam TeX Live ve görsel yeniden çizim ister. V1'de hazır `sade` + `moderncv` (minimal TeX Live ~700 MB–1 GB) yeterli. |

## 3. Mimari Seçenek Karşılaştırması

| Ölçüt | Seçenek A: MCP-First + Hafif Web Paneli *(Önerilen V1)* | Seçenek B: Tam Bağımsız Web App (LiteLLM + Web Arama) | Seçenek C: Aşamalı Hibrit *(V1 = A, V1.1 = B)* |
|---|---|---|---|
| **Ajan / IDE bağımsızlığı** | Tüm MCP istemcileriyle çalışır (Antigravity, Codex, Claude, Cursor) | Hiç ajan/IDE gerekmez; sadece tarayıcı | V1'de MCP + Web Paneli, V1.1'de tam bağımsız |
| **Model bağımsızlığı** | Bağlanan ajanın modeliyle anında çalışır (ek API maliyeti yok) | `litellm` ile OpenAI/Anthropic/Gemini/Ollama (API anahtarı gerekir) | İkisini de destekler |
| **Ortak arkadaş kullanımı** | Web panelinden takip/filtre/asistan çıktısı; AI adımı ajanla | Tarayıcıdan tek başına uçtan uca | V1'de Web'den ortak takip, V1.1'de tam otonom |
| **V1 hızı / riski** | **Yüksek hız / düşük risk** | **Düşük hız / yüksek karmaşıklık** | **En dengeli yol** |

## 4. Karar Bekleyen 5 Kısa Soru

1. **Mimari:** Seçenek **A/C** mi, en baştan **B** mi?
2. **Ertelenecekler:** Planlı arama, canlı Gmail gönderimi ve özel şablon çıkarıcı V1.1'e ertelensin mi?
3. **Çoklu profil:** Şema ve klasör yapısını V1'den itibaren çoklu profile (`profile_id`) hazır yapıp basit profil seçici ekleyelim mi?
4. **PDF motoru:** Minimal TeX Live (`sade`, `moderncv`, ~700 MB–1 GB) mı, yoksa daha hafif bir motor (Typst / HTML→PDF) mu?
5. **Kurulum onayı:** Kararlar kesinleşince `staj_projesi` içindeki `CLAUDE.md` + `context/` dosyalarını güncelleyip `arac-onerisi` adımını çalıştırayım mı? (Araç/kurallar yalnızca `staj_projesi`'ne mi özel olsun?)
