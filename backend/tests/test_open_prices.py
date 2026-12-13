import json
from datetime import date
from decimal import Decimal

import httpx
import pytest

from sepet.modeller import KAYNAK_KODLARI
from sepet.toplayici import KAYNAKLAR, open_prices
from sepet.toplayici.nazik import NazikIstemci


def kayit(tarih, barkod, fiyat, para="TRY", indirimli=False, ad=None, **ek):
    return {"type": "PRODUCT", "product_code": barkod, "price": fiyat, "currency": para, "date": tarih,
            "price_is_discounted": indirimli, "duplicate_of": None, "owner": "biri",
            "product": {"product_name": ad} if ad else None, **ek}


def test_kaynak_listeleri_ayni():
    assert set(KAYNAKLAR) == set(KAYNAK_KODLARI)


def test_barkod_normalle():
    assert open_prices.barkod_normalle(" 8690 5044 10911 ") == "8690504410911"
    with pytest.raises(ValueError):
        open_prices.barkod_normalle("https://ornek.test/urun")


def test_fiyat_coz():
    f = open_prices.fiyat_coz(kayit("2026-01-03", "86900000000", 46.0, ad="Süt"))
    assert f == open_prices.OpFiyat(date(2026, 1, 3), "86900000000", Decimal("46.0"), False, "Süt")
    assert open_prices.fiyat_coz(kayit("2026-01-03", "1", 46.0, para="EUR")) is None
    assert open_prices.fiyat_coz(kayit("2026-01-03", "1", 0)) is None
    assert open_prices.fiyat_coz(kayit("2026-01-03", "1", 5, duplicate_of=7)) is None
    assert open_prices.fiyat_coz(kayit("2026-01-03", "1", 5, type="CATEGORY")) is None
    assert open_prices.fiyat_coz(kayit("dün", "1", 5)) is None
    assert not hasattr(f, "owner")  # fiyatı giren kişi saklanmaz


def _istemci(sayfalar, istekler):
    def isleyici(istek):
        if istek.url.path == "/robots.txt":
            return httpx.Response(404)
        q = dict(istek.url.params)
        istekler.append(q)
        no = int(q["page"])
        return httpx.Response(200, text=json.dumps({"items": sayfalar[no - 1], "pages": len(sayfalar)}))

    return NazikIstemci(istemci=httpx.Client(transport=httpx.MockTransport(isleyici)), uyu=lambda _: None)


def test_fiyatlari_cek_sayfalar_ve_tl_suzer():
    istekler = []
    c = _istemci([[kayit("2026-02-01", "123456789", 50)], [kayit("2026-01-01", "123456789", 45)]], istekler)
    sonuc = open_prices.fiyatlari_cek(c, "123456789", api="https://op.test/api/v1/prices", sayfa=1)
    assert [f.fiyat for f in sonuc] == [50, 45]
    assert [(q["product_code"], q["currency"], q["page"]) for q in istekler] == [
        ("123456789", "TRY", "1"), ("123456789", "TRY", "2")]


def test_ozet_seri_olabilecek_barkodu_one_alir():
    fiyatlar = [
        open_prices.OpFiyat(date(2026, 1, 3), "111111111", Decimal(10), False, "Tek ay"),
        open_prices.OpFiyat(date(2026, 1, 9), "111111111", Decimal(11), False, None),
        open_prices.OpFiyat(date(2026, 1, 5), "222222222", Decimal(20), False, None),
        open_prices.OpFiyat(date(2026, 3, 5), "222222222", Decimal(22), False, "İki ay"),
    ]
    [ilk, ikinci] = open_prices.ozetle(fiyatlar)
    assert (ilk.barkod, ilk.ay_sayisi, ilk.ad) == ("222222222", 2, "İki ay")
    assert (ikinci.barkod, ikinci.fiyat_sayisi, ikinci.ay_sayisi) == ("111111111", 2, 1)
