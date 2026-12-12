import json
from datetime import date
from decimal import Decimal

import httpx

from sepet.toplayici import izmir_hal
from sepet.toplayici.nazik import NazikIstemci


def kayit(tarih, ad, ort, birim="kg"):
    return {"TARIH": f"{tarih}T00:00:00", "MAL_TURU": "SEBZE", "MAL_ADI": ad, "BIRIM": birim,
            "ASGARI_UCRET": 1.0, "AZAMI_UCRET": 2.0, "ORTALAMA_UCRET": ort}


def test_kayit_coz_ve_ad_normalle():
    k = izmir_hal.kayit_coz(kayit("2024-01-02", "ARMUT  S.MARIA ", 25))
    assert k == izmir_hal.HalKaydi(date(2024, 1, 2), "ARMUT S.MARIA", "kg", Decimal("25"))
    assert izmir_hal.kayit_coz(kayit("2024-01-02", "X", 0)) is None  # sıfır fiyat atlanır
    assert izmir_hal.kayit_coz({"MAL_ADI": "X"}) is None  # eksik alan
    assert izmir_hal.kayit_coz(kayit("2024-01-02", "MAYDANOZ", 5, "BAĞ")).birim is None


def test_sayfalama_ve_baslangicta_durma():
    # Yeni → eski sıralı 5 kayıt, sayfa boyu 2.
    hepsi = [
        kayit("2026-12-10", "DOMATES", 40),
        kayit("2026-12-10", "BİBER", 60),
        kayit("2026-12-01", "DOMATES", 35),
        kayit("2026-11-30", "DOMATES", 30),  # başlangıçtan eski: okuma burada biter
        kayit("2026-11-29", "DOMATES", 29),
    ]
    istekler = []

    def isleyici(istek):
        if istek.url.path == "/robots.txt":
            return httpx.Response(404)
        q = istek.url.params
        istekler.append((int(q["offset"]), q["sort"], q["resource_id"]))
        o, n = int(q["offset"]), int(q["limit"])
        return httpx.Response(200, text=json.dumps({"success": True, "result": {"records": hepsi[o:o + n]}}))

    c = NazikIstemci(istemci=httpx.Client(transport=httpx.MockTransport(isleyici)), uyu=lambda _: None)
    sonuc = izmir_hal.kayitlari_cek(c, {"domates"}, date(2026, 12, 1), "kaynak-1", "https://portal.test/api", sayfa=2)
    assert [(k.tarih, k.ortalama) for k in sonuc] == [(date(2026, 12, 10), 40), (date(2026, 12, 1), 35)]
    assert istekler == [(0, "TARIH desc", "kaynak-1"), (2, "TARIH desc", "kaynak-1")]
