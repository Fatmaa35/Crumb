# Sepet Takip

Kendi market fişlerinden **kişisel sepet enflasyonunu** hesaplar ve TÜİK'in gıda enflasyonuyla yan yana gösterir.

"Gıda enflasyonu %31 açıklandı, peki benim aldıklarım ne kadar pahalandı?" sorusunun cevabı.

- **Hesap:** Fiş satırlarından birim fiyat (TL/kg, TL/l, TL/adet), aylık medyan fiyat, harcama ağırlıklı zincirleme endeks. Yöntem: [docs/TASARIM.md](docs/TASARIM.md#7-hesap-yöntemi).
- **Dürüst raporlama:** Her ay için "kapsama" gösterilir: sepetin ne kadarı o ay gerçekten fişte görüldü.
- **Veri kaynakları:** Kendi fişlerin ve TCMB EVDS üzerinden TÜİK gıda endeksi. marketfiyati.org.tr'den veri **çekilmiyor**, çünkü kullanım koşulları yazılı izinsiz kopyalamayı yasaklıyor. Ayrıntı: [docs/VERI_ERISIMI.md](docs/VERI_ERISIMI.md).

Yığın: Python (FastAPI, SQLAlchemy), PostgreSQL, Next.js.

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

Panel resmî seri olarak `.env` içindeki `GIDA_SERI_KODU` değerini kullanır. Örnek veriyi panelde görmek için geçici olarak `GIDA_SERI_KODU=ORNEK.GIDA.UYDURMA` yaz.

## Gerçek veriye geçiş

1. Örnek veriyi sil: `docker compose down -v && docker compose up -d db && sepet veritabani-kur`.
2. Fişlerini gir: panelde "Fiş ekle" ya da [CSV biçimiyle](data/ornek/OKUBENI.md) `sepet fis-yukle fislerim.csv`.
3. EVDS anahtarı al: evds3.tcmb.gov.tr'ye üye ol, anahtarı profil sayfasından kopyala, `.env` içinde `EVDS_API_KEY` olarak yaz.
4. **Seri kodunu bul:** EVDS'de "Tüketici Fiyat Endeksi (2025=100)" başlığı altında "Gıda ve alkolsüz içecekler" serisini aç, kodunu `GIDA_SERI_KODU` olarak yaz. TÜİK Ocak 2026'da baz yılını değiştirdiği için eski kodlar (2003=100) 2026'dan sonra güncellenmiyor.
5. `sepet evds-cek --baslangic 2025-01` ve `sepet rapor`.

İlk canlı EVDS çağrısı bu projede henüz denenmedi. Hata alırsan istek biçimi `backend/sepet/evds.py` içindeki `seri_url` fonksiyonunda.

### Aylık güncelleme

TÜİK enflasyonu her ayın 3'ünde açıklar. Ayın 4'ünde çalışan bir cron satırı yeter:

```cron
0 9 4 * * cd /yol/sepet-takip/backend && .venv/bin/sepet evds-cek >> evds.log 2>&1
```

## Testler

```bash
cd backend && pytest
```

Hesap çekirdeği (`sepet/endeks.py`) el hesabıyla doğrulanmış testlerle korunuyor: Laspeyres bağı, medyan, eksik ay taşıma, kapsama, baz değiştirme, iki baz yıllı serinin zincirlenmesi. GitHub Actions her push'ta arka uç testlerini ve ön yüz derlemesini çalıştırır.

## Proje yapısı

```
backend/sepet/endeks.py     hesap çekirdeği (saf Python)
backend/sepet/servis.py     veritabanı ile çekirdek arası katman
backend/sepet/api.py        FastAPI uçları: /fisler, /urunler, /endeks
backend/sepet/cli.py        komut satırı: sepet ...
backend/sepet/evds.py       TCMB EVDS istemcisi
backend/sepet/modeller.py   veri modeli
frontend/                   Next.js panel
docs/                       tasarım ve veri erişimi notları
data/ornek/                 uydurma örnek veri
```

## Benzer çalışmalar

[birtohum/sepet-enflasyonu](https://github.com/birtohum/sepet-enflasyonu) tek bir zincirin sitesindeki 83 ürünün raf fiyatını her gün toplayıp eşit ağırlıklı bir endeks çıkarıyor ve genel TÜFE ile karşılaştırıyor. Yani "markette raf fiyatları ne yaptı?" sorusunu soruyor. Sepet Takip ise "benim ödediğim fiyatlar ne yaptı?" sorusunu soruyor: veri kendi fişlerin, ağırlıklar kendi harcaman, karşılaştırma TÜİK'in gıda endeksiyle. Hiçbir siteden fiyat toplamadığı için sitelerin kullanım koşullarına bağlı değil. İki yaklaşım birbirini tamamlıyor.

## Veri kaynağı ve atıf

Resmî fiyat endeksi: TÜİK, TCMB Elektronik Veri Dağıtım Sistemi (EVDS) üzerinden. Bu proje TCMB ya da TÜİK ile bağlantılı değildir.

## Geliştirici

Fatma Kaplan ([@Fatmaa35](https://github.com/Fatmaa35)). Depo: https://github.com/Fatmaa35/sepet-takip
