# Tasarım: kişisel sepet enflasyonu takipçisi

## 1. Problem

TÜİK'in gıda enflasyonu ortalama bir hanenin sepetini ölçer. Senin sepetin farklıdır: başka ürünler, başka marketler, başka paket boyları. Bu proje "**benim** aldıklarım ne kadar pahalandı ve bu resmî rakamdan farklı mı?" sorusunu kendi fişlerinden, dürüst bir yöntemle cevaplar.

## 2. Veri erişimi

Ayrıntı: [VERI_ERISIMI.md](VERI_ERISIMI.md). Kısaca: marketfiyati.org.tr'nin koşulları yazılı izinsiz kopyalamayı ve işlemeyi yasaklıyor, bu yüzden oradan veri çekilmiyor. Kaynaklar: kullanıcının fişleri ve TCMB EVDS üzerinden TÜİK gıda endeksi.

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

**Kapsam dışı:** çok kullanıcılı hesaplar, kimlik doğrulama, mobil uygulama, marketfiyati'den toplama (izin gelmedikçe).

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
              FastAPI (/endeks) ──► Next.js panel
              sepet rapor (terminal)
```

- `backend/sepet/endeks.py`: hesap çekirdeği. Veritabanı, ağ ya da çerçeve bilmez.
- `servis.py`: veritabanı ile çekirdek arasındaki ince katman. API ve komut satırı aynı fonksiyonları kullanır.
- `api.py`: HTTP uçları. `cli.py`: kurulum, içe aktarma, EVDS çekme, rapor.
- `evds.py`: EVDS istemcisi. Ağ katmanı testlerde sahte yanıtla değiştirilir.
- `frontend/`: Next.js. Sunucu tarafında `/endeks`'i okur, grafik ve tablo çizer.

**Zamanlanmış iş:** Fiyat toplanmadığı için tek düzenli iş, resmî serinin ayda bir güncellenmesi. TÜİK verisi her ayın 3'ünde açıklanır; ayın 4'ünde çalışan bir cron satırı yeterli (README). Ayrı bir zamanlayıcı servisi kurulmadı.

## 6. Veri modeli

```
magaza(id, zincir, sube)                       UNIQUE(zincir, sube)
urun(id, ad UNIQUE, birim ∈ {kg,l,adet}, kategori)
fis(id, tarih, magaza_id → magaza, kaynak)
fis_satiri(id, fis_id → fis, urun_id → urun,
           adet > 0, paket_miktari > 0, tutar ≥ 0)
resmi_seri(kod PK, ad, kaynak)
resmi_gozlem(seri_kod → resmi_seri, ay, deger)  PK(seri_kod, ay)
```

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

## 8. Kararlar ve nedenleri

| No | Karar | Neden | Bedeli |
|---|---|---|---|
| K1 | marketfiyati'den veri çekilmiyor | Kullanım koşulları yazılı izinsiz kopyalamayı yasaklıyor | Geçmiş fiyat serisi yalnız kendi fişlerinden geliyor |
| K2 | Tek kullanıcı, kimlik doğrulama yok | Kişisel araç; kimlik doğrulama MVP'ye değer katmadan iş ekler | Herkese açık sunucuya böyle konmamalı |
| K3 | Hesap çekirdeği saf Python | Yöntem projenin kalbi; çerçeveden bağımsız test edilmeli | Servis katmanında küçük bir veri dönüşümü |
| K4 | Medyan + en çok 3 ay taşıma | Fiş verisi seyrek ve gürültülü | Uzun aradan sonra gelen fiyat artışı tek aya yığılır |
| K5 | Ağırlıklar tüm geçmiş harcamadan | Az veriyle bile çalışır, anlaşılır | Sonradan eklenen harcama geçmiş ağırlıkları değiştirir. Veri biriktikçe "önceki yılın harcaması" ağırlığına geçilebilir (TÜİK'in yaptığı gibi) |
| K6 | Market farkı ayrıştırılmıyor | MVP sadeliği | Bir ay pahalı markete gitmek enflasyon gibi görünür. Çözüm: ürün × market eşleştirmesi (sonraki adım) |
| K7 | Şema `create_all` ile kuruluyor, Alembic sonra | İlk haftalarda şema değişecek; göç dosyaları erken bakım yükü | Şema değişince yerel veritabanı yeniden kurulmalı |
| K8 | Grafik için kütüphane yok, düz SVG | Tek grafik için bağımlılık eklemeye değmez | Etkileşim (fareyle değer görme) yok |
| K9 | API testleri SQLite, uçtan uca çalıştırma PostgreSQL | Testler hızlı ve kurulum gerektirmeden CI'da çalışır | SQLite'ın PostgreSQL'den farklı davrandığı yerler testte yakalanmaz; README'deki uçtan uca adım bunu kapatır |
| K10 | Resmî seri kodu ayarda | TÜİK 2026'da baz yılını ve kodları değiştirdi; kod sabitlenirse sessizce bozulur | İlk kurulumda kodu bir kez aramak gerekiyor |

## 9. Bilinen sınırlar

- **Küçük örneklem:** Bir hanenin ayda birkaç fişi istatistiksel olarak gürültülü. Kapsama oranı bunu görünür kılar; düşük kapsamalı aylar dikkatle okunmalı.
- **Ürün eşleme:** "Süt 1 L" ile "Süt 1lt" farklı ürün sayılır. Otomatik tamamlama (sonraki adım) bunu azaltır.
- **Kategori farkı:** Kişisel sepette temizlik ürünü varsa TÜİK gıda endeksiyle birebir aynı şeyi ölçmez. Karşılaştırma yalnız gıda kategorileriyle yapılırsa daha adil olur (sonraki adım).

## 10. Doğrulanmamış noktalar

- EVDS 3 istek biçimi ve yeni gıda serisinin kodu canlı olarak denenmedi (bu ortamdan EVDS'ye erişilemedi).

## 11. Benzer çalışma: birtohum/sepet-enflasyonu

12 Aralık 2026'da README'si okundu. Tek zincirin (ŞOK) sitesinden 83 ürünün raf fiyatını GitHub Actions ile her gün topluyor, İzmir Büyükşehir'in hal fiyatı açık verisini (CC BY 4.0) ekliyor, eşit ağırlıklı geometrik ortalama (Jevons) ile günlük zincirliyor ve genel TÜFE ile karşılaştırıyor. Veri toplama Kasım 2026'da başlamış.

| | sepet-enflasyonu | Sepet Takip |
|---|---|---|
| Soru | Markette raf fiyatı ne yaptı? | Benim ödediğim fiyat ne yaptı? |
| Veri | Bir zincirin sitesinden günlük toplama | Kendi fişlerin |
| Koşullar | "Yasak bulunamadı" gerekçesiyle topluyor | Toplama yok, koşullara bağlı değil |
| Ağırlık | Eşit (Jevons) | Kendi harcama payın (Laspeyres) |
| Resmî karşılaştırma | Genel TÜFE | TÜİK gıda endeksi |
| Arayüz | Statik site | API + Next.js panel |

Bu karşılaştırmadan alınan iki ders:
- Onların günlük uç değer kuralı (3 katından fazla artış ya da üçte birden fazla düşüş veri hatası sayılıyor) mantıklı. Fiş girişinde de, ürünün önceki medyanına göre böyle bir sıçrama varsa uyarı göstermek iyi olur (sonraki adım).
- Sepette temizlik ve kişisel bakım gibi gıda dışı ürünler varsa gıda endeksiyle karşılaştırma yanıltır. Karşılaştırmayı yalnız gıda kategorileriyle yapmak öncelik kazanmalı (sonraki adım).
