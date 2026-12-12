# Demo verisi: gerçek hane fişleri (Belçika, 2021-2022)

Bu klasördeki fişler **gerçek** ama **Türkiye'den değil**. Sistemin gerçek fiş verisiyle nasıl çalıştığını göstermek için kullanılır. Türkiye için anlam taşımaz.

## Dosyalar

| Dosya | Ne | Kaynak ve lisans |
|---|---|---|
| `kaynak/viaene_DATA_GROCERIES_H1-5.csv` | Belçika ve Hollanda'da yaşayan 5 hanenin Kasım 2021 - Şubat 2022 market fişleri, 1.709 satır, euro | Viaene, E. (2026). *(Un)designing a Grocery Prediction Algorithm* [Data set]. Zenodo. [doi:10.5281/zenodo.20846790](https://doi.org/10.5281/zenodo.20846790). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Dosya değiştirilmeden kopyalandı. |
| `hane2_fisler.csv` | 2 numaralı hanenin fişleri, bu projenin fiş CSV biçimine çevrilmiş hali | Yukarıdaki veriden türetildi (değişiklikler aşağıda) |
| `eurostat_be_gida_icecek.csv` | Belçika HICP "gıda ve alkolsüz içecekler" (CP01) aylık endeksi, 2015=100, Kasım 2020 - Mart 2022 | Eurostat, `prc_hicp_midx` veri seti (Şubat 2026 güncellemesi). Kaynak: Eurostat. Eurostat bu türetilmiş kullanımdan sorumlu değildir. |

## Çeviride yapılan değişiklikler

`sepet demo-donustur` komutu (`backend/sepet/demo.py`) şunları yapar:

- Yalnız seçilen hanenin satırlarını alır.
- Gıda dışı satırları (temizlik, bakım, maske gibi) ve alkollü içecekleri çıkarır, çünkü karşılaştırılan resmî seri "gıda ve alkolsüz içecekler"dir.
- Paket miktarını ürün adından okur ("250g" -> 0,25 kg, "6X33CL" -> 1,98 l). Ad bir miktar içermiyorsa ürün adet olarak sayılır.
- Mağaza adını zincir olarak yazar, şubeyi boş bırakır.

## Neden 2 numaralı hane?

Kaynakta hangi hanenin hangi ülkede olduğu yazmıyor. 2 numaralı hane Colruyt ve Aldi'den alışveriş yapıyor; Colruyt Belçika zinciri olduğu için bu hanenin Belçika'da yaşadığı **tahmin ediliyor**, bu yüzden Belçika serisiyle karşılaştırılıyor. Dört aylık (Kasım-Şubat) tek veri dizisi olan hanelerden biri. Diğer haneler için `--hane 1..5` verilebilir, ama ülkeleri doğrulanmadığı için resmî seriyle karşılaştırma yapılırken dikkatli olunmalı.

## Bu demo neyi gösterir, neyi göstermez

- **Gösterir:** Gerçek, dağınık fiş verisinin (farklı mağazalar, kampanyalar, seyrek alımlar) içe aktarılması, birim fiyat hesabı, aylık endeks ve kapsama oranı.
- **Göstermez:** Türkiye'deki enflasyonu. Fiyatlar euro, dönem 2021-2022.
- **Kapsama düşük:** Bu hanede aynı ürün iki ayda birden az alınmış; sepetin ancak %18-50'si her ay gerçekten gözleniyor. Dört aylık bir dizide endeks değişimi küçük ve gürültülü. Panelde kapsama oranı bu yüzden gösteriliyor.
