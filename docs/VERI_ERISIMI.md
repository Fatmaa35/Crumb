# Veri erişimi: ne izinli, ne değil

Son kontrol: 12 Aralık 2026. Koşullar değişebilir; projeyi yayımlamadan önce tekrar oku.

## marketfiyati.org.tr: otomatik toplama yok

**Sonuç: siteden fiyat çekmiyoruz.** Yazılı izin gelirse bu karar yeniden açılır.

- **Kim işletiyor:** Site TÜBİTAK BİLGEM'e ait. Altbilgide "© 2026 Tübitak Bilgem" yazıyor; Sanayi ve Teknoloji Bakanlığı ile TÜBİTAK logoları var, Ticaret Bakanlığı ve TCMB "destekleriyle" olarak geçiyor.
- **Kullanım Koşulları** (sitede "Kullanım Koşulları" sayfası, yayım tarihi 1 Temmuz 2024): içeriğin "TÜBİTAK BİLGEM'İN yazılı izni olmaksızın fiziki veya elektronik herhangi bir ortamda kopyalanmayacak, işlenmeyecek, yeniden üretilmeyecek, çoğaltılmayacak ya da herhangi bir şekilde kullanılmayacak" olduğunu söylüyor. Kullanıcı, erişilebilir bilgileri "ticari amaçlarla veya herhangi başka bir sebeple" yazılı izinsiz kullanmamayı kabul ediyor. Fiyatları her gün saklayıp geçmiş seri oluşturmak tam olarak kopyalama ve işleme demek.
- **robots.txt** yalnız `/404` yolunu kapatıyor, geri kalanına tarayıcı erişimine izin veriyor ve bir site haritası gösteriyor. Bu, arama motorlarının sayfaları dizine eklemesi içindir; kullanım koşullarındaki yasağı kaldırmaz.
- **Açık API:** Belgelenmiş, herkese açık bir API bulunamadı. SSS'ye göre zincir marketler fiyatları BİLGEM'in "Fiyat Açık Veri Platformu"na gönderiyor. TÜBİTAK'ın 11 Şubat 2025 haberine göre temizlenmiş veri CimriMarkette ve MarketTamam uygulamalarıyla paylaşılıyor. Bireylerin ya da araştırmacıların bu platforma nasıl başvuracağına dair bir bilgi bulunamadı.
- **İletişim** (site altbilgisi): marketfiyati.iletisim@tubitak.gov.tr ve mavp@sanayi.gov.tr.
- GitHub'da siteyi sorgulayan gayriresmî araçlar var (ör. yibudak/marketfiyati_mcp). Bunların var olması kullanımın izinli olduğunu göstermez; bu projede kullanılmıyor.

## TCMB EVDS: izinli

- EVDS verisi ücretsiz. Web servisi için EVDS'ye üye olup profil sayfasından API anahtarı alınıyor.
- EVDS kullanım koşullarına göre üçüncü kişiler veriyi **kaynak göstererek** kullanabilir ve yayımlayabilir. TCMB sorgu sayısı gibi teknik sınırlar koyabilir; aşırı sorgu yasak. Bu proje ayda bir kez, tek seri çektiği için sınırın çok altında.
- EVDS 2026 başında yenilendi (EVDS 3, evds3.tcmb.gov.tr). Bir açık kaynak istemci yeni servis adresini `https://evds3.tcmb.gov.tr/igmevdsms-dis/` olarak kullanıyor. İstek biçimi EVDS 2 kılavuzuna dayanıyor. **İlk canlı çalıştırmada doğrulanmalı**: bu geliştirme ortamından EVDS'ye bağlanılamadı.
- **TÜİK 2026 değişikliği:** Ocak 2026'dan itibaren TÜFE 2025=100 bazına ve COICOP 2018 sınıflamasına geçti. Bir açık kaynak projenin notuna göre eski gıda serisi 2026-01'de bitiyor, yeni seriler `TP.TUKFIY2025.*` adıyla geliyor. Yeni gıda serisinin tam kodu doğrulanmadı; EVDS'de aratıp `GIDA_SERI_KODU` olarak verilmeli. 2026 öncesiyle karşılaştırmak gerekirse `endeks.zincirle` iki seriyi birleştirir.

## Market siteleri (12 Aralık 2026'da okundu)

Kural: robots.txt tek başına izin değildir. Her sitenin kullanım koşulları da okundu; otomatik erişimi ya da içeriği saklamayı yasaklayan siteden veri toplanmıyor.

| Site | Kullanım koşulları | robots.txt | Karar |
|---|---|---|---|
| Migros (migros.com.tr) | "Kullanım Koşulları ve Gizlilik": içeriğe erişmek ya da kopyalamak için "deep-link", "page-scrape", "robot", "spider" veya başka otomatik araç kullanılamaz; içerik önceden açık onay olmadan kopyalanamaz | `/arama` kapalı, ürün sayfaları açık | **Toplanmıyor** |
| A101 (a101.com.tr) | Üyelik Sözleşmesi m. 4.18: otomatik cihaz, program, algoritma ya da metodoloji ile içerik alınamaz; m. 4.12: içerik hiçbir amaçla kopyalanamaz | `/arama?` ve filtre adresleri kapalı | **Toplanmıyor.** Sözleşme üyeler için yazılmış, ama yasağın amacı açık |
| BİM (bim.com.tr) | "Kullanım Şartları": site, içerik ve veritabanı BİM'in yazılı izni olmadan kopyalanamaz, saklanamaz, çoğaltılamaz; yalnız kişisel görüntüleme serbest | Genel olarak açık; ama bilinen yapay zekâ botları engelli, `ai-train=no` sinyali var | **Toplanmıyor.** Ayrıca sitede yalnız haftalık aktüel ürün fiyatları var, sepet için temsilî değil |
| ŞOK (sokmarket.com.tr) | "Kullanım Koşulları" ve "Yasal Uyarı" sayfalarında otomatik erişim ya da kopyalama yasağı yok; yalnız "Tüm hakkı saklıdır" notu var | Yalnız `/arama` kapalı; ürün sayfaları açık | **Sınırlı toplama** (aşağıdaki kurallarla) |

**ŞOK için kurallar** (`backend/sepet/toplayici/`):
- Yalnız kullanıcının elle eklediği ürün sayfaları okunur. Kategori ya da arama taranmaz.
- Her okumadan önce robots.txt'ye bakılır; izin yoksa okunmaz.
- İstekler arasında en az 5 saniye beklenir, tek seferde en çok 40 ürün okunur, aynı gün aynı ürün ikinci kez okunmaz.
- İstemci kendini tanıtır (`TOPLAYICI_KIMLIGI`). Giriş yapılmaz, çerez saklanmaz.
- Site 403, 429 ya da 503 dönerse o günün toplaması hemen durur, yeniden denenmez.
- Toplanan fiyatlar yeniden yayımlanmaz; yalnız endeks hesabında kullanılır.
- ŞOK koşullarını değiştirir ve otomatik erişimi yasaklarsa toplayıcı kullanılmamalı. Koşullar ara sıra yeniden okunmalı.

## Kamu fiyat verisi

| Kaynak | Lisans | Karar |
|---|---|---|
| İzmir Büyükşehir Belediyesi, Sebze ve Meyve Hal Fiyatları (acikveri.bizizmir.com) | CC BY 4.0: kopyalama, işleme, ticari kullanım serbest; atıf zorunlu | **Kullanılıyor.** CKAN `datastore_search` API'si. "Güncel" kaynak: `6457c22a-7eb5-47ec-959f-ae23eb29d502`; yıllık arşivler ayrı kaynaklar (2024: `71ab2fea-…`, 2025: `1e5fd494-…`) |
| İBB açık veri (data.ibb.gov.tr) | — | Aramada yalnız hal **tonaj** veri setine rastlandı; fiyat seti doğrulanmadı |
| TÜİK, TCMB EVDS | Kaynak gösterilerek serbest | Kullanılıyor (yukarıda) |

Hal fiyatları **toptandır**; markette ödenen fiyat değildir. Bu yüzden ayrı seri olarak, bu notla gösterilir.

## Open Prices: isteğe bağlı gönüllü fiyat serisi (13 Aralık 2026)

Open Prices, Open Food Facts'in fiyat projesi. Fiyatları gönüllüler girer: raf etiketinin ya da fişin fotoğrafını yükleyip barkod ve fiyatı yazarlar. Veri ODbL lisanslıdır. Open Food Facts'in veri kılavuzu kaynağın belirtilmesini ve verinin açık olmayan veriyle birleştirilip yayımlanmamasını istiyor.

Ne kadar veri var? 13 Aralık 2026'da API'de Türk lirası ile girilmiş **31 fiyat** vardı (Temmuz 2024 - Kasım 2026, 15 farklı ilçeden). Bir barkodun iki farklı ayda fiyatı olan tek örnek yoktu. Yani bugün bu kaynaktan aylık bir seri çıkmıyor.

Yine de eklendi, çünkü:
- koşulları otomatik kullanıma izin veriyor ve API herkese açık,
- veri zamanla büyüyebilir; `sepet op-ozet` ne kadar olduğunu her an gösterir,
- seri, az veriyi saklamadan gösteriyor (aşağıda).

Nasıl kullanılıyor:
- Yalnız kullanıcının izleme listesine eklediği barkodlar okunur (`sepet izle-ekle --kaynak open-prices --adres BARKOD`).
- API ülke süzgecini uygulamıyor (denendi: süzgeç verilse de bütün dünyanın fiyatları geliyor). Türkiye fiyatları para birimiyle (`currency=TRY`) seçilir.
- İndirimli olarak işaretlenen fiyatlar alınmaz; aynı gün birden çok fiyat varsa ortalaması alınır.
- Fiyatı giren kişinin kullanıcı adı, kanıt fotoğrafı ve mağaza konumu saklanmaz; yalnız tarih, barkod ve fiyat alınır.
- Seri fişlerden ve ŞOK serisinden ayrıdır, birleştirilmez. ŞOK sayfalarından okunan fiyatlar açık veri olmadığı için Open Prices verisiyle tek bir veri setinde yayımlanmamalı.

Fiyatlar farklı şehir ve marketlerden gelir; aynı barkodun iki fiyatı arasındaki fark, zamandan çok mağaza farkı olabilir. Panel bu yüzden ürün sayısı, fiyat sayısı ve kapsama düşükse uyarı gösterir.

Kendi fiyatlarını Open Prices'a girmek mümkün, ama girilen her fiyat herkese açık olur. Bu projenin çalışması için gerekli değil.

## Açık fiş veri setleri (12 Aralık 2026'da bakıldı)

Amaç: kendi fişler birikene kadar sistemi gerçek fiş verisiyle göstermek.

| Kaynak | İçerik | Lisans | Karar |
|---|---|---|---|
| Viaene, Zenodo [doi:10.5281/zenodo.20846790](https://doi.org/10.5281/zenodo.20846790) | 5 hane (Belçika, Hollanda), Kas 2021 - Şub 2022, 1.709 fiş satırı: ürün, adet, birim ve toplam fiyat, tarih, mağaza, kampanya | CC BY 4.0 | **Demo olarak kullanılıyor** (`data/demo/`) |
| Eurostat HICP (`prc_hicp_midx`) | Belçika gıda ve alkolsüz içecekler endeksi | Kaynak gösterilerek serbest | Demo karşılaştırma serisi |
| Open Food Facts, Open Prices | Gönüllülerin fiş ve raf etiketinden girdiği fiyatlar; tarih, barkod, ülke, kanıt türü (fiş ya da etiket). Günlük döküm | ODbL (görseller CC BY-SA 4.0) | Türkiye'den yalnız 31 fiyat var (12 Ara 2026). Demo için yetersiz. 13 Aralık'ta isteğe bağlı ayrı seri olarak eklendi (aşağıda) |
| Roboflow Universe fiş setleri | Nesne algılama için etiketlenmiş fiş görüntüleri (ör. Türkçe "tarih" alanı kutusu) | Çoğu CC BY 4.0 | Satır satır ürün ve fiyat metni yok. Fiş fotoğrafından okuma özelliği yapılırsa eğitim verisi olarak işe yarayabilir |
| CORD (Clova, Endonezya) | Fiş görüntüsü ve ürün, fiyat etiketleri | CC BY 4.0 | Tarih yok; endeks için kullanılamaz |

Türkiye'den açık lisanslı, tarihli ve satır satır bir fiş veri seti bulunamadı.

## Bu yüzden projenin veri kaynakları

1. **Kendi fişlerin:** CSV ya da form ile. Veri senin; hiçbir koşula takılmaz.
2. **TÜİK gıda endeksi:** EVDS üzerinden, kaynak gösterilerek.
3. **ŞOK raf fiyatları:** izleme listesindeki ürünler, ayrı seri olarak.
4. **İzmir hal fiyatları:** toptan, ayrı seri olarak, CC BY 4.0 atfıyla.
5. **Open Prices gönüllü fiyatları:** izleme listesindeki barkodlar, ayrı seri olarak, ODbL atfıyla. Türkiye'de veri çok az.
6. **marketfiyati:** kullanılmıyor. TÜBİTAK BİLGEM veri ya da API veremeyeceğini yazılı olarak bildirdi (aşağıda).

## İzin isteği ve yanıt

TÜBİTAK BİLGEM'e bu proje için veri kullanım izni soruldu. BİLGEM 14 Aralık 2026'da yazılı olarak marketfiyati verisini ya da bir API'yi veremeyeceğini bildirdi; yanıta göre veri paylaşımı yalnız bakanlıklarla, resmî protokol çerçevesinde yapılıyor. Bu yüzden marketfiyati bu projede kullanılmayacak ve konu kapandı.

Başvuru için hazırlanan taslak:

Kime: marketfiyati.iletisim@tubitak.gov.tr
Konu: marketfiyati.org.tr verisinin ticari olmayan bir öğrenci projesinde kullanımı için izin talebi

> Merhaba,
>
> Ben bir üniversite öğrencisiyim ve kişisel market sepeti enflasyonunu TÜİK gıda endeksiyle karşılaştıran, ticari olmayan, açık kaynak bir portföy projesi geliştiriyorum. Kullanım Koşulları içeriğin yazılı izin olmadan kopyalanmasını ve işlenmesini yasakladığı için siteden otomatik veri toplamadım. Yaklaşık 50-100 temel ürünün günlük fiyatlarını günde bir kez, düşük hızda alıp yalnız bu proje için saklamama yazılı izin verebilir misiniz? Bu mümkün değilse, Fiyat Açık Veri Platformu'na araştırmacıların başvurabileceği bir yol olup olmadığını öğrenmek isterim.
>
> Fatma

## Kaynaklar

- Migros "Kullanım Koşulları ve Gizlilik", A101 "Üyelik Sözleşmesi", BİM "Kullanım Şartları", ŞOK "Kullanım Koşulları" ve "Yasal Uyarı" sayfaları ile dört sitenin robots.txt dosyaları (12 Aralık 2026'da okundu)
- [Viaene grocery receipts, Zenodo](https://doi.org/10.5281/zenodo.20846790) ve [kod deposu](https://github.com/EmiliaViaene/Un-designing-a-Grocery-Prediction-Algorithm)
- [Open Prices veri seti](https://huggingface.co/datasets/openfoodfacts/open-prices) ve [veri kılavuzu](https://github.com/openfoodfacts/open-prices/blob/main/docs/guides/data.md)
- [Open Prices veri kılavuzu (lisans notu)](https://openfoodfacts.github.io/open-prices/guides/data/) ve [API kılavuzu](https://openfoodfacts.github.io/open-prices/guides/API/); API yanıtları 13 Aralık 2026'da okundu
- [Eurostat yeniden kullanım politikası](https://ec.europa.eu/eurostat/about-us/policies/copyright)
- [İzmir BB açık veri lisansı](https://acikveri.bizizmir.com/en/license) ve [hal fiyatları veri seti](https://acikveri.bizizmir.com/en/dataset/sebze-ve-meyve-hal-fiyatlari)

- marketfiyati.org.tr: "Kullanım Koşulları", "Sıkça Sorulan Sorular" sayfaları ve robots.txt (12 Aralık 2026'da okundu)
- [TÜBİTAK, "Zincir Market Fiyatlarına Anında Erişimin Önü Açıldı", 11 Şubat 2025](https://tubitak.gov.tr/tr/haber/zincir-market-fiyatlarina-aninda-erisimin-onu-acildi)
- [EVDS kullanım koşulları](https://evds3.tcmb.gov.tr/igmevdsms-dis/documents/showDocument?docId=18)
- [EVDS yenilenmesine ilişkin basın duyurusu, Ocak 2026](https://www.alomaliye.com/2026/01/26/tcmb-elektronik-veri-dagitim-sisteminin-yenilenmesine-iliskin-basin-duyurusu/)
- [tcmb-py istemcisi (EVDS 3 adresi örneği)](https://github.com/kaymal/tcmb-py)
- [TCMB blog: 2026 TÜFE güncellemeleri](https://www.tcmb.gov.tr/wps/wcm/connect/blog/en/main%20menu/analyses/revisions%20to%20the%202026%20consumer%20price%20index%20and%20their%20implications)
- [EVDS seri kodu değişikliklerine dair üçüncü taraf notu](https://github.com/softdevcan/RL-Trading-Project/pull/5)
