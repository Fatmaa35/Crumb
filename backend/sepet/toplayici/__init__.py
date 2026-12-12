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
}
