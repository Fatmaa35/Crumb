"""Dış fiyat kaynakları için toplayıcılar.

Yalnızca kullanım koşulları ve robots.txt izin veren kaynaklar burada.
Hangi sitenin neden olmadığı: docs/VERI_ERISIMI.md.
"""

KAYNAKLAR = {
    "sok": {
        "ad": "ŞOK raf fiyatı (sokmarket.com.tr)",
        "tur": "raf",
        "not": "Sitede o gün görünen fiyat. Kampanyalı fiyat olabilir; mağaza fiyatıyla aynı olmayabilir.",
    },
    "izmir-hal": {
        "ad": "İzmir hal ortalama fiyatı (toptan)",
        "tur": "hal",
        "not": "Toptan hal fiyatıdır, market rafındaki fiyat değildir. "
        "Kaynak: İzmir Büyükşehir Belediyesi Açık Veri Portalı, CC BY 4.0.",
    },
    "open-prices": {
        "ad": "Open Prices gönüllü fiyatları (Türkiye, TL)",
        "tur": "gonullu",
        "not": "Gönüllülerin raf etiketi ve fişlerden girdiği fiyatlar; şehir ve market karışıktır, "
        "Türkiye'de veri çok azdır. Kaynak: Open Prices (Open Food Facts katkıcıları), ODbL.",
    },
}
