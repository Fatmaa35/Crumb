from decimal import Decimal

import pytest

from sepet.toplayici import sok


def test_urun_yolu_kabul_ve_ret():
    assert sok.urun_yolu("https://www.sokmarket.com.tr/mis-sut-1-l-p-6044") == "/mis-sut-1-l-p-6044"
    assert sok.urun_yolu("/mis-sut-1-l-p-6044") == "/mis-sut-1-l-p-6044"
    for kotu in [
        "https://www.migros.com.tr/sut-p-1",  # başka site
        "http://www.sokmarket.com.tr/mis-sut-p-1",  # https değil
        "https://www.sokmarket.com.tr/arama?q=sut",  # arama sayfası
        "https://www.sokmarket.com.tr/sut-c-470",  # kategori sayfası
        "https://www.sokmarket.com.tr/mis-sut-p-1?x=1",  # sorgu dizgisi
    ]:
        with pytest.raises(ValueError):
            sok.urun_yolu(kotu)


def test_tl_coz():
    assert sok.tl_coz("65,00") == Decimal("65.00")
    assert sok.tl_coz("1.234,50 ₺") == Decimal("1234.50")
    assert sok.tl_coz("72.5") == Decimal("72.5")
    with pytest.raises(ValueError):
        sok.tl_coz("0,00")


def test_json_ld_once_gelir():
    html = """<script type="application/ld+json">{"@type":"Product","name":"Süt",
    "offers":{"@type":"Offer","price":"65.00","priceCurrency":"TRY"}}</script><span>99,00 ₺</span>"""
    assert sok.fiyat_oku(html) == sok.Okuma(Decimal("65.00"), "json-ld")


def test_itemprop():
    html = '<meta itemprop="price" content="72,50"><span>72,50₺</span>'
    assert sok.fiyat_oku(html) == sok.Okuma(Decimal("72.50"), "itemprop")


def test_metinde_tek_fiyat():
    html = "<h1>Mis Süt 1 L</h1><div>65<span>,00</span>₺</div><p>Toplam 65,00 ₺</p>"
    # Hem '65<span>,00</span>₺' hem '65,00 ₺' aynı değer: tek fiyat → kabul
    assert sok.fiyat_oku(html) == sok.Okuma(Decimal("65.00"), "metin")


def test_iki_farkli_fiyat_varsa_tahmin_yok():
    # Eski fiyat + kampanya fiyatı: hangisinin ödendiği belli değil, kayıt yazılmaz.
    html = "<s>79,90 ₺</s><b>65,00 ₺</b>"
    assert sok.fiyat_oku(html) == sok.Okuma(None, "belirsiz")


def test_fiyat_yok():
    assert sok.fiyat_oku("<html>Ürün bulunamadı</html>") == sok.Okuma(None, "bulunamadi")


def test_yabanci_para_birimi_json_ld_atlanir():
    html = '<script type="application/ld+json">{"@type":"Product","offers":{"price":"3","priceCurrency":"EUR"}}</script>'
    assert sok.fiyat_oku(html).fiyat is None


def test_metin_yolu_script_icini_saymaz_ve_binlik_ayiricli():
    html = "<script>var x='9,99 ₺'</script><div>1.249<span>,90</span> ₺</div>"
    assert sok.fiyat_oku(html) == sok.Okuma(Decimal("1249.90"), "metin")
