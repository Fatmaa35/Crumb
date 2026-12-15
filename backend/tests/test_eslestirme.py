"""Ortak eşleştirme katmanı: aile anahtarı, benzerlik, birim fiyat."""

from datetime import date

from sepet import eslestirme as e


def test_aile_anahtari_paket_boyutunu_atar():
    assert e.aile_anahtari("FİLİZ MAKARNA 500 G") == "FILIZ MAKARNA"
    assert e.aile_anahtari("Filiz Makarna 400g") == "FILIZ MAKARNA"
    assert e.aile_anahtari("Süt Tam Yağlı 1 L") == "SUT TAM YAGLI"
    assert e.aile_anahtari("SÜT TAM YAĞLI 1,5 LT") == "SUT TAM YAGLI"
    assert e.aile_anahtari("Ayran 6X200 ML") == "AYRAN"
    assert e.aile_anahtari("Yumurta 15'Lİ") == "YUMURTA"
    assert e.aile_anahtari("Yumurta 10 LU") == "YUMURTA"
    assert e.aile_anahtari("DOMATES KG") == "DOMATES"
    assert e.aile_anahtari("1 KG") == "1 KG"  # boyuttan başka bir şey yoksa ad korunur
    # Ürün adının parçası olan sayı atılmaz
    assert e.aile_anahtari("Kola Zero %0 Şeker 1 L") == "KOLA ZERO %0 SEKER"


def test_benzerlik_turkce_harf_ve_boyut_farkini_yok_sayar():
    assert e.benzerlik("Süt Tam Yağlı 1 L", "SUT TAM YAGLI 1,5 LT") == 1.0
    assert e.benzerlik("Pınar Süt 1 L", "Süt") < 0.75
    assert 0.6 < e.benzerlik("Süt", "Süt Tozu") < 0.75
    assert e.benzerlik("Domates", "Salatalık") == 0.0
    # OCR tek harf yanlış okusa da eşleşir
    assert e.benzerlik("TEREYAĞI 250 G", "TEREYAGl 250 G") == 1.0


def test_en_iyi_eslesme_esik_ve_esitlikte_kisa_ad():
    adaylar = {1: "Süt 1 L", 2: "Süt Tozu 500 g", 3: "Domates"}
    assert e.en_iyi_eslesme("süt", adaylar) == (1, 1.0)
    assert e.en_iyi_eslesme("patlıcan", adaylar) is None


def test_sorgu_kapsama():
    assert e.sorgu_kapsama("süt", "Süt Tam Yağlı 1 L") == 1.0
    assert e.sorgu_kapsama("tam yağlı süt", "Süt Tam Yağlı 1 L") == 1.0
    assert e.sorgu_kapsama("beyaz peynir", "Süt Tam Yağlı 1 L") == 0.0


def test_alim_birim_ve_paket_fiyati():
    a = e.Alim(date(2026, 1, 5), 1, "Makarna 500 g", "kg", adet=3, paket_miktari=0.5, tutar=90)
    assert a.miktar == 1.5
    assert a.birim_fiyat == 60
    assert a.paket_fiyati == 30
    assert a.aile == ("MAKARNA", "kg")


def test_miktar_metni():
    assert e.miktar_metni(0.5, "kg") == "500 g"
    assert e.miktar_metni(1.5, "l") == "1,5 L"
    assert e.miktar_metni(0.25, "l") == "250 ml"
    assert e.miktar_metni(10, "adet") == "10 adet"
