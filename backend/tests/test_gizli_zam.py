"""Gizli zam: paket küçülmesi yakalanır, iki boyutu yan yana almak yakalanmaz."""

from datetime import date

from sepet import gizli_zam
from sepet.eslestirme import Alim


def al(gun, ad, paket, tutar, adet=1, urun_id=None, zincir="ŞOK", birim="kg"):
    y, m, d = gun
    return Alim(date(y, m, d), urun_id or hash(ad) % 1000, ad, birim, adet, paket, tutar, zincir)


def test_ayni_fiyata_kucuk_paket_gizli_zamdir():
    alimlar = [
        al((2026, 1, 5), "Makarna 500 g", 0.5, 25),
        al((2026, 2, 5), "Makarna 500 g", 0.5, 25),
        al((2026, 3, 5), "Makarna 400 g", 0.4, 25),
        al((2026, 4, 5), "Makarna 400 g", 0.4, 50, adet=2),
    ]
    sonuc = gizli_zam.bul(alimlar)
    [o] = sonuc["olaylar"]
    assert o["tur"] == "gizli"
    assert (o["eski_miktar_metni"], o["yeni_miktar_metni"]) == ("500 g", "400 g")
    assert o["kuculme_yuzde"] == 20.0
    assert o["paket_fiyat_degisim_yuzde"] == 0.0
    assert o["birim_fiyat_degisim_yuzde"] == 25.0
    assert (o["eski_birim_fiyat"], o["yeni_birim_fiyat"]) == (50.0, 62.5)
    assert o["gizli_pay_yuzde"] == 100
    assert o["guven"] == "yuksek"
    # 3 paket x 400 g = 1,2 kg; eski kilo fiyatıyla 60 TL olurdu, 75 TL ödendi
    assert o["fazladan_odenen"] == 15.0
    assert o["son_eski_tarih"] == "2026-02-05" and o["ilk_yeni_tarih"] == "2026-03-05"
    assert sonuc["toplam_fazladan"] == 15.0


def test_paket_fiyati_da_artarsa_kismen_gizli():
    alimlar = [al((2026, 1, 5), "Deterjan 5 kg", 5, 200), al((2026, 3, 5), "Deterjan 4 kg", 4, 220)]
    [o] = gizli_zam.bul(alimlar)["olaylar"]
    assert o["tur"] == "kismen"
    assert o["birim_fiyat_degisim_yuzde"] == 37.5  # 40 -> 55 TL/kg
    assert o["gizli_pay_yuzde"] == 67  # küçülme tek başına %25; 25/37,5
    assert o["guven"] == "dusuk"  # her boyutta tek fiş


def test_fiyati_da_orantili_dusen_kucuk_paket_uyari_vermez():
    alimlar = [al((2026, 1, 5), "Peynir 1 kg", 1, 300), al((2026, 2, 5), "Peynir 500 g", 0.5, 148)]
    assert gizli_zam.bul(alimlar)["olaylar"] == []


def test_iki_boyutu_donusumlu_almak_kuculme_sayilmaz():
    alimlar = [
        al((2026, 1, 5), "Pirinç 1 kg", 1, 80),
        al((2026, 2, 5), "Pirinç 500 g", 0.5, 45),
        al((2026, 3, 5), "Pirinç 1 kg", 1, 82),
    ]
    assert gizli_zam.bul(alimlar)["olaylar"] == []


def test_buyuyen_paket_ve_farkli_birim_ayri_tutulur():
    alimlar = [
        al((2026, 1, 5), "Su 0,5 L", 0.5, 10, birim="l"),
        al((2026, 2, 5), "Su 1 L", 1.0, 15, birim="l"),
        al((2026, 1, 5), "Su", 6, 60, birim="adet"),
    ]
    assert gizli_zam.bul(alimlar)["olaylar"] == []


def test_ad_ayni_kalsa_da_paket_icerigi_kuculurse_yakalanir():
    alimlar = [al((2026, 1, 5), "Çikolata", 0.08, 30, urun_id=7), al((2026, 2, 5), "Çikolata", 0.07, 30, urun_id=7)]
    [o] = gizli_zam.bul(alimlar)["olaylar"]
    assert o["eski_miktar_metni"] == "80 g" and o["yeni_miktar_metni"] == "70 g"
