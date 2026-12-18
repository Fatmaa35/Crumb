# Crumb

Market fişlerinden kendi sepet enflasyonunu hesaplar ve TÜİK'in gıda enflasyonuyla karşılaştırır.

- Fişi telefonla okutursun. Okuma kendi bilgisayarında yapılır.
- Sepetinin ne kadar pahalandığını resmî gıda enflasyonuyla yan yana görürsün.
- Paketi küçülen ürünleri ve aynı ürünü nerede daha ucuza aldığını gösterir.
- Alışveriş listesi ve aylık bütçe tutar.
- Telefona uygulama olarak yüklenir.

## Tasarım taslağı

Sayfaların tasarım taslağı. Uygulamadaki renkler ve simgeler farklıdır, rakamlar örnektir.

| Pano | Fiş okut | Okunan fişi onayla |
|:-:|:-:|:-:|
| <img src="docs/tasarim/pano.svg" width="220" alt="Pano taslağı"> | <img src="docs/tasarim/fis-okut.svg" width="220" alt="Fiş okut taslağı"> | <img src="docs/tasarim/fis-onay.svg" width="220" alt="Fiş onay taslağı"> |
| **Fiş ekle** | **Geçmiş** | **Alışveriş listesi** |
| <img src="docs/tasarim/fis-ekle.svg" width="220" alt="Fiş ekle taslağı"> | <img src="docs/tasarim/gecmis.svg" width="220" alt="Geçmiş taslağı"> | <img src="docs/tasarim/liste.svg" width="220" alt="Alışveriş listesi taslağı"> |
| **Tasarruf** | **Giriş** | **Çevrimdışı** |
| <img src="docs/tasarim/tasarruf.svg" width="220" alt="Tasarruf taslağı"> | <img src="docs/tasarim/giris.svg" width="220" alt="Giriş taslağı"> | <img src="docs/tasarim/cevrimdisi.svg" width="220" alt="Çevrimdışı taslağı"> |

## Kurulum

Gerekenler: Python 3.11+, Node 20+, Docker.

```bash
docker compose up -d db

cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev,ocr]"
cp .env.ornek .env
crumb veritabani-kur
uvicorn sepet.api:app --reload
```

Ayrı bir terminalde:

```bash
cd frontend
npm install
npm run dev
```

http://localhost:3000 adresini aç ve **Hesap aç** ile başla.

## TÜİK karşılaştırması

`backend/.env` dosyasına EVDS API anahtarını (`EVDS_API_KEY`) ve gıda serisinin kodunu (`GIDA_SERI_KODU`) yaz, sonra:

```bash
crumb evds-cek --baslangic 2025-01
```

Anahtarı kimseyle paylaşma. `.env` depoya gönderilmez.

## Testler

```bash
cd backend && pytest
```

## Daha fazlası

- [Kullanım ayrıntıları](docs/KULLANIM.md): telefonda kullanım, toplu fiş yükleme, demo veri, ek fiyat serileri, veri kaynakları ve atıflar
- [Hesap yöntemi](docs/TASARIM.md)
- [Ücretsiz yayınlama](docs/RENDER.md): Render ve Neon'da kurulum adımları
- [Veri erişimi](docs/VERI_ERISIMI.md): Migros, A101, BİM ve marketfiyati.org.tr verisi, kullanım koşulları izin vermediği için çekilmez.

Resmî endeks TÜİK'e aittir ve TCMB EVDS üzerinden alınır.
