# Örnek veri (uydurma)

Bu klasördeki dosyalar **gerçek değil**. Sistemi denemek ve testleri çalıştırmak için rastgele üretildi.

- `fisler.csv`: iki hayali market ("Market A", "Market B") için 14 aylık uydurma fiş satırları. Fiyatlar hiçbir gerçek marketten alınmadı.
- `resmi_gida_UYDURMA.csv`: TÜİK gıda endeksine **benzeyen ama uydurma** bir seri. Gerçek seri için `sepet evds-cek` komutunu kullan.

## Fiş CSV biçimi

| sütun | örnek | açıklama |
|---|---|---|
| tarih | 2026-01-05 | YYYY-AA-GG |
| zincir | Market A | boş bırakılabilir |
| sube | Merkez | boş bırakılabilir |
| urun | Makarna 500 g | sepetteki ürünün adı; aynı ürün hep aynı adla yazılmalı |
| birim | kg | kg, l ya da adet |
| kategori | Temel Gıda | boş bırakılabilir |
| adet | 3 | kaç paket alındı |
| paket_miktari | 0.5 | bir paketin içeriği, `birim` cinsinden |
| tutar | 90 | satırın toplam tutarı, TL (`1.234,50` biçimi de olur) |

Tartılan ürünlerde (domates gibi) `adet` 1, `paket_miktari` tartılan kilo olur.
