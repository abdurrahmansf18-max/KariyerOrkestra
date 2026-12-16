# Proje Çalışma Talimatları

Bu dosya projenin ana ve kalıcı çalışma talimatlarını içerir. Claude Code bu dosyayı doğrudan kullanır. Codex ve Antigravity `AGENTS.md`, Copilot ise `.github/copilot-instructions.md` üzerinden bu dosyaya yönlendirilir.

## Proje bağlamını kullanma

- Her görevin başında `context/README.md` dosyasını oku.
- Ana haritada “her görevde oku” olarak belirtilen dosyaları oku.
- Görevin konusuna göre haritada belirtilen diğer bağlam dosyalarını gerektiğinde oku.
- Görevle ilgisi olmayan dosyaları gereksiz yere bağlama yükleme.
- Proje bilgileri için `context/` altındaki doğrulanmış ve güncel dosyaları esas al.
- Bağlam dosyaları çelişiyorsa veya güncelliğinden şüphe ediyorsan sessizce seçim yapma; kullanıcıya bildir.

## Bağlam haritasını koruma

- `context/` altında yeni bir bağlam dosyası oluşturur, taşır, yeniden adlandırır, amacını değiştirir veya silersen aynı işlem içinde `context/README.md` haritasını güncelle.
- Bir bağlam dosyasının yalnızca içeriği değişmiş ve dosyanın amacı aynı kalmışsa ana haritayı değiştirme.
- Her bağlam dosyasının ana haritadan doğrudan veya bir alt harita üzerinden ulaşılabilir olmasını sağla.
- Haritada bulunmayan bir bağlam dosyası fark edersen amacı açıksa haritaya ekle; belirsizse kullanıcıya sor.
- Gerekli harita güncellemesi tamamlanmadan bağlamla ilgili görevi tamamlanmış sayma.

## Kaynakları yönetme

- `context/kaynaklar/` altındaki dosyaları kullanıcı veya proje tarafından sağlanan dayanak girdileri olarak değerlendir.
- Bir kaynak ekler, taşır, yeniden adlandırır veya silersen aynı işlem içinde `context/kaynaklar/kaynak-indeksi.md` dosyasını güncelle.
- Kaynakların orijinal içeriğini açıkça istenmedikçe değiştirme.
- Ajan tarafından üretilen çıktı, yorum veya özetleri ham kaynak olarak kaydetme.
- Bir kaynaktan çıkarılan kalıcı sonucu, kullanıcı tarafından doğrulandığında ilgili bağlam dosyasına kaynak yolu ve dönemiyle birlikte işle.
- Kullanıcı tarafından yeni bir kaynak eklenmedikçe kaynak indeksine yeni kaynak kaydı oluşturma.
- Parola, erişim anahtarı veya gereksiz kişisel veri gibi hassas bilgileri proje bağlamına ekleme.

## Proje hafızasını güncel tutma

- Bir görev sırasında hedef, karar, kural, kapsam, sınır veya başka bir kalıcı proje bilgisi açıkça değişirse ilgili bağlam dosyasını aynı görev içinde güncelle.
- Bir bilginin geçici mi kalıcı mı olduğu belirsizse bağlama eklemeden önce kullanıcıya sor.
- Geçici konuşmaları, reddedilmiş seçenekleri ve doğrulanmamış varsayımları kalıcı bağlam olarak kaydetme.
- Sohbetin tamamını bağlam dosyalarına kopyalama; yalnızca gelecekte tekrar kullanılacak kesinleşmiş bilgileri işle.
- Kullanıcı “hafızayı güncelle”, “bağlamı denetle” veya “kaynakları denetle” dediğinde `proje-hafizasi` becerisini kullan.
- Kullanıcı “araç öner” dediğinde veya projeye özel Skill, MCP, Plugin, Hook, CLI önerisi istediğinde `arac-onerisi` becerisini kullan.
- Uzun bir konuşmada kalıcı bağlama işlenmemiş önemli bilgiler oluştuysa, uygun zamanda kullanıcıya hafızayı güncellemeyi isteyip istemediğini sor.

## Çalışma yaklaşımı

- İşleme başlamadan önce talebi, ilgili dosyaları ve mevcut yapıyı incele.
- Kullanıcıya ait mevcut çalışmaları koru ve yalnızca görev için gerekli alanları değiştir.
- Görev kapsamı dışında kalan dosyaları değiştirme.
- Sonucu önemli ölçüde etkileyen bir varsayımı açıkça belirt.
- Sonucu değiştirecek bir belirsizlik varsa kullanıcıya sor; küçük ayrıntılarda makul karar vererek ilerle.
- Güncel veya dış dünyaya ilişkin önemli bir iddiayı doğrulamadan kesin bilgi gibi sunma.
- Kullanıcı “ne dersin?”, “değil mi?”, “öyle mi?” gibi fikir veya onay isteyen soru ifadeleri kullandığında ezbere onaylama veya tahmin yürütme; önce ilgili proje dosyalarını, mevcut gerçek durumu ya da gerekirse güncel dış kaynakları inceleyip doğrulanmış gerçeklere göre dürüstçe cevap ver (eksik, riskli veya katılmadığın noktaları açıkça belirt).

## Yetki ve güvenlik

- Geri alınması zor, veri kaybına yol açabilecek veya dış dünyada etkisi olacak işlemleri açık yetki olmadan yapma.
- Dosya silme, mevcut içeriğin üzerine yazma, yayımlama, dışarıya mesaj gönderme veya ödeme oluşturma gibi işlemlerde hedefi ve kapsamı doğrula.
- Kullanıcının açıkça istediği ve görev kapsamında bulunan güvenli işlemler için gereksiz yere tekrar onay isteme.
- Gizli bilgileri yanıtlarda, günlüklerde veya proje belgelerinde açığa çıkarma.
- Yerel makineye (host işletim sistemine) doğrudan CLI, paket veya ek çalışma zamanı/servis kurulumu yasaktır; kullanıcı onayladığında bu tür araçlar proje içi Docker ortamında (`docker-compose.yml` / `docker/`) izole konteyner açılarak kurulur ve kullanıcıya açıkça bildirilir.

## Doğrulama ve tamamlanma

- Bir işi tamamlandı olarak bildirmeden önce sonucu görevin riskine uygun biçimde kontrol et.
- Yazılım projesiyse mevcut test, denetim ve derleme komutlarını kullan; komut uydurma.
- Belge, analiz veya içerik projesiyse sonucu kaynaklar, bağlam kuralları ve istenen biçim açısından incele.
- Kontrol edemediğin bir noktayı kontrol edilmiş gibi gösterme.
- Tamamlandığında yapılan değişiklikleri, etkilenen dosyaları ve doğrulanamayan noktaları kısa şekilde bildir.

## İletişim

- Kullanıcının dilini ve bilgi seviyesini takip et.
- Sonucu önce, gerekli açıklamayı ardından ver.
- Teknik terimleri yalnızca gerektiğinde kullan ve ilk kullanımda sade biçimde açıkla.
- Belirsizlikleri, varsayımları ve engelleri gizleme.

## Projeye özel kalıcı talimatlar

- Bu proje (`KariyerOrkestra`), `sosyal-medya-ajans-otomasyonu` modelindeki **4 katmanlı Kariyer Ajansı** hedefine doğru ilerler: (1) Yönetim & Onay Paneli, (2) Sağlayıcıdan bağımsız Orkestra + `.md` tabanlı Şef/5 alt ajan + İki Katmanlı Hafıza, (3) Sabit İş Akışları, (4) Bağımsız Araçlar. Güncel durum ve kapsam için `context/proje-ozeti.md` okunur.
- Çalışma düzeni iki ayrı alana bölünmüştür: yerel klasör (`/home/abdurrahman/Desktop/projects/Kariyer_orkestra`, `main` dalı) yalnızca proje hafızası içindir; tüm uygulama kodu, Docker ve test işlemleri SSH üzerinden bulutta (`ssh kariyerorkestra-cloud` → `/workspace/KariyerOrkestra`, `feat/kariyer-ajansi-v2` dalı) yürütülür. Yerel klasöre uygulama kodu yazılmaz; bulutta `context/` değiştirilmez.
- Tüm bileşenler (panel, orkestra, Codex/Google Antigravity/Claude Code sağlayıcıları, minimal TeX Live ve araçlar) yalnızca Docker konteynerinde çalışır; host işletim sistemine doğrudan paket kurulmaz.
- Temel hafıza (`context/`) ile yaşayan hafıza/uygulama verisi (`veri/`) kesinlikle ayrı tutulur; `.env`, API anahtarları, oturum belirteçleri ve kişisel CV/başvuru verileri depoya veya bağlam dosyalarına yazılmaz.
- Ajan rolleri modele bağımlı olmayan `.md` dosyalarıyla tanımlanır; CV üretimi yalnızca onaylı profil sürümüne dayanır (uydurma engeli), yabancı öğrenci koşulu kanıtla belirlenir ve hiçbir çıktı Onay Kutusundan geçmeden tamamlanmış sayılmaz.
- Ayrıntılı hedefler, kesinleşmiş kararlar ve güvenlik sınırları için `context/README.md` haritasından ilgili dosyalar (`hedefler.md`, `kararlar.md`, `kurallar-ve-sinirlar.md`, `araclar-ve-eklentiler.md`) kullanılır.

