# Sepet Takip

Kendi market fişlerinden **kişisel sepet enflasyonunu** hesaplar ve TÜİK'in gıda enflasyonuyla yan yana gösterir.

"Gıda enflasyonu %31 açıklandı, peki benim aldıklarım ne kadar pahalandı?" sorusunun cevabı.

- **Hesap:** Fiş satırlarından birim fiyat (TL/kg, TL/l, TL/adet), aylık medyan fiyat, harcama ağırlıklı zincirleme endeks. Yöntem: [docs/TASARIM.md](docs/TASARIM.md#7-hesap-yöntemi).
- **Dürüst raporlama:** Her ay için "kapsama" gösterilir: sepetin ne kadarı o ay gerçekten fişte görüldü.
- **Veri kaynakları:** Kendi fişlerin (form ya da [CSV şablonu](data/sablon/OKUBENI.md)) ve TCMB EVDS üzerinden TÜİK gıda endeksi. İsteğe bağlı ek seriler: ŞOK raf fiyatı, İzmir hal fiyatı (toptan) ve Open Prices gönüllü fiyatları; kişisel endeksten ayrı, az veri varsa uyarıyla gösterilir. Demo için açık bir fiş veri seti (Belçika, 2021-2022) hazır gelir. marketfiyati.org.tr, Migros, A101 ve BİM'den veri **çekilmiyor**, çünkü kullanım koşulları bunu yasaklıyor. Ayrıntı: [docs/VERI_ERISIMI.md](docs/VERI_ERISIMI.md).

Yığın: Python (FastAPI, SQLAlchemy), PostgreSQL, Next.js.

## Ekran görüntüleri

Kişisel sepet ve karşılaştırma serisi (uydurma örnek veriyle, gerçek fiyat değildir):

![Panel: uydurma örnek veriyle endeks grafiği ve aylık tablo](docs/ekran/panel.png)

| Belçika demosu (gerçek fişler, Eurostat) | Fiş ekleme |
|---|---|
| ![Panel: Belçika fişleri ve Eurostat gıda endeksi](docs/ekran/panel-belcika-demo.png) | ![Fiş satırı ekleme formu](docs/ekran/fis-ekle.png) |

<details>
<summary>API belgeleri (/docs)</summary>

![FastAPI belge sayfası](docs/ekran/api-belgeleri.png)

</details>

## Hızlı başlangıç

Gerekenler: Python 3.11+, Node 20+, Docker (ya da yerel PostgreSQL).

```bash
# 1. Veritabanı
docker compose up -d db

# 2. Arka uç
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.ornek .env
sepet veritabani-kur

# 3. Uydurma örnek veriyle dene (gerçek fiyat değildir, bkz. data/ornek/OKUBENI.md)
sepet fis-yukle ../data/ornek/fisler.csv
sepet resmi-yukle ../data/ornek/resmi_gida_UYDURMA.csv --kod ORNEK.GIDA.UYDURMA --ad "Uydurma gıda serisi"
sepet rapor --seri ORNEK.GIDA.UYDURMA

# 4. API
uvicorn sepet.api:app --reload        # http://localhost:8000/docs

# 5. Panel (ayrı terminal)
cd frontend && npm install && npm run dev   # http://localhost:3000
```

**Windows (PowerShell):** 2. adımda sanal ortamı şöyle aç; diğer komutlar aynıdır. `py -0p` kurulu Python sürümlerini listeler, 3.11 ya da üstünü seç.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

Betik çalıştırma engellenirse önce `Set-ExecutionPolicy -Scope Process RemoteSigned` yaz.

Panel resmî seri olarak `.env` içindeki `GIDA_SERI_KODU` değerini kullanır. Örnek veriyi panelde görmek için geçici olarak `GIDA_SERI_KODU=ORNEK.GIDA.UYDURMA` yaz.

## Açık fiş verisiyle demo

Kendi fişlerin birikene kadar sistemi gerçek fişlerle görmek için açık bir veri seti kullanılabilir: Belçika ve Hollanda'da 5 hanenin 2021-2022 market fişleri ([Zenodo, CC BY 4.0](https://doi.org/10.5281/zenodo.20846790)). Karşılaştırma Eurostat'ın Belçika gıda endeksiyle yapılır. Fiyatlar euro'dur ve Türkiye için anlam taşımaz; ayrıntı [data/demo/OKUBENI.md](data/demo/OKUBENI.md).

```bash
# Demo için ayrı bir veritabanı kullan, kendi verinle karışmasın
createdb -h localhost -U sepet sepet_demo   # ya da: docker compose exec db createdb -U sepet sepet_demo
export DATABASE_URL=postgresql+psycopg://sepet:sepet@localhost:5432/sepet_demo

sepet veritabani-kur
sepet fis-yukle ../data/demo/hane2_fisler.csv
sepet resmi-yukle ../data/demo/eurostat_be_gida_icecek.csv --kod EUROSTAT.BE.CP01 \
  --ad "Belçika HICP gıda ve alkolsüz içecekler" --kaynak "Eurostat prc_hicp_midx, 2015=100"
sepet rapor --seri EUROSTAT.BE.CP01
```

Panelde görmek için API'yi aynı `DATABASE_URL` ile başlat ve `.env` içinde geçici olarak `GIDA_SERI_KODU=EUROSTAT.BE.CP01` yaz. Başka bir haneyi denemek için:

```bash
sepet demo-donustur --girdi ../data/demo/kaynak/viaene_DATA_GROCERIES_H1-5.csv --hane 3 --cikti hane3.csv
```

Beklenen çıktı (2. hane):

```
       Ay   Kişisel   Aylık %  Yıllık %     Resmî   Aylık %  Yıllık %   Kapsama
  2021-11     100.0         -         -     100.0         -      0.32   18%
  2021-12     100.0       0.0         -    100.86      0.86      1.37   34%
  2022-01     100.7       0.7         -    101.54      0.67      2.48   50%
  2022-02    100.69     -0.01         -     102.9      1.34      4.07   24%
```

Kapsama düşük: hane aynı ürünü iki ayda birden az almış. Bu, gerçek fiş verisinin tipik hali ve kapsamanın neden gösterildiğini açıklıyor.

## Gerçek veriye geçiş

Kişisel endeks yalnız senin fişlerinden hesaplanır. TÜİK serisi karşılaştırma içindir; ŞOK, İzmir hal ve Open Prices serileri isteğe bağlıdır ve kişisel endekse hiç karışmaz.

### 1. Temiz bir veritabanıyla başla

Uydurma örnek veriyi ana veritabanına yüklediysen sil:

```bash
docker compose down -v && docker compose up -d db
cd backend && sepet veritabani-kur
```

Demo `sepet_demo` veritabanındaysa ana veritabanına dokunmaz. Demo için terminalde `DATABASE_URL` değiştirdiysen yeni bir terminal aç (ya da `unset DATABASE_URL`) ve `.env` içindeki `GIDA_SERI_KODU` değerini geri al.

### 2. Fişlerini gir

Birkaç fiş için panelde **Fiş ekle** yeter. Çok fiş için şablonu kullan:

```bash
sepet sablon fislerim.csv              # ya da data/sablon/fis_sablonu.csv dosyasını kopyala
# fislerim.csv'yi Excel ya da Google E-Tablolar'da doldur
sepet fis-yukle --kuru fislerim.csv    # yazmadan denetler: özet ve olası hatalar
sepet fis-yukle fislerim.csv
```

Sütunların anlamı ve örnek satırlar: [data/sablon/OKUBENI.md](data/sablon/OKUBENI.md). Excel'de kaydederken "CSV UTF-8" seç; Google E-Tablolar'da Dosya > İndir > CSV. Noktalı virgül, `05.01.2026` gibi tarihler ve `79,90` gibi tutarlar da okunur.

- **Aynı ürüne hep aynı adı ver.** Endeks ürünleri adından tanır; "Süt 1L" ile "Süt 1 L" iki ayrı ürün olur.
- Aynı dosyayı yeniden yükleyebilirsin: kayıtlı fişler atlanır. Böylece tek bir dosyaya ekleyerek ilerleyebilirsin.
- Aylık değişim için en az iki ayın fişi gerekir; yıllık değişim için 13 ay. Kapsama sütunu, sepetin ne kadarının o ay gerçekten fişte görüldüğünü söyler.

### 3. TÜİK karşılaştırmasını bağla

1. EVDS API anahtarını `backend/.env` dosyasına yaz: `EVDS_API_KEY=anahtarın`. Anahtar evds3.tcmb.gov.tr'de üye girişinden sonra profil sayfasında. `.env` dosyası `.gitignore`'da olduğu için repoya gitmez; anahtarı commit'e, ekran görüntüsüne ya da bir mesaja koyma.
2. **Seri kodunu bul:** EVDS'de "Tüketici Fiyat Endeksi (2025=100)" başlığı altında "Gıda ve alkolsüz içecekler" serisini aç, kodunu `.env` içinde `GIDA_SERI_KODU` olarak yaz. TÜİK Ocak 2026'da baz yılını değiştirdiği için eski kodlar (2003=100) 2026'dan sonra güncellenmiyor.
3. Çek ve karşılaştır:

```bash
sepet evds-cek --baslangic 2025-01
sepet rapor
```

İlk canlı EVDS çağrısı bu projede henüz denenmedi. Hata alırsan istek biçimi `backend/sepet/evds.py` içindeki `seri_url` fonksiyonunda.

### 4. İsteğe bağlı: ek fiyat serileri

ŞOK raf fiyatı, İzmir hal fiyatı ve Open Prices gönüllü fiyatları için aşağıdaki [Ek fiyat serileri](#ek-fiyat-serileri) bölümüne bak. Bunlar fişlerinin yerine geçmez; az veri varsa panel bunu açıkça yazar.

### Aylık güncelleme

TÜİK enflasyonu her ayın 3'ünde açıklar. Ayın 4'ünde çalışan bir cron satırı yeter:

```cron
0 9 4 * * cd /yol/sepet-takip/backend && .venv/bin/sepet evds-cek >> evds.log 2>&1
```

## Ek fiyat serileri

Üç isteğe bağlı kaynak var: ŞOK raf fiyatı, İzmir hal fiyatı (toptan) ve Open Prices gönüllü fiyatları.

### ŞOK raf fiyatı ve İzmir hal fiyatı

Bunlar senin fişlerinin yerine geçmez. Panelde "Ek fiyat serileri" başlığı altında, kişisel endeksten ayrı, kaynağı ve kapsamıyla gösterilir. Migros, A101 ve BİM'in kullanım koşulları otomatik erişimi ya da içerik saklamayı yasakladığı için bu sitelerden veri toplanmaz. Ayrıntı: [docs/VERI_ERISIMI.md](docs/VERI_ERISIMI.md).

```bash
# İzlenecek ürünleri bir kez ekle
sepet izle-ekle --kaynak sok --adres https://www.sokmarket.com.tr/mis-pastorize-dogal-icme-sutu-1-l-p-6044 \
    --ad "Mis süt 1 L" --birim l --miktar 1
sepet izle-ekle --kaynak izmir-hal --ad DOMATES --birim kg     # ad, portaldaki MAL_ADI ile aynı olmalı
sepet izlenenler

# İlk sefer kuru çalıştır: okunan fiyatları sitedekiyle karşılaştır, sonra --kuru olmadan çalıştır
sepet sok-cek --kuru
sepet hal-cek --kuru --baslangic 2026-12-01

sepet seriler        # ek serileri ayrı ayrı yazdırır
```

ŞOK toplayıcısı yalnız listedeki ürün sayfalarını okur, robots.txt'ye uyar, istekler arasında 5 saniye bekler, günde bir kez okur ve site "dur" derse (403, 429, 503) hemen durur. İstersen `.env` içinde `TOPLAYICI_KIMLIGI` değerine iletişim bilgini ekleyebilirsin; site sahibi sana ulaşabilir.

Fiyat okunamazsa ya da sayfada iki farklı fiyat varsa (eski fiyat ve kampanya fiyatı gibi) o gün için kayıt yazılmaz; tahmin yürütülmez. ŞOK koşullarını değiştirip otomatik erişimi yasaklarsa toplayıcıyı kullanmayı bırak.

Günlük cron örneği:

```cron
30 10 * * * cd /yol/sepet-takip/backend && .venv/bin/sepet sok-cek >> sok.log 2>&1
0 11 * * *  cd /yol/sepet-takip/backend && .venv/bin/sepet hal-cek >> hal.log 2>&1
```

### Open Prices gönüllü fiyatları

[Open Prices](https://prices.openfoodfacts.org), Open Food Facts'in açık fiyat veritabanı: fiyatları gönüllüler raf etiketi ya da fiş fotoğrafından girer, veri ODbL lisanslı. Türkiye'de veri çok az: 13 Aralık 2026'da Türk lirası ile 31 fiyat vardı ve hiçbir barkodun iki farklı ayda fiyatı yoktu. Bu yüzden bu seri bugün bir şey göstermez; veri arttıkça işe yarar.

```bash
sepet op-ozet                     # kaç TL fiyatı var, hangi barkodların birden çok ayda fiyatı var
sepet izle-ekle --kaynak open-prices --adres BARKOD --ad "Süt 1 L" --birim l --miktar 1
sepet op-cek --kuru               # önce yazmadan bak
sepet op-cek
```

Yalnız izleme listesindeki barkodlar okunur. İndirimli diye işaretlenen fiyatlar alınmaz, aynı gün birden çok fiyat varsa ortalaması alınır. Fiyatı girenin kullanıcı adı ve mağaza konumu saklanmaz. Fiyatlar farklı şehir ve marketlerden gelir, bu yüzden iki ay arasındaki fark mağaza farkı da olabilir.

Var olan bir veritabanına bu kaynağı eklemek için bir kez `sepet veritabani-kur` çalıştır; tablolar silinmez, yalnız kaynak listesi güncellenir.

### Panelde az veri uyarısı

Her ek seri ürün ve fiyat sayısıyla gelir. Ürün sayısı 5'ten azsa, henüz iki ay yoksa ya da bir ayda ürünlerin yarısından azının fiyatı varsa panelde ve `sepet seriler` çıktısında uyarı görünür. Bu uyarılar, az veriden çıkan bir sayının genel fiyat hareketi gibi okunmaması için var.

## Testler

```bash
cd backend && pytest
```

Hesap çekirdeği (`sepet/endeks.py`) el hesabıyla doğrulanmış testlerle korunuyor: Laspeyres bağı, medyan, eksik ay taşıma, kapsama, baz değiştirme, iki baz yıllı serinin zincirlenmesi. GitHub Actions her push'ta arka uç testlerini ve ön yüz derlemesini çalıştırır.

## Proje yapısı

```
backend/sepet/endeks.py     hesap çekirdeği (saf Python)
backend/sepet/servis.py     veritabanı ile çekirdek arası katman
backend/sepet/api.py        FastAPI uçları: /fisler, /urunler, /endeks, /seriler
backend/sepet/cli.py        komut satırı: sepet ...
backend/sepet/evds.py       TCMB EVDS istemcisi
backend/sepet/toplayici/    ŞOK, İzmir hal ve Open Prices toplayıcıları, kibar HTTP istemcisi
backend/sepet/demo.py       açık fiş veri setini fiş CSV biçimine çevirir
backend/sepet/modeller.py   veri modeli
frontend/                   Next.js panel
docs/                       tasarım ve veri erişimi notları
data/sablon/                boş fiş şablonu ve doldurma kılavuzu
data/ornek/                 uydurma örnek veri
data/demo/                  gerçek açık fiş verisi (Belçika) ve Eurostat serisi
```

## Benzer çalışmalar

[birtohum/sepet-enflasyonu](https://github.com/birtohum/sepet-enflasyonu) tek bir zincirin sitesindeki 83 ürünün raf fiyatını her gün toplayıp eşit ağırlıklı bir endeks çıkarıyor ve genel TÜFE ile karşılaştırıyor. Yani "markette raf fiyatları ne yaptı?" sorusunu soruyor. Sepet Takip ise "benim ödediğim fiyatlar ne yaptı?" sorusunu soruyor: veri kendi fişlerin, ağırlıklar kendi harcaman, karşılaştırma TÜİK'in gıda endeksiyle. Ana seri fişlerden geldiği için sitelerin kullanım koşullarına bağlı değil. Ek olarak ŞOK raf fiyatı ve İzmir hal fiyatı ayrı seriler halinde gösterilebilir. İki yaklaşım birbirini tamamlıyor.

## Veri kaynağı ve atıf

Resmî fiyat endeksi: TÜİK, TCMB Elektronik Veri Dağıtım Sistemi (EVDS) üzerinden.

Hal fiyatları: İzmir Büyükşehir Belediyesi Açık Veri Portalı, [CC BY 4.0](https://acikveri.bizizmir.com/en/license).

Raf fiyatları: ŞOK Marketler'in herkese açık ürün sayfaları; yalnız kişisel endeks hesabında kullanılır, yeniden yayımlanmaz.

Gönüllü fiyatlar: [Open Prices](https://prices.openfoodfacts.org), Open Food Facts katkıcıları, [ODbL](https://opendatacommons.org/licenses/odbl/1-0/). ŞOK sayfalarından okunan fiyatlarla tek bir veri setinde birleştirilip yayımlanmaz.

Demo fişleri: Viaene, E. (2026), *(Un)designing a Grocery Prediction Algorithm*, Zenodo, [doi:10.5281/zenodo.20846790](https://doi.org/10.5281/zenodo.20846790), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Bu projenin biçimine çevrildi; değişiklikler [data/demo/OKUBENI.md](data/demo/OKUBENI.md) içinde.

Demo karşılaştırma serisi: Eurostat (HICP, `prc_hicp_midx`). Eurostat bu türetilmiş kullanımdan sorumlu değildir.

Bu proje TCMB, TÜİK, Eurostat, İzmir Büyükşehir Belediyesi, Open Food Facts ya da ŞOK ile bağlantılı değildir.

## Geliştirici

Fatma Kaplan ([@Fatmaa35](https://github.com/Fatmaa35)). Depo: https://github.com/Fatmaa35/sepet-takip
