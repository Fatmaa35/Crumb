# Crumb

Kendi market fişlerinden **kişisel sepet enflasyonunu** hesaplar ve TÜİK'in gıda enflasyonuyla yan yana gösterir. Fişlerinden gizli zamları yakalar, aynı ürünün nerede daha ucuz olduğunu gösterir, alışveriş listeni ve aylık bütçeni tutar.

"Gıda enflasyonu %31 açıklandı, peki benim aldıklarım ne kadar pahalandı?" sorusunun cevabı.

- **Hesap:** Fiş satırlarından birim fiyat (TL/kg, TL/l, TL/adet), aylık medyan fiyat, harcama ağırlıklı zincirleme endeks. Yöntem: [docs/TASARIM.md](docs/TASARIM.md#7-hesap-yöntemi).
- **Dürüst raporlama:** Her ay için "kapsama" gösterilir: sepetin ne kadarı o ay gerçekten fişte görüldü.
- **Kendi hesabın:** Her kullanıcı kendi fişlerini görür. Geçmiş sayfasında bütün fişlerin, satırları, silme, CSV yedeği ve toplu yükleme var.
- **Pano:** Tek cümlelik özet ("sepetin %28 pahalandı, resmî gıda %31"), kişisel ve resmî endeks grafiği, aylık harcama, harcamanın kategorilere dağılımı, en çok pahalanan ve ucuzlayan ürünler. Veri azsa uyarı çıkar.
- **Gizli zam:** Fiyatı aynı kalıp paketi küçülen (500 g → 400 g) ürünleri bulur, birim fiyattaki gerçek artışı ve bu yüzden fazladan ödediğini gösterir.
- **Nerede daha ucuzdu:** Aynı ürünü farklı zincirlerden aldıysan hangisinin ucuz olduğunu ve aradaki farkı hesaplar. ŞOK raf ve Open Prices fiyatlarıyla da karşılaştırır; hal fiyatı yalnız "kaç katı" olarak gösterilir.
- **Alışveriş listesi:** Ne kadar sıklıkla aldığına bakıp alma zamanı gelenleri önerir, listenin tahmini tutarını ve en ucuz aldığın yerden kaça çıkacağını söyler. Liste telefonda durur, markette bağlantı olmadan da açılır.
- **Aylık bütçe:** Sınır koyarsın; harcanan, kalan, ay sonu tahmini ve sınırda kalmak için günlük tutar görünür. Sınır aşıldıysa ya da bu gidişle aşılacaksa uygulamanın üstünde uyarı çıkar.
- **Telefona yüklenir (PWA):** Ana ekrana eklenir, uygulama gibi açılır. Bağlantı yokken girilen fişler ve çekilen fiş fotoğrafları telefonda bekler, bağlantı gelince gönderilir.
- **Veri kaynakları:** Kendi fişlerin (form ya da [CSV şablonu](data/sablon/OKUBENI.md)) ve TCMB EVDS üzerinden TÜİK gıda endeksi. İsteğe bağlı ek seriler: ŞOK raf fiyatı, İzmir hal fiyatı (toptan) ve Open Prices gönüllü fiyatları; kişisel endeksten ayrı, az veri varsa uyarıyla gösterilir. Demo için açık bir fiş veri seti (Belçika, 2021-2022) hazır gelir. marketfiyati.org.tr, Migros, A101 ve BİM'den veri **çekilmiyor**, çünkü kullanım koşulları bunu yasaklıyor. Ayrıntı: [docs/VERI_ERISIMI.md](docs/VERI_ERISIMI.md).

Yığın: Python (FastAPI, SQLAlchemy), PostgreSQL, Next.js.

## Ekran görüntüleri

Görüntüler panelin hesaplardan ve panodan önceki sürümünden. Kişisel sepet ve karşılaştırma serisi (uydurma örnek veriyle, gerçek fiyat değildir):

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

# 3. Hesabını aç ve uydurma örnek veriyle dene (gerçek fiyat değildir, bkz. data/ornek/OKUBENI.md)
sepet kullanici-ekle fatma             # parolayı sorar; panelde bununla giriş yaparsın
sepet fis-yukle ../data/ornek/fisler.csv --kullanici fatma
sepet resmi-yukle ../data/ornek/resmi_gida_UYDURMA.csv --kod ORNEK.GIDA.UYDURMA --ad "Uydurma gıda serisi"
sepet rapor --seri ORNEK.GIDA.UYDURMA --kullanici fatma

# 4. API
uvicorn sepet.api:app --reload        # http://localhost:8000/docs

# 5. Panel (ayrı terminal)
cd frontend && npm install && npm run dev   # http://localhost:3000
```

Panelde hesap açmak için komut satırı şart değil: giriş sayfasındaki **Hesap aç** da olur. Yalnız kendin kullanacaksan hesabını açtıktan sonra `backend/.env` içine `KAYIT_ACIK=false` yazarak yeni hesap açılmasını kapatabilirsin.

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
sepet kullanici-ekle demo
sepet fis-yukle ../data/demo/hane2_fisler.csv --kullanici demo
sepet resmi-yukle ../data/demo/eurostat_be_gida_icecek.csv --kod EUROSTAT.BE.CP01 \
  --ad "Belçika HICP gıda ve alkolsüz içecekler" --kaynak "Eurostat prc_hicp_midx, 2015=100"
sepet rapor --seri EUROSTAT.BE.CP01 --kullanici demo
```

Panelde görmek için API'yi aynı `DATABASE_URL` ile başlat, `.env` içinde geçici olarak `GIDA_SERI_KODU=EUROSTAT.BE.CP01` yaz ve `demo` hesabıyla giriş yap. Başka bir haneyi denemek için:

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
sepet kullanici-ekle fatma
```

Demo `sepet_demo` veritabanındaysa ana veritabanına dokunmaz. Demo için terminalde `DATABASE_URL` değiştirdiysen yeni bir terminal aç (ya da `unset DATABASE_URL`) ve `.env` içindeki `GIDA_SERI_KODU` değerini geri al.

### 2. Fişlerini gir

Birkaç fiş için panelde **Fiş ekle** yeter; fişi telefonla çekip okutmak için [Fişi fotoğraftan okut](#fişi-fotoğraftan-okut) bölümüne bak. Çok fiş için şablonu kullan. Doldurduğun dosyayı panelde **Geçmiş > CSV'den toplu yükle** ile de yükleyebilirsin: önce denetler, özeti gösterir, sen onaylayınca yükler.

```bash
sepet sablon fislerim.csv              # ya da data/sablon/fis_sablonu.csv dosyasını kopyala
# fislerim.csv'yi Excel ya da Google E-Tablolar'da doldur
sepet fis-yukle --kuru fislerim.csv --kullanici fatma   # yazmadan denetler
sepet fis-yukle fislerim.csv --kullanici fatma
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
sepet rapor --kullanici fatma
```

İlk canlı EVDS çağrısı bu projede henüz denenmedi. Hata alırsan istek biçimi `backend/sepet/evds.py` içindeki `seri_url` fonksiyonunda.

### 4. İsteğe bağlı: ek fiyat serileri

ŞOK raf fiyatı, İzmir hal fiyatı ve Open Prices gönüllü fiyatları için aşağıdaki [Ek fiyat serileri](#ek-fiyat-serileri) bölümüne bak. Bunlar fişlerinin yerine geçmez; az veri varsa panel bunu açıkça yazar.

### Aylık güncelleme

TÜİK enflasyonu her ayın 3'ünde açıklar. Ayın 4'ünde çalışan bir cron satırı yeter:

```cron
0 9 4 * * cd /yol/sepet-takip/backend && .venv/bin/sepet evds-cek >> evds.log 2>&1
```

## Fişi fotoğraftan okut

Panelde **Fiş okut** sayfası telefonun kamerasını açar. Fişin fotoğrafını çekersin; okunan satırlar (ürün, adet, paket içeriği, tutar) düzenlenebilir bir listede gelir. Fişle karşılaştırıp düzeltirsin, sonra **Onayla ve kaydet** ya da **CSV indir** dersin. Onaylamadan hiçbir şey kaydedilmez. İndirilen CSV fiş şablonuyla aynı biçimdedir; `sepet fis-yukle` doğrudan okur.

Okuma senin bilgisayarında yapılır: fotoğraf yalnız kendi çalıştırdığın API'ye gider, bellekte okunur ve diske yazılmaz. Hiçbir dış servise gönderilmez, internet bağlantısı da gerekmez.

```bash
cd backend && pip install -e ".[ocr]"     # RapidOCR, ONNX Runtime ve OpenCV; modeller paketin içinde gelir
```

**Telefondan kullanmak için** bilgisayar ve telefon aynı Wi-Fi'da olmalı. Bilgisayarın yerel IP adresini bul (ör. `192.168.1.20`) ve:

```bash
uvicorn sepet.api:app                                  # API yalnız bu bilgisayardan erişilebilir kalır
cd frontend && npm run build && npx next start -H 0.0.0.0
```

Telefonda `http://192.168.1.20:3000/fis-oku` adresini aç. Panel bütün istekleri kendi adresindeki `/api` yoluna gönderir, Next.js bunları bilgisayardaki API'ye iletir; bu yüzden telefonun 8000 portuna ulaşması ya da CORS ayarı gerekmez. API başka bir bilgisayardaysa panele `API_URL=http://adres:8000` ver. `next dev` başka cihazlardan gelen isteği engellediği için telefonda `next start` kullan. Bilgisayarın güvenlik duvarı 3000 portuna izin vermeli.

Sunucuya ulaşılamazsa (markette, ev ağı dışındayken) çektiğin fotoğraf telefonda saklanır; eve dönünce Fiş okut sayfasındaki listeden okutursun. İstersen fişi o an elle de girebilirsin; o da telefonda bekler ve bağlantı gelince kendiliğinden kaydedilir.

## Telefona uygulama olarak yükle

Panel bir PWA'dır: ana ekrana eklenince kendi simgesiyle, tarayıcı çubuğu olmadan açılır. Daha önce açtığın sayfalar bağlantı yokken de açılır; pano son görüldüğü hâliyle görünür.

- **Android (Chrome):** menü > Uygulamayı yükle (ya da Ana ekrana ekle).
- **iPhone (Safari):** Paylaş > Ana Ekrana Ekle.

Tarayıcılar yükleme ve çevrimdışı çalışma için **HTTPS** ister; tek istisna bilgisayarın kendisindeki `localhost`. Telefon `http://192.168.1.20:3000` gibi düz bir adresle bağlanırsa panel çalışır ama yüklenemez ve çevrimdışı çalışmaz. HTTPS için birkaç yol:

- **Tailscale:** bilgisayara ve telefona kur, yönetim panelinde HTTPS sertifikalarını aç, bilgisayarda `tailscale serve --bg 3000` çalıştır. Panel `https://bilgisayarin-adi.<ag-adi>.ts.net` adresinden, yalnız senin cihazlarından açılır; ev dışındayken de çalışır.
- **Kendi alan adın ve ters vekil** (Caddy gibi) kendiliğinden sertifika alır.
- **Yalnız denemek için:** `npx next dev --experimental-https` kendi imzalı sertifika üretir; telefonda sertifika uyarısını geçmek gerekir.

Service worker yalnız `next build` ile derlenmiş sürümde (`next start`) çalışır; `npm run dev` sırasında kapalıdır. Kişisel veriler service worker önbelleğine yazılmaz: çevrimdışı pano kopyası ve bekleyen fişler telefonun tarayıcı deposunda, giriş yapan kişiye göre ayrı tutulur. Çıkış yapınca pano kopyası silinir.

Simgeleri değiştirmek için `frontend/scripts/ikon_uret.py` dosyasını düzenleyip `python scripts/ikon_uret.py` çalıştır (Pillow gerekir).

## Hesaplar ve kişisel geçmiş

Her fiş bir hesaba aittir; panel yalnız giriş yapanın fişlerini, endeksini ve panosunu gösterir. Ürün listesi ortak olabilir ama her hesabın endeksi, ağırlıkları ve önerilen ürünleri yalnız kendi fişlerinden gelir. Hesaplar bu bilgisayardaki veritabanında tutulur; e-posta istenmez, parolalar yalnız tuzlanmış özet (scrypt) olarak saklanır.

```bash
sepet kullanici-ekle fatma         # yeni hesap (parolayı sorar)
sepet kullanicilar                 # hesaplar ve fiş sayıları
sepet sahiplen fatma               # hesaplardan önce yüklenmiş, sahipsiz fişleri bu hesaba bağlar
```

Hesaplar eklenmeden önce yüklenmiş fişler kimseye ait değildir ve panelde görünmez. `sepet veritabani-kur` bunları sayar ve `sepet sahiplen` ile bağlamanı önerir. Hesap varken `fis-yukle` ve `rapor` için `--kullanici` gerekir.

**Geçmiş** sayfası fişleri aylara göre listeler: dokununca satırlar ve birim fiyatlar açılır, yanlış girilen fiş silinir, **CSV indir** bütün fişlerini şablon biçiminde yedekler. İndirilen dosya aynen yeniden yüklenebilir.

## Pano

Pano, seçilen dönem (son 12 ay ya da tümü) için şunları gösterir:

- **Özet:** dönem başından sonuna senin sepetin ve resmî gıda endeksi ne kadar değişti, aradaki fark.
- **Fiyatlar zamanla:** iki endeks tek eksende, ilk ay = 100. Üzerine gelince ya da dokununca o ayın değerleri ve kapsaması görünür; altında ay ay tablo var.
- **Aylık harcama:** fişlerdeki toplam tutar.
- **Harcaman nereye gidiyor:** kategorilere göre harcama payı ve her kategorinin kendi fiyat değişimi. Kategori fişte ya da şablonda girilmediyse ürün adından tahmin edilir ve bu belirtilir; tahmin veritabanına yazılmaz.
- **En çok değişen ürünler:** en az iki ayda alınmış ürünlerin ilk ve son alındığı aydaki birim fiyatı.
- **Uyarılar:** az ürün, az fiş, az ay ya da düşük kapsama varsa sonucun neden henüz güvenilir olmayabileceği yazar.

**Komut satırından** birkaç fotoğrafı birden okuyup şablon dosyasına ekleyebilirsin. Veritabanına yazmaz; dosyayı kontrol edip sonra yüklersin:

```bash
sepet fis-oku fis1.jpg fis2.jpg --cikti fislerim.csv --zincir "ŞOK" --sube Merkez
sepet fis-yukle --kuru fislerim.csv
```

### Nasıl çalışıyor

1. Fotoğraf düzeltilir: telefonun döndürme bilgisi uygulanır, fiş arka plandan kesilip perspektifi düzeltilir, eğikliği ve gölgesi giderilir.
2. [RapidOCR](https://github.com/RapidAI/RapidOCR) (Apache 2.0) PP-OCRv6 modeliyle metni okur. Bu model hem metin bölgelerini bulur hem de içini okur. YOLO gibi bir nesne bulucu yalnız bölgeyi bulur, metni okuyamaz; bu yüzden ayrıca kullanılmadı.
3. Satırlar Türk yazar kasa fişi düzenine göre ayrıştırılır: ürün ve tutar, `2 AD X 39,95` ya da `1,350 KG X 44,90` gibi miktar satırları (üründen önce ya da sonra), KDV oranı, indirimler, `TOPLAM` satırı. Paket içeriği addan tahmin edilir (`500 G`, `1 L`, `15'Lİ`).
4. Satırların toplamı fişteki `TOPLAM` ile karşılaştırılır. Tutuyorsa fiyatlar büyük olasılıkla doğru okunmuştur; tutmuyorsa ekran farkı gösterir ve eksik satırı tek dokunuşla ekletir. Okunamayan tek bir tutar miktar × birim fiyattan ya da TOPLAM farkından hesaplanır ve uyarıyla işaretlenir.
5. Okunan ad, veritabanındaki bir ürünün adına çok benziyorsa (ör. `AYCICEK YAGI 1 L`) o ad kullanılır. Böylece aynı ürün iki ayrı ad altında kaydedilmez.

İkinci motor olarak Tesseract da seçilebilir (`OCR_MOTORU=tesseract`, `pip install -e ".[tesseract]"` ve sistemde Tesseract ile Türkçe dil verisi). Ölçümde belirgin biçimde daha az doğru çıktığı için varsayılan değil.

### Doğruluk

Açık lisanslı gerçek bir Türkçe fiş fotoğrafı veri seti bulunamadı. Bu yüzden ölçüm, gerçek fiş düzeninde üretilmiş ve telefonla çekilmiş gibi bozulmuş fiş görüntüleriyle yapıldı (`backend/olcum/`). Ayarlamalarda kullanılmayan ayrı bir örnek kümesiyle (tohum 2, her zorlukta 40 fiş, toplam 1.130 satır) sonuçlar:

| Görüntü | Fiyat doğru | Satır bulundu | TOPLAM tutan fiş | Tüm satırları doğru fiş | Ürün adı (harf) | Süre/fiş |
|---|---|---|---|---|---|---|
| Kolay (düz, net) | %100 | %100 | %97,5 | %100 | %96,7 | 1,1 sn |
| Orta (eğik, gölgeli) | %100 | %100 | %100 | %100 | %94,8 | 1,0 sn |
| Zor (6° eğik, bulanık, gürültülü, perspektifli) | %99,5 | %100 | %90 | %95 | %91,6 | 1,0 sn |

"TOPLAM tutan" fişlerde satırların tamamı doğru okundu. Hatalar çoğunlukla Türkçe harflerde (İ yerine I, Ş yerine S); bunlar fiyatı etkilemez, kayıtlı ürün adlarıyla eşleştirme de çoğunu düzeltir. Süreler sıradan bir sunucu işlemcisinde ölçüldü.

Bu sayılar üretilmiş görüntülere aittir. Buruşmuş, solmuş ya da katlanmış termal fişlerde, loş ışıkta ya da fiş çerçeveye tam girmediğinde doğruluk düşer. Bu yüzden ekran her zaman onay ister ve TOPLAM tutmadığında uyarır. Ölçümü kendin tekrarlamak için:

```bash
cd backend && python -m olcum.olc --adet 40 --tohum 2 --zorluk kolay orta zor --motor rapidocr tesseract
```

## Gizli zam, nerede daha ucuzdu, liste ve bütçe

Dördü de yalnız senin fişlerinden çalışır ve ortak bir ürün eşleştirme katmanını kullanır (`sepet/eslestirme.py`): ürün adı büyük harfe ve Türkçe karaktersiz yazıma çevrilir, paket boyu (500 g, 1 L, 10'lu) addan ayrılır. Böylece "Makarna 500 g" ile "Makarna 400 g" aynı ürünün iki boyu, "Süt 1 L" ile "SUT 1LT" aynı ürün sayılır. Karşılaştırma her zaman birim fiyatla (TL/kg, TL/L, TL/adet) yapılır.

**Tasarruf** sayfası iki bölümden oluşur:

- **Gizli zamlar:** Bir ürünün paketi küçüldüyse (eski boy bir daha görülmeyip yeni boy hiç görülmemişse) eski ve yeni boyun son üçer alımı karşılaştırılır. Birim fiyat en az %1 arttıysa gösterilir. Paket fiyatı %0,5'ten az değiştiyse "gizli zam", paket fiyatı da arttıysa "kısmen gizli" denir ve artışın ne kadarının küçülmeden geldiği yazar. "Fazladan" tutar, yeni boyla yaptığın alımlarda eski birim fiyata göre ödediğin farktır.
- **Nerede daha ucuzdu:** Seçilen dönemde (30 gün, 3 ay, 1 yıl) aldığın her ürün için, aynı ürünü ±30 gün içinde başka bir zincirden daha ucuza aldıysan (en az %2) aradaki fark sayılır. ŞOK raf ve Open Prices fiyatlarıyla karşılaştırma ±7 gün içindeki en yakın fiyatla yapılır. İzmir hal fiyatı toptan olduğu için tasarrufa **katılmaz**; yalnız "ödediğin fiyat hal fiyatının kaç katı" olarak gösterilir. Otomatik eşleşme yanlışsa panelden kapatılabilir; o ürün artık karşılaştırılmaz.

**Liste** sayfasında listeye yazdıkların telefonda (tarayıcının yerel deposunda) tutulur, sunucuya gönderilmez. Sunucu yalnız iki şey yapar:

- **Öneri:** En az iki farklı günde aldığın ürünler için alımlar arası günlerin ortancası "aralık" sayılır. Son alımın üstüne aralık eklenen gün geldiyse (ya da 2 gün kaldıysa) "alma zamanı gelenler"e, bir hafta kaldıysa "bu hafta"ya girer. Aralığın üç katından uzun süredir almadığın ürünler önerilmez.
- **Tahmini tutar:** Listedeki her ad aldığın ürünlerle eşleştirilir; adet yazdıysan son paket fiyatıyla, yazmadıysan her zaman aldığın paket sayısının bugünkü boyuyla hesaplanır. Hiç almadığın ürünlerin fiyatı bilinmez ve toplamda ayrıca söylenir. Son 60 günde başka bir zincirde daha ucuza aldıysan o yer ve tutar da gösterilir.

**Bütçe** panonun üstündedir. Ay sonu tahmini, bu ayın harcama hızıyla önceki en çok üç ayın günlük ortalamasının, ayın geçen kısmına göre ağırlıklı birleşimidir; önceki ay yoksa ayın ilk haftası dolmadan tahmin verilmez. Gün, `SAAT_DILIMI` ayarına göre (varsayılan Europe/Istanbul) hesaplanır. Uyarı yalnız uygulama açıkken görünür; telefon bildirimi gönderilmez.

```bash
crumb gizli-zam --kullanici fatma
crumb butce --kullanici fatma                 # bu ayın durumu
crumb butce --kullanici fatma --sinir 12000   # aylık sınır koy
crumb butce --kullanici fatma --kaldir
```

`crumb` ve `sepet` aynı komuttur; eski betikler `sepet` ile çalışmaya devam eder.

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

Hesaplar (parola, giriş anahtarı, deneme sınırı, kişiye göre ayırma), geçmiş, CSV yükleme, pano hesapları, ürün eşleştirme, gizli zam, nerede daha ucuzdu, liste ve bütçe ayrı testlerle korunuyor. Hesap çekirdeği (`sepet/endeks.py`) el hesabıyla doğrulanmış testlerle korunuyor: Laspeyres bağı, medyan, eksik ay taşıma, kapsama, baz değiştirme, iki baz yıllı serinin zincirlenmesi. GitHub Actions her push'ta arka uç testlerini ve ön yüz derlemesini çalıştırır.

## Proje yapısı

```
backend/sepet/endeks.py     hesap çekirdeği (saf Python)
backend/sepet/servis.py     veritabanı ile çekirdek arası katman
backend/sepet/api.py        FastAPI uçları: /hesap, /fisler, /fis-yukle, /fis-oku, /fis-csv, /urunler, /endeks, /pano, /seriler,
                            /gizli-zam, /tasarruf, /eslesmeler, /liste/oneriler, /liste/tahmin, /butce
backend/sepet/hesap.py      hesaplar, parola özeti ve giriş anahtarları
backend/sepet/pano.py       pano hesapları: kategori kırılımı, ürün değişimleri, aylık harcama
backend/sepet/kategoriler.py ürün adından kategori tahmini
backend/sepet/eslestirme.py ürün adı ve paket boyu eşleştirme, birim fiyat
backend/sepet/gizli_zam.py  paketi küçülen ürünler
backend/sepet/ucuz_yer.py   zincirler ve dış fiyatlarla karşılaştırma
backend/sepet/liste.py      alışveriş listesi önerileri ve tahmini tutar
backend/sepet/butce.py      aylık bütçe ve ay sonu tahmini
backend/sepet/cli.py        komut satırı: crumb ... (sepet ... da çalışır)
backend/sepet/evds.py       TCMB EVDS istemcisi
backend/sepet/fis_okuma/     fiş fotoğrafını hazırlama, OCR ve satır ayrıştırma
backend/olcum/              okuma doğruluğunu ölçen sentetik fiş üreticisi
backend/sepet/toplayici/    ŞOK, İzmir hal ve Open Prices toplayıcıları, kibar HTTP istemcisi
backend/sepet/demo.py       açık fiş veri setini fiş CSV biçimine çevirir
backend/sepet/modeller.py   veri modeli
frontend/                   Next.js panel (PWA)
frontend/public/sw.js       service worker: çevrimdışı açılış
frontend/lib/bekleyen.ts    bağlantı yokken bekleyen fişler ve fotoğraflar
frontend/lib/kayitli.ts     tasarruf, bütçe ve liste tahmininin telefondaki son kopyası
docs/                       tasarım ve veri erişimi notları
data/sablon/                boş fiş şablonu ve doldurma kılavuzu
data/ornek/                 uydurma örnek veri
data/demo/                  gerçek açık fiş verisi (Belçika) ve Eurostat serisi
```

## Benzer çalışmalar

[birtohum/sepet-enflasyonu](https://github.com/birtohum/sepet-enflasyonu) tek bir zincirin sitesindeki 83 ürünün raf fiyatını her gün toplayıp eşit ağırlıklı bir endeks çıkarıyor ve genel TÜFE ile karşılaştırıyor. Yani "markette raf fiyatları ne yaptı?" sorusunu soruyor. Crumb ise "benim ödediğim fiyatlar ne yaptı?" sorusunu soruyor: veri kendi fişlerin, ağırlıklar kendi harcaman, karşılaştırma TÜİK'in gıda endeksiyle. Ana seri fişlerden geldiği için sitelerin kullanım koşullarına bağlı değil. Ek olarak ŞOK raf fiyatı ve İzmir hal fiyatı ayrı seriler halinde gösterilebilir. İki yaklaşım birbirini tamamlıyor.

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
