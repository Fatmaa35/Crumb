"""Akıllı liste: alma zamanı gelenler ve listenin tahmini tutarı."""

from datetime import date, timedelta

from sepet import liste
from sepet.eslestirme import Alim

BUGUN = date(2026, 3, 31)


def al(gun_once, ad, tutar, paket=1.0, adet=1, zincir="Migros", birim="l", urun_id=1):
    return Alim(BUGUN - timedelta(days=gun_once), urun_id, ad, birim, adet, paket, tutar, zincir)


def gecmis():
    return [
        # Süt: her 7 günde bir, son alım 8 gün önce -> zamanı geldi
        *[al(8 + 7 * i, "Süt 1 L", 40, adet=2) for i in range(5)],
        # Deterjan: 30 günde bir, son alım 10 gün önce -> sonra
        *[al(10 + 30 * i, "Deterjan 4 kg", 300, paket=4, birim="kg", urun_id=2) for i in range(3)],
        # Peynir: bir kez alındı -> öneri yok
        al(3, "Beyaz Peynir 500 g", 150, paket=0.5, birim="kg", urun_id=3),
        # Kahve: 10 günde bir ama son alım 200 gün önce -> artık alınmıyor
        *[al(200 + 10 * i, "Kahve 100 g", 90, paket=0.1, birim="kg", urun_id=4) for i in range(3)],
    ]


def test_oneriler_zamani_gelen_ve_sik_alinan():
    o = liste.oneriler(gecmis(), BUGUN)
    assert [x["urun"] for x in o["zamani_gelen"]] == ["Süt 1 L"]
    sut = o["zamani_gelen"][0]
    assert sut["aralik_gun"] == 7 and sut["gecikme_gun"] == 1 and sut["durum"] == "zamani_geldi"
    assert sut["her_zamanki_miktar_metni"] == "2 x 1 L" and sut["tahmini_tutar"] == 40.0
    assert o["tahmini_toplam"] == 40.0
    assert [x["urun"] for x in o["sik_alinan"]] == ["Süt 1 L", "Deterjan 4 kg"]
    assert all(x["urun"] != "Kahve 100 g" for x in o["sik_alinan"])


def test_tahmin_kisa_adla_eslesir_ve_bilinmeyeni_ayri_sayar():
    t = liste.tahmin([{"ad": "süt", "adet": 3}, {"ad": "deterjan", "adet": None}, {"ad": "muz", "adet": None}],
                     gecmis(), BUGUN)
    sut, det, muz = t["kalemler"]
    assert sut["eslesen"] == "Süt 1 L" and sut["tahmini_tutar"] == 60.0 and sut["miktar_metni"] == "3 x 1 L"
    assert det["tahmini_tutar"] == 300.0
    assert muz["eslesen"] is None and muz["tahmini_tutar"] is None
    assert (t["toplam"], t["bilinmeyen"]) == (360.0, 1)


def test_tahmin_baska_markette_daha_ucuzsa_soyler():
    alimlar = gecmis() + [al(4, "Süt 1 L", 34, adet=2, zincir="ŞOK")]
    sut = liste.tahmin([{"ad": "süt"}], alimlar, BUGUN)["kalemler"][0]
    assert sut["son_zincir"] == "ŞOK"  # en son ŞOK'tan alındı, en ucuz da orası: ayrıca söylenmez
    assert sut["en_ucuz_zincir"] is None
    alimlar = gecmis() + [al(12, "Süt 1 L", 34, adet=2, zincir="ŞOK")]
    sut = liste.tahmin([{"ad": "süt"}], alimlar, BUGUN)["kalemler"][0]
    assert (sut["son_zincir"], sut["en_ucuz_zincir"], sut["en_ucuz_tutar"]) == ("Migros", "ŞOK", 34.0)


def test_paket_kuculunce_her_zamanki_paket_sayisi_yeni_boyla():
    # Makarna 500 g iki paket alınıyordu; paket 400 g oldu, yine iki paket alınıyor.
    alimlar = [
        *[al(60 + 7 * i, "Makarna 500 g", 50, paket=0.5, adet=2, birim="kg", urun_id=5) for i in range(4)],
        *[al(4 + 7 * i, "Makarna 400 g", 50, paket=0.4, adet=2, birim="kg", urun_id=6) for i in range(3)],
    ]
    t = liste.tahmin([{"ad": "makarna", "adet": None}], alimlar, BUGUN)["kalemler"][0]
    assert t["eslesen"] == "Makarna 400 g"
    assert t["miktar_metni"] == "2 x 400 g" and t["tahmini_tutar"] == 50.0


def test_tartilan_urunde_ortanca_miktar():
    alimlar = [al(3 + 7 * i, "Domates", 40 * m, paket=m, birim="kg", urun_id=7) for i, m in enumerate([1.2, 0.8, 1.0])]
    t = liste.tahmin([{"ad": "domates", "adet": None}], alimlar, BUGUN)["kalemler"][0]
    assert t["miktar_metni"] == "1 kg" and t["tahmini_tutar"] == 40.0
