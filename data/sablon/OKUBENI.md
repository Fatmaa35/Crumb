# Fiş şablonu

`fis_sablonu.csv` boş bir şablondur: yalnız sütun başlıkları var. Kopyala, Excel ya da Google E-Tablolar'da aç ve her fiş satırını bir satıra yaz. Aynı şablonu komutla da üretebilirsin: `sepet sablon fislerim.csv`. Fişi elle yazmak yerine fotoğrafını okutabilirsin: panelde **Fiş okut** ekranındaki **CSV indir** ve `sepet fis-oku` bu şablonun biçiminde dosya üretir.

Dosya noktalı virgülle ayrılmış ve UTF-8 olarak kaydedildi; Türkçe Excel doğrudan sütunlara bölerek açar. İçe aktarıcı virgülle ya da sekmeyle ayrılmış dosyaları, Excel'in Windows Türkçe kodlamasını ve `05.01.2026` gibi tarihleri de kabul eder.

## Nasıl doldurulur

| tarih | zincir | sube | urun | birim | kategori | adet | paket_miktari | tutar |
|---|---|---|---|---|---|---|---|---|
| 05.01.2026 | ŞOK | Merkez | Süt 1 L | l | Süt Ürünleri | 2 | 1 | 79,90 |
| 05.01.2026 | ŞOK | Merkez | Makarna 500 g | kg | Temel Gıda | 3 | 0,5 | 74,25 |
| 05.01.2026 | ŞOK | Merkez | Domates | kg | Meyve ve Sebze | 1 | 1,35 | 60,62 |
| 05.01.2026 | ŞOK | Merkez | Yumurta 15'li | adet | Temel Gıda | 1 | 15 | 115 |

Bu satırlar yalnız örnektir, gerçek fiyat değildir.

- **tarih:** fişin tarihi.
- **zincir, sube:** market ve şube. Boş bırakılabilir. Aynı tarih, zincir ve şubedeki satırlar tek fiş sayılır.
- **urun:** ürünün adı. **Aynı ürünü her zaman aynı adla yaz**; endeks ürünleri adından tanır. Marka değişirse yeni ad kullan, çünkü farklı ürün farklı fiyattır.
- **birim:** `kg`, `l` ya da `adet`. Birim fiyat bu birim başına hesaplanır (TL/kg, TL/l, TL/adet).
- **kategori:** boş bırakılabilir.
- **adet:** kaç paket alındığı.
- **paket_miktari:** bir paketin içeriği, `birim` cinsinden. 500 g makarna için `0,5`, 1 L süt için `1`, 15'li yumurta için `15`. Tartılan ürünlerde `adet` 1, `paket_miktari` tartılan kilo olur.
- **tutar:** satırın toplam tutarı, TL. İndirim varsa ödediğin tutarı yaz.

## Yüklemeden önce denetle

```bash
sepet fis-yukle --kuru fislerim.csv
```

Bu komut hiçbir şey yazmaz. Fiş ve ürün sayısını, tarih aralığını ve olası yazım hatalarını gösterir: aynı ürünün farklı birimle yazılması ya da birim fiyatı o ürünün medyanından 4 kat sapan satırlar (en sık neden: 500 g için `0,5` yerine `500` yazmak). Sorun yoksa `--kuru` olmadan çalıştır.

Aynı dosyayı yeniden yüklersen kayıtlı fişler atlanır (aynı gün, mağaza, ürün ve tutar). Böylece dosyaya yeni fişler ekleyip tamamını tekrar yükleyebilirsin.
