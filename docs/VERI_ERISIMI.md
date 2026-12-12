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

## Bu yüzden projenin veri kaynakları

1. **Kendi fişlerin:** CSV ya da form ile. Veri senin; hiçbir koşula takılmaz.
2. **TÜİK gıda endeksi:** EVDS üzerinden, kaynak gösterilerek.
3. **marketfiyati:** yalnız TÜBİTAK BİLGEM yazılı izin verirse. İzin gelirse yeni bir içe aktarma modülü eklenir; veri modeli (`magaza`, `urun`, gözlemler) buna hazır.

## İzin isteği taslağı (gönderilmedi)

Kime: marketfiyati.iletisim@tubitak.gov.tr
Konu: marketfiyati.org.tr verisinin ticari olmayan bir öğrenci projesinde kullanımı için izin talebi

> Merhaba,
>
> Ben bir üniversite öğrencisiyim ve kişisel market sepeti enflasyonunu TÜİK gıda endeksiyle karşılaştıran, ticari olmayan, açık kaynak bir portföy projesi geliştiriyorum. Kullanım Koşulları içeriğin yazılı izin olmadan kopyalanmasını ve işlenmesini yasakladığı için siteden otomatik veri toplamadım. Yaklaşık 50-100 temel ürünün günlük fiyatlarını günde bir kez, düşük hızda alıp yalnız bu proje için saklamama yazılı izin verebilir misiniz? Bu mümkün değilse, Fiyat Açık Veri Platformu'na araştırmacıların başvurabileceği bir yol olup olmadığını öğrenmek isterim.
>
> Fatma

## Kaynaklar

- marketfiyati.org.tr: "Kullanım Koşulları", "Sıkça Sorulan Sorular" sayfaları ve robots.txt (12 Aralık 2026'da okundu)
- [TÜBİTAK, "Zincir Market Fiyatlarına Anında Erişimin Önü Açıldı", 11 Şubat 2025](https://tubitak.gov.tr/tr/haber/zincir-market-fiyatlarina-aninda-erisimin-onu-acildi)
- [EVDS kullanım koşulları](https://evds3.tcmb.gov.tr/igmevdsms-dis/documents/showDocument?docId=18)
- [EVDS yenilenmesine ilişkin basın duyurusu, Ocak 2026](https://www.alomaliye.com/2026/01/26/tcmb-elektronik-veri-dagitim-sisteminin-yenilenmesine-iliskin-basin-duyurusu/)
- [tcmb-py istemcisi (EVDS 3 adresi örneği)](https://github.com/kaymal/tcmb-py)
- [TCMB blog: 2026 TÜFE güncellemeleri](https://www.tcmb.gov.tr/wps/wcm/connect/blog/en/main%20menu/analyses/revisions%20to%20the%202026%20consumer%20price%20index%20and%20their%20implications)
- [EVDS seri kodu değişikliklerine dair üçüncü taraf notu](https://github.com/softdevcan/RL-Trading-Project/pull/5)
