# Tasarım: kişisel sepet enflasyonu takipçisi

## 1. Problem

TÜİK'in gıda enflasyonu ortalama bir hanenin sepetini ölçer. Senin sepetin farklıdır: başka ürünler, başka marketler, başka paket boyları. Bu proje "**benim** aldıklarım ne kadar pahalandı ve bu resmî rakamdan farklı mı?" sorusunu kendi fişlerinden, dürüst bir yöntemle cevaplar.

## 2. Veri erişimi

Ayrıntı: [VERI_ERISIMI.md](VERI_ERISIMI.md). Kısaca: marketfiyati.org.tr'nin koşulları yazılı izinsiz kopyalamayı ve işlemeyi yasaklıyor, bu yüzden oradan veri çekilmiyor. Kaynaklar: kullanıcının fişleri ve TCMB EVDS üzerinden TÜİK gıda endeksi. İsteğe bağlı ve ayrı seriler: ŞOK raf fiyatı, İzmir hal fiyatı, Open Prices gönüllü fiyatları.

## 3. Gereksinimler

**İşlevsel**

| No | Gereksinim | MVP |
|---|---|---|
| G1 | Kullanıcı fiş satırı girer: ürün, birim (kg/l/adet), paket sayısı, paket içeriği, tutar, tarih, market | ✓ form ve CSV |
| G2 | Sistem her satırdan birim fiyat çıkarır (TL/kg, TL/l, TL/adet) | ✓ |
| G3 | Aylık kişisel sepet endeksi, aylık ve yıllık değişim | ✓ |
| G4 | TÜİK gıda endeksi EVDS'den çekilir ve aynı baza getirilir | ✓ |
| G5 | Her ay için "kapsama" gösterilir: sepet ağırlığının gerçekten fişte görülen payı | ✓ |
| G6 | Ürün bazında katkı ("bu ay enflasyonu en çok ne sürükledi") | sonraki |
| G7 | Küçülmeflasyon uyarısı: paket küçüldü ama birim fiyat arttı | sonraki |
| G8 | Fiş fotoğrafından satır okuma | sonraki |

**İşlevsel olmayan**

- Hesap tekrarlanabilir olmalı: aynı veriyle her zaman aynı sonuç. Hesap çekirdeği veritabanından bağımsız ve birim testli.
- İçe aktarma ya hep ya hiç: hatalı bir CSV satırı yarım yükleme bırakmaz, satır numarasıyla hata verir.
- Resmî seriyi tekrar çekmek güvenli: aynı ay üzerine yazar, çoğaltmaz.
- Kaynak gösterimi: arayüz resmî verinin kaynağını (TÜİK, TCMB EVDS) yazar.
- Tek öğrenci tarafından bitirilebilir: az bağımlılık, az parça.

## 4. Kapsam

**MVP (bu iskelette çalışıyor):** CSV ve form ile fiş girişi, birim fiyat, kişisel endeks, EVDS istemcisi, karşılaştırma API'si, panel, testler, CI.

**Sonraki adımlar, önerilen sırayla:**
1. Gerçek veri: 2-3 ay kendi fişlerini gir, EVDS anahtarını al, gıda seri kodunu doğrula.
2. Çok satırlı fiş formu ve ürün adı otomatik tamamlama (aynı ürünün farklı adlarla girilmesini önler).
3. Karşılaştırmayı yalnız gıda kategorileriyle yapma ve fiş girişinde uç değer uyarısı.
4. G6 ürün katkısı ve G7 küçülmeflasyon.
5. Alembic ile şema göçleri (şema oturunca).
6. G8 fiş fotoğrafı (OCR) ve stretch işler.

**Eklendi (ek seriler):** ŞOK raf fiyatı ve İzmir hal fiyatı toplayıcıları, `/seriler` ucu, paneldeki "Ek fiyat serileri" bölümü. Hangi sitenin neden dışarıda kaldığı: `VERI_ERISIMI.md`.

**Kapsam dışı:** çok kullanıcılı hesaplar, kimlik doğrulama, mobil uygulama, marketfiyati'den toplama (izin gelmedikçe), kullanım koşulları otomatik erişimi yasaklayan sitelerden toplama (Migros, A101, BİM).

## 5. Mimari

```
 Fiş CSV / form ──► FastAPI (/fisler) ──┐
                                        ▼
 EVDS (aylık, cron) ──► sepet evds-cek ──► PostgreSQL
                                        │
                     servis.py ◄────────┘
                        │  (DB'den düz veri)
                        ▼
                     endeks.py  (saf hesap, birim testli)
                        │
                        ▼
              FastAPI (/pano, /endeks, /fisler) ◄── /api vekili ◄── Next.js panel (PWA)
              sepet rapor (terminal)                               │
                                                   telefonda: service worker (kabuk),
                                                   IndexedDB (bekleyen fişler ve fotoğraflar)
```

- `backend/sepet/endeks.py`: hesap çekirdeği. Veritabanı, ağ ya da çerçeve bilmez.
- `servis.py`: veritabanı ile çekirdek arasındaki ince katman. API ve komut satırı aynı fonksiyonları kullanır.
- `api.py`: HTTP uçları. `cli.py`: kurulum, içe aktarma, EVDS çekme, rapor.
- `evds.py`: EVDS istemcisi. Ağ katmanı testlerde sahte yanıtla değiştirilir.
- `hesap.py`: hesaplar, parola özeti, giriş anahtarları. `pano.py`: pano hesapları (kategori kırılımı, ürün değişimleri, aylık harcama). `kategoriler.py`: ürün adından kategori tahmini.
- `frontend/`: Next.js, telefona yüklenebilir (PWA). Sayfalar tarayıcıda çalışır; istekler aynı adresteki `/api` yoluna gider ve Next.js bunları API'ye iletir. Giriş anahtarı tarayıcıda saklanır ve her isteğe eklenir.

**Zamanlanmış iş:** Fiyat toplanmadığı için tek düzenli iş, resmî serinin ayda bir güncellenmesi. TÜİK verisi her ayın 3'ünde açıklanır; ayın 4'ünde çalışan bir cron satırı yeterli ([KULLANIM.md](KULLANIM.md#aylık-güncelleme)). Ayrı bir zamanlayıcı servisi kurulmadı.

## 6. Veri modeli

```
kullanici(id, ad UNIQUE, parola_ozeti, olusturma)
giris_anahtari(ozet PK, kullanici_id → kullanici, son_gecerlilik)
magaza(id, zincir, sube)                       UNIQUE(zincir, sube)
urun(id, ad UNIQUE, birim ∈ {kg,l,adet}, kategori)
fis(id, tarih, magaza_id → magaza, kaynak, kullanici_id → kullanici, eklenme)
fis_satiri(id, fis_id → fis, urun_id → urun,
           adet > 0, paket_miktari > 0, tutar ≥ 0)
resmi_seri(kod PK, ad, kaynak)
resmi_gozlem(seri_kod → resmi_seri, ay, deger)  PK(seri_kod, ay)
izlenen_urun(id, kaynak ∈ {sok, izmir-hal}, dis_kimlik, ad, birim, paket_miktari)
                                                UNIQUE(kaynak, dis_kimlik)
fiyat_gozlemi(izlenen_id → izlenen_urun, tarih, fiyat, birim_fiyat)
                                                PK(izlenen_id, tarih)
```

Dış fiyatlar fiş tablolarıyla hiçbir bağ kurmaz. Bu bilerek yapıldı: raf ya da hal fiyatı yanlışlıkla kişisel endekse giremez.

Birim fiyat saklanmaz, `tutar / (adet × paket_miktari)` olarak hesaplanır. Böylece ham veri tek doğruluk kaynağı kalır. Tutarlar `Numeric` tutulur, kayan nokta hatası veritabanına girmez.

## 7. Hesap yöntemi

1. **Birim fiyat:** 3 paket × 0,5 kg makarna için 90 TL → 60 TL/kg.
2. **Ayın fiyatı:** Ürünün o aydaki birim fiyatlarının **medyanı**. Tek bir indirim ya da hatalı giriş sonucu bozmaz.
3. **Eksik ay:** Ürün o ay alınmadıysa son fiyat en çok 3 ay ileri taşınır (`EN_COK_TASIMA_AY`). Taşınan fiyat kapsama oranını düşürür, böylece görünür kalır.
4. **Ağırlıklar:** Her ürünün toplam harcama içindeki payı.
5. **Aylık bağ:** İki ayda da fiyatı olan ürünlerin fiyat oranlarının ağırlıklı ortalaması (Laspeyres tipi). Ağırlıklar bu ürünler arasında yeniden ölçeklenir.
6. **Endeks:** Bağlar çarpılarak zincirlenir, ilk ay = 100.
7. **Karşılaştırma:** Resmî seri de kişisel serinin ilk ayı = 100 olacak şekilde ölçeklenir. Yıllık değişim 12 ay öncesine göre hesaplanır.

Her adımın el hesabıyla doğrulanmış testi `backend/tests/test_endeks.py` içinde.

**Ek seriler (raf, hal):** Aynı yöntem (aylık medyan, en çok 3 ay taşıma, zincirleme) kullanılır, iki farkla: ürünler **eşit ağırlıklıdır** ve birim fiyat `fiyat / paket_miktari` olarak kayıt anında hesaplanır. Seri, mümkünse kişisel serinin ilk ayı = 100 olacak şekilde ölçeklenir; o ayda veri yoksa kendi ilk ayı = 100 kalır ve bu, yanıttaki `baz` alanında yazar.

## 8. Kararlar ve nedenleri

| No | Karar | Neden | Bedeli |
|---|---|---|---|
| K1 | marketfiyati'den veri çekilmiyor | Kullanım koşulları yazılı izinsiz kopyalamayı yasaklıyor | Geçmiş fiyat serisi yalnız kendi fişlerinden geliyor |
| K2 | İlk sürümde tek kullanıcı ve kimlik doğrulama yoktu; Aralık 2026'da hesaplar eklendi (K21) | Panel telefondan ve birden çok kişi tarafından kullanılınca her kişinin kendi fişlerini görmesi gerekti | Eski veritabanındaki fişler sahipsiz kalır, `sepet sahiplen` ile bir hesaba bağlanır |
| K3 | Hesap çekirdeği saf Python | Yöntem projenin kalbi; çerçeveden bağımsız test edilmeli | Servis katmanında küçük bir veri dönüşümü |
| K4 | Medyan + en çok 3 ay taşıma | Fiş verisi seyrek ve gürültülü | Uzun aradan sonra gelen fiyat artışı tek aya yığılır |
| K5 | Ağırlıklar tüm geçmiş harcamadan | Az veriyle bile çalışır, anlaşılır | Sonradan eklenen harcama geçmiş ağırlıkları değiştirir. Veri biriktikçe "önceki yılın harcaması" ağırlığına geçilebilir (TÜİK'in yaptığı gibi) |
| K6 | Market farkı ayrıştırılmıyor | MVP sadeliği | Bir ay pahalı markete gitmek enflasyon gibi görünür. Çözüm: ürün × market eşleştirmesi (sonraki adım) |
| K7 | Şema `create_all` ile kuruluyor, Alembic sonra | İlk haftalarda şema değişecek; göç dosyaları erken bakım yükü | Şema değişince yerel veritabanı yeniden kurulmalı |
| K8 | Grafik için kütüphane yok, düz SVG | Birkaç grafik için bağımlılık eklemeye değmez | Üzerine gelince değer görme gibi etkileşimler elle yazıldı |
| K9 | API testleri SQLite, uçtan uca çalıştırma PostgreSQL | Testler hızlı ve kurulum gerektirmeden CI'da çalışır | SQLite'ın PostgreSQL'den farklı davrandığı yerler testte yakalanmaz; README'deki uçtan uca adım bunu kapatır |
| K10 | Resmî seri kodu ayarda | TÜİK 2026'da baz yılını ve kodları değiştirdi; kod sabitlenirse sessizce bozulur | İlk kurulumda kodu bir kez aramak gerekiyor |
| K11 | Raf ve hal fiyatları ayrı tablolarda, ayrı seri | Kullanıcıya dürüst olmak: ödediği fiyatla rafta görülen fiyat ya da toptan fiyat aynı şey değil | Panelde üç seri yan yana durur, tek bir "gerçek enflasyon" rakamı yok |
| K12 | Ek seriler eşit ağırlıklı | İzlenen raf ürünleri kullanıcının harcamasıyla eşleşmiyor; uydurma ağırlık vermek yanıltır | Ek seri, kişisel sepetin bileşimini yansıtmaz |
| K13 | Fiyat belirsizse kayıt yok | Sayfada eski fiyat + kampanya fiyatı gibi iki değer varsa tahmin yürütmek yanlış veri üretir | Bazı günler boş kalır; taşıma kuralı bunu kapatır |
| K14 | Toplayıcı kategori taramıyor | Kullanım koşullarına ve siteye saygı; az ve seçilmiş ürün yeterli | Ürün listesini kullanıcı elle kuruyor |
| K15 | Demo için Türkiye dışı açık fiş verisi | Türkiye'den açık lisanslı, tarihli ve satır satır fiş verisi bulunamadı (Aralık 2026). Roboflow'da bakılan fiş setleri nesne algılama için etiketlenmiş fiş görüntüleri (ör. tarih alanının kutusu), ürün ve fiyat metni yok; CORD gibi OCR setlerinde tarih yok; Open Prices'ta (ODbL) Türkiye'den yalnız 31 fiyat var | Demo euro ve 2021-2022 fiyatlarıyla; Türkiye için sonuç çıkarılamaz. Demo ayrı veritabanında tutulur, karşılaştırma aynı ülkenin resmî serisiyle (Eurostat) yapılır |
| K16 | Ek seriler az veri uyarısıyla gelir | Az ürün ya da düşük kapsamayla hesaplanan bir endeks, yanıltıcı biçimde kesin görünür | Uyarı koşulları basit eşikler (5 ürün, %50 kapsama); istatistiksel bir güven aralığı değil |
| K17 | Fiş CSV'si yeniden yüklenince kayıtlı fişler atlanır | Aynı dosyayı iki kez yüklemek harcama ağırlıklarını ikiye katlar | Aynı gün, aynı mağazada aynı ürün ve tutarlarla gerçekten iki fiş varsa `--tekrar` gerekir |
| K18 | Fiş fotoğrafı yerelde RapidOCR ile okunur, YOLO kullanılmaz | Fiş görüntüsü kişisel veridir, dış servise gitmemeli. RapidOCR (Apache 2.0) Türkçeyi kapsayan PP-OCRv6 modelini paketle getirir, internetsiz çalışır. Bölge bulma bu modelin içinde var; YOLO yalnız bölge bulur, metni okumaz | İlk okuma kurulumu ~100 MB bağımlılık ekler (`.[ocr]`, isteğe bağlı) |
| K19 | Okunan fiş onaysız kaydedilmez | OCR hatası sessizce endekse girerse fark edilmez. Satır toplamı fişteki TOPLAM ile karşılaştırılır ve tutmazsa ekran uyarır | Her fiş için bir onay dokunuşu gerekir |
| K20 | Okunan ad kayıtlı ürün adına benziyorsa o ad kullanılır | Endeks ürünü adından tanır; OCR'ın tek harf hatası yeni bir ürün yaratırsa o ürünün geçmişi kopar | Çok benzer iki farklı ürün yanlış eşleşebilir; eşik yüksek (%85) ve ekran fişteki adı da gösterir |
| K21 | Hesap: kullanıcı adı ve parola, sunucuda tutulur | E-posta ya da dış kimlik servisi gerektirmez, internetsiz çalışır. Parola scrypt ile tuzlanıp özetlenir; giriş anahtarı rastgeledir ve veritabanında yalnız SHA-256 özeti durur, 30 gün geçerlidir. 15 dakikada 5 yanlış denemeden sonra giriş geçici olarak durur | Unutulan parola için henüz sıfırlama yolu yok; deneme sınırı bellekte tutulur, sunucu yeniden başlayınca sıfırlanır |
| K22 | Fişler kişiye ait, ürün tablosu ortak | Aynı ürünün tek adla tutulması eşleştirmeyi kolaylaştırır; endeks, ağırlıklar, öneriler ve pano yalnız kişinin fişlerinden hesaplanır | Bir kişinin ürün adı başkasının öneri listesinde görünmez ama veritabanında ortaktır |
| K23 | Panel API'ye kendi `/api` yolundan ulaşır | Telefondan, HTTPS'ten ya da başka bir adresten açıldığında da aynı çalışır; tarayıcının karışık içerik ve CORS engellerine takılmaz; API portunu ağa açmak gerekmez | Next.js sunucusu her isteği bir kez daha iletir |
| K24 | Service worker yalnız uygulama kabuğunu saklar | Kişisel veri (fişler, pano) paylaşılan önbelleğe yazılmamalı. Pano son kopyası ve bekleyen fişler kişiye göre ayrı tutulur, çıkışta pano kopyası silinir | Çevrimdışı panoda yalnız en son açılan dönem görünür. Yükleme ve çevrimdışı çalışma HTTPS (ya da localhost) gerektirir |
| K25 | Bağlantı yokken fiş ve fotoğraf telefonda bekler | Fiş markette, sunucu evde; bağlantı yok diye girişin kaybolmaması gerekir. Aynı fiş iki kez gönderilirse sunucunun tekrar denetimi (K17) onu atlar | Bekleyen kayıt yalnız o telefonda; telefon değişirse ya da tarayıcı verisi silinirse gider |
| K26 | Kategori, girilmediyse ürün adından tahmin edilir ve veritabanına yazılmaz | Pano kategori kırılımını boş göstermesin; tahminin kalıcı veriye karışmaması gerekir | Tahmin basit anahtar kelime kuralı; yanlış kategoriye düşen ürün olabilir, pano bunu "tahmin" diye belirtir |
| K27 | Ürün değişimi, ürünün ilk ve son alındığı aydaki medyan birim fiyattan | Anlaşılır ve fişte doğrudan karşılığı var | Ara aylardaki iniş çıkış görünmez; en az iki ayda alınmayan ürün listeye girmez |

## 8b. Gizli zam, nerede daha ucuzdu, liste ve bütçe (Aralık 2026)

Uygulamanın adı bu sürümde Crumb oldu; Python paketi, veritabanı tabloları ve `sepet` komutu geriye uyum için aynı kaldı.

**Ortak katman (`eslestirme.py`).** Ürün adı Türkçe karaktersiz büyük harfe katlanır; paket boyu (`500 g`, `1,5 L`, `10'lu`, `6x200 ml`) ve "ADET", "PAKET" gibi gürültü sözcükleri atılarak bir *aile anahtarı* çıkar. Aile anahtarı + birim aynı olan alımlar aynı ürünün farklı boyları sayılır. Dış kaynaklarla eşleşme sözcük benzerliğiyle (Dice; sözcükler eşit, en az 3 harfli önek ya da 4+ harfte %80 benzer sayılır) yapılır, 0,75 altı eşleşme kabul edilmez. Kullanıcı yanlış eşleşmeyi `urun_bagi` tablosuna yazılan elle kayıtla kapatabilir.

**Gizli zam.** Bir ailenin alımları paket boyuna göre dönemlere ayrılır (%3 tolerans). Bir boy geçişi ancak eski boy geçişten sonra hiç, yeni boy geçişten önce hiç görülmediyse küçülme sayılır; böylece iki boyu birlikte alan biri yanlış uyarı almaz. İki tarafın son/ilk üç alımının ortancası karşılaştırılır. Birim fiyat en az %1 arttıysa olay yazılır; paket fiyatı %0,5'ten az değiştiyse "gizli", fazlaysa "kısmen". Tek alımlık taraflar "düşük güven" olarak işaretlenir.

**Nerede daha ucuzdu.** Kendi zincirlerin arasında her alım, aynı ailede ±30 gün içindeki diğer zincirlerin ortanca birim fiyatıyla karşılaştırılır; en az %2 fark sayılır. ŞOK raf ve Open Prices için ±7 gün içindeki en yakın gözlem kullanılır; ŞOK'tan yapılmış bir alım ŞOK rafıyla karşılaştırılmaz. Hal fiyatı toptandır; tasarrufa eklemek yanıltıcı olacağı için yalnız oran gösterilir.

**Liste.** Liste sunucuda tutulmaz: kişinin yazdığı serbest metindir ve markette bağlantı olmadan açılması gerekir. Sunucu öneri ve tahmin verir. Aralık, farklı alım günleri arasındaki farkların ortancasıdır (ortalama, bir kerelik uzun boşluklarla bozulur). Tahminde paketli ürünler için her zamanki paket sayısı bugünkü boyla çarpılır; paket küçüldüyse kişi yine aynı sayıda paket alır. Boyu değişen ya da tartılan ürünlerde ortanca miktar kullanılır.

**Bütçe.** `butce` tablosu kişi başına tek aylık sınır tutar. Ay sonu tahmini `w × bu ayın hızı + (1 − w) × önceki ayların günlük ortalaması`, `w = geçen gün / ayın gün sayısı`. Önceki ay yoksa ilk 7 gün tahmin verilmez. Seviyeler: sınır yok, iyi, dikkat (%80), aşacak (tahmin sınırı geçiyor), aşıldı.

## 9. Bilinen sınırlar

- **Küçük örneklem:** Bir hanenin ayda birkaç fişi istatistiksel olarak gürültülü. Kapsama oranı bunu görünür kılar; düşük kapsamalı aylar dikkatle okunmalı.
- **Ürün eşleme:** Endeks hesabında "Süt 1 L" ile "Süt 1lt" hâlâ farklı ürün sayılır. Yeni özellikler (gizli zam, ucuz yer, liste) aile anahtarıyla bunları birleştirir; endeksin de aynı katmana geçmesi sonraki adım.
- **Gizli zam ve marka:** Aynı adla satılan farklı markalar (ör. iki markanın "Makarna 500 g"si) aynı aile sayılabilir. Fişte marka yazıyorsa ayrılır.
- **Bütçe uyarısı:** Uyarı uygulama açılınca görünür; uygulama kapalıyken telefon bildirimi gönderilmez.
- **Raf fiyatı ödenen fiyat değil:** ŞOK sitesindeki fiyat kampanyalı olabilir, şubeye göre değişebilir. Hal fiyatı toptandır. Open Prices fiyatları farklı şehir ve marketlerden gelir. Hiçbiri "senin enflasyonun" değildir; yalnız bağlam verir.
- **Ekran görüntüleri:** README'deki görüntüler hesaplardan, panodan ve Crumb özelliklerinden önceki panele ait.
- **Kategori farkı:** Kişisel sepette temizlik ürünü varsa TÜİK gıda endeksiyle birebir aynı şeyi ölçmez. Karşılaştırma yalnız gıda kategorileriyle yapılırsa daha adil olur (sonraki adım).

- **Demo verisi:** Açık fiş setindeki hanelerin ülkesi kaynakta yazmıyor; 2 numaralı hanenin Belçika'da olduğu mağaza adlarından tahmin ediliyor. Paket miktarı ürün adından okunuyor; okunamayan ürünler adet sayılıyor. Bu birim fiyatın düzeyini etkiler, aynı ürünün aylar arası değişimini etkilemez.

- **Fiş okuma doğruluğu:** Ölçüm üretilmiş fiş görüntüleriyle yapıldı; açık lisanslı gerçek Türkçe fiş fotoğrafı seti bulunamadı. Buruşmuş, solmuş termal fişlerde doğruluk düşer. Türkçe harflerde (İ/I, Ş/S) hata fiyatlardan daha sık.

## 10. Doğrulanmamış noktalar

- EVDS 3 istek biçimi ve yeni gıda serisinin kodu canlı olarak denenmedi (bu ortamdan EVDS'ye erişilemedi).
- ŞOK ürün sayfasının ham HTML'i görülemedi. Okuyucu önce JSON-LD, sonra `itemprop="price"`, en son sayfa metnindeki tek fiyatı dener. İlk çalıştırma `sepet sok-cek --kuru` ile yapılmalı ve her ürün için okunan fiyat sitedekiyle karşılaştırılmalı.
- Open Prices API'si bu ortamdan doğrudan çağrılamadı; yanıt alanları (product_code, price, price_is_discounted, currency, date, duplicate_of) ve `product_code`, `currency`, `page`, `size` süzgeçleri 13 Aralık 2026.da tarayıcıdan görüldü. İlk çalıştırma `sepet op-cek --kuru` ile yapılmalı.
- İzmir portalının "Güncel" kaynağının alanları 2024 kaynağıyla aynı varsayıldı (TARIH, MAL_ADI, BIRIM, ORTALAMA_UCRET). `sepet hal-cek --kuru` ile doğrulanmalı.

## 11. Benzer çalışma: birtohum/sepet-enflasyonu

12 Aralık 2026'da README'si okundu. Tek zincirin (ŞOK) sitesinden 83 ürünün raf fiyatını GitHub Actions ile her gün topluyor, İzmir Büyükşehir'in hal fiyatı açık verisini (CC BY 4.0) ekliyor, eşit ağırlıklı geometrik ortalama (Jevons) ile günlük zincirliyor ve genel TÜFE ile karşılaştırıyor. Veri toplama Kasım 2026'da başlamış.

| | sepet-enflasyonu | Crumb |
|---|---|---|
| Soru | Markette raf fiyatı ne yaptı? | Benim ödediğim fiyat ne yaptı? |
| Veri | Bir zincirin sitesinden günlük toplama | Kendi fişlerin; ek olarak az sayıda ŞOK ürünü ve İzmir hal fiyatı, ayrı seriler halinde |
| Koşullar | "Yasak bulunamadı" gerekçesiyle topluyor | Dört zincirin koşulları okundu; yalnız yasak olmayan ŞOK'tan, seçilmiş ürünler, yavaş ve kendini tanıtarak |
| Ağırlık | Eşit (Jevons) | Fişlerde kendi harcama payın (Laspeyres); ek serilerde eşit |
| Resmî karşılaştırma | Genel TÜFE | TÜİK gıda endeksi |
| Arayüz | Statik site | API + Next.js panel |

Bu karşılaştırmadan alınan iki ders:
- Onların günlük uç değer kuralı (3 katından fazla artış ya da üçte birden fazla düşüş veri hatası sayılıyor) mantıklı. Fiş girişinde de, ürünün önceki medyanına göre böyle bir sıçrama varsa uyarı göstermek iyi olur (sonraki adım).
- Sepette temizlik ve kişisel bakım gibi gıda dışı ürünler varsa gıda endeksiyle karşılaştırma yanıltır. Karşılaştırmayı yalnız gıda kategorileriyle yapmak öncelik kazanmalı (sonraki adım).
