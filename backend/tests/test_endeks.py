from datetime import date

import pytest

from sepet.endeks import (
    Gozlem,
    birim_fiyat,
    harcama_agirliklari,
    kisisel_endeks,
    yeniden_bazla,
    yillik_degisim,
    zincirle,
)


def g(urun, y, a, fiyat, harcama=100.0, gun=15):
    return Gozlem(urun, date(y, a, gun), fiyat, harcama)


def test_birim_fiyat_paket_ve_adetten_hesaplanir():
    assert birim_fiyat(90, adet=3, paket_miktari=0.5) == pytest.approx(60)


def test_birim_fiyat_sifir_miktari_reddeder():
    with pytest.raises(ValueError):
        birim_fiyat(10, adet=0, paket_miktari=1)


def test_tek_urun_endeksi_fiyat_oranini_izler():
    e = kisisel_endeks([g(1, 2026, 1, 10), g(1, 2026, 2, 11), g(1, 2026, 3, 12.1)])
    assert [round(n.endeks, 6) for n in e] == [100, 110, 121]
    assert e[0].aylik_degisim is None
    assert e[1].aylik_degisim == pytest.approx(10)


def test_agirliklar_harcama_payidir():
    w = harcama_agirliklari([g(1, 2026, 1, 1, harcama=300), g(2, 2026, 1, 1, harcama=100)])
    assert w == {1: 0.75, 2: 0.25}


def test_iki_urunlu_laspeyres_bagi():
    # Ağırlıklar 0,75 / 0,25. Ürün 1 %20, ürün 2 %0 artıyor -> bağ 1,15.
    gozlemler = [g(1, 2026, 1, 10), g(1, 2026, 2, 12), g(2, 2026, 1, 5), g(2, 2026, 2, 5)]
    e = kisisel_endeks(gozlemler, agirliklar={1: 0.75, 2: 0.25})
    assert e[-1].endeks == pytest.approx(115)


def test_ay_ici_coklu_gozlemde_medyan_kullanilir():
    gozlemler = [g(1, 2026, 1, 10), g(1, 2026, 2, 9, gun=1), g(1, 2026, 2, 11, gun=10), g(1, 2026, 2, 100, gun=20)]
    # Şubat medyanı 11; tek uç değer (100) sonucu bozmaz.
    assert kisisel_endeks(gozlemler)[-1].endeks == pytest.approx(110)


def test_eksik_ay_tasinir_ve_kapsama_duser():
    gozlemler = [
        g(1, 2026, 1, 10, harcama=100), g(1, 2026, 2, 10, harcama=100), g(1, 2026, 3, 10, harcama=100),
        g(2, 2026, 1, 20, harcama=100), g(2, 2026, 3, 30, harcama=100),  # Şubat'ta alınmadı
    ]
    e = kisisel_endeks(gozlemler, agirliklar={1: 0.5, 2: 0.5})
    subat, mart = e[1], e[2]
    assert subat.endeks == pytest.approx(100)  # ürün 2 taşındı, değişim yok
    assert subat.kapsama == pytest.approx(1 / 2)  # ürün 2'nin ağırlığı gözlenmedi
    # Mart'ta ürün 2'nin %50'lik artışı tek seferde yansır: bağ = (1 + 1,5) / 2
    assert mart.endeks == pytest.approx(125)
    assert mart.kapsama == pytest.approx(1)


def test_tasima_siniri_asilinca_urun_endeksten_cikar():
    gozlemler = [g(1, 2026, 1, 10), g(1, 2026, 2, 10), g(1, 2026, 3, 10), g(2, 2026, 1, 20), g(2, 2026, 3, 40)]
    e = kisisel_endeks(gozlemler, en_cok_tasima=0)
    # Ürün 2 Şubat'ta yok: Şubat ve Mart bağlarına girmez, endeks yalnız ürün 1'i izler.
    assert [n.endeks for n in e] == pytest.approx([100, 100, 100])


def test_bos_girdi_bos_endeks():
    assert kisisel_endeks([]) == []


def test_yeniden_bazla():
    assert yeniden_bazla({(2026, 1): 50, (2026, 2): 55}, (2026, 1)) == {(2026, 1): 100, (2026, 2): 110}


def test_zincirleme_degisimleri_korur():
    eski = {(2025, 11): 3000.0, (2025, 12): 3030.0, (2026, 1): 3100.0}  # 2003=100 benzeri
    yeni = {(2025, 12): 101.0, (2026, 1): 103.0, (2026, 2): 104.03}  # 2025=100 benzeri
    s = zincirle(eski, yeni)
    # Son ortak ay 2026-01: oradan sonrası yeni seri, öncesi yeni ölçeğe çekilmiş eski seri.
    assert s[(2026, 2)] == pytest.approx(104.03)
    assert s[(2025, 12)] / s[(2025, 11)] == pytest.approx(3030 / 3000)
    assert s[(2026, 2)] / s[(2026, 1)] == pytest.approx(1.01)


def test_zincirleme_ortak_ay_yoksa_hata():
    with pytest.raises(ValueError):
        zincirle({(2025, 1): 1.0}, {(2026, 1): 1.0})


def test_yillik_degisim():
    seri = {(2025, 3): 100.0, (2026, 2): 125.0, (2026, 3): 130.0}
    assert yillik_degisim(seri) == {(2026, 3): pytest.approx(30)}
