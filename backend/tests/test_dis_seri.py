"""Dış seriler kişisel endeksten ayrı kalmalı ve kendi etiketleriyle gelmeli."""

from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from sepet import servis
from sepet.modeller import Taban


@pytest.fixture
def s():
    motor = create_engine("sqlite://")
    Taban.metadata.create_all(motor)
    with sessionmaker(motor)() as oturum:
        yield oturum


def test_dis_seri_kisisel_endeksi_degistirmez(s):
    servis.fis_ekle(s, date(2026, 1, 5), "A", "", [servis.SatirGirdi("Süt", "l", 1, 1, 50)])
    servis.fis_ekle(s, date(2026, 2, 5), "A", "", [servis.SatirGirdi("Süt", "l", 1, 1, 55)])
    once = servis.karsilastirma(s, None)

    sut = servis.izlenen_ekle(s, "sok", "/mis-sut-1-l-p-1", "Mis süt 1 L", "l", 1)
    yag = servis.izlenen_ekle(s, "sok", "/yag-5-l-p-2", "Ayçiçek yağı 5 L", "l", 5)
    for t, f_sut, f_yag in [(date(2026, 1, 3), 60, 400), (date(2026, 1, 20), 60, 400), (date(2026, 2, 3), 66, 400)]:
        servis.fiyat_yaz(s, sut, t, f_sut)
        servis.fiyat_yaz(s, yag, t, f_yag)

    assert servis.karsilastirma(s, None) == once  # fiş endeksi aynı kaldı

    [seri] = servis.dis_seriler(s)
    assert seri["kaynak"] == "sok" and seri["tur"] == "raf"
    assert seri["agirlik"] == "eşit ağırlıklı" and seri["urun_sayisi"] == 2
    assert seri["baz"] == "2026-01 = 100"
    # Süt %10 arttı, yağ sabit; eşit ağırlıkla bağ = 1.05
    assert [a["endeks"] for a in seri["aylar"]] == [100.0, 105.0]
    assert seri["aylar"][1]["kapsama"] == 1.0


def test_birim_fiyat_paket_miktarina_bolunur(s):
    u = servis.izlenen_ekle(s, "sok", "/pirinc-p-3", "Pirinç 2,5 kg", "kg", 2.5)
    servis.fiyat_yaz(s, u, date(2026, 3, 1), 200)
    servis.fiyat_yaz(s, u, date(2026, 3, 1), 210)  # aynı gün yeniden yazılır
    from sepet.modeller import FiyatGozlemi

    g = s.get(FiyatGozlemi, (u.id, date(2026, 3, 1)))
    assert float(g.fiyat) == 210 and float(g.birim_fiyat) == 84


def test_hal_serisi_kendi_notuyla_gelir_ve_bazlanamazsa_soyler(s):
    servis.fis_ekle(s, date(2025, 6, 1), "A", "", [servis.SatirGirdi("Süt", "l", 1, 1, 50)])
    d = servis.izlenen_ekle(s, "izmir-hal", "DOMATES", "Domates", "kg")
    servis.fiyat_yaz(s, d, date(2026, 1, 2), 30)
    [seri] = servis.dis_seriler(s)
    assert "toptan" in seri["not"].lower() and "CC BY 4.0" in seri["not"]
    assert seri["baz"] == "serinin ilk ayı = 100"  # kişisel serinin ilk ayında hal verisi yok


def test_ayni_urun_iki_kez_izlenmez_ve_bilinmeyen_kaynak(s):
    servis.izlenen_ekle(s, "izmir-hal", "DOMATES", "Domates", "kg")
    with pytest.raises(ValueError):
        servis.izlenen_ekle(s, "izmir-hal", "DOMATES", "Domates", "kg")
    with pytest.raises(ValueError):
        servis.izlenen_ekle(s, "migros", "/x-p-1", "X", "kg")


def test_ayni_fis_ikinci_kez_taninir(s):
    satirlar = [servis.SatirGirdi("Süt", "l", 1, 1, 50), servis.SatirGirdi("Ekmek", "adet", 2, 1, 20)]
    assert not servis.ayni_fis_var_mi(s, date(2026, 1, 5), "A", "", satirlar)
    servis.fis_ekle(s, date(2026, 1, 5), "A", "", satirlar)
    assert servis.ayni_fis_var_mi(s, date(2026, 1, 5), "A", "", list(reversed(satirlar)))
    assert not servis.ayni_fis_var_mi(s, date(2026, 1, 5), "A", "", satirlar[:1])  # farklı içerik
    assert not servis.ayni_fis_var_mi(s, date(2026, 1, 5), "B", "", satirlar)  # farklı mağaza
    servis.fis_ekle(s, date(2026, 1, 6), None, "", satirlar)
    assert servis.ayni_fis_var_mi(s, date(2026, 1, 6), None, "", satirlar)  # mağazasız fiş


def test_az_veri_acikca_soylenir(s):
    u = servis.izlenen_ekle(s, "open-prices", "123456789", "Süt 1 L", "l", 1)
    servis.fiyat_yaz(s, u, date(2026, 1, 3), 40)
    [seri] = servis.dis_seriler(s)
    assert seri["kaynak"] == "open-prices" and seri["tur"] == "gonullu"
    assert any("Yalnız 1 ürün" in x for x in seri["uyarilar"])
    assert any("iki ay yok" in x for x in seri["uyarilar"])


def test_yeterli_veride_uyari_yok(s):
    urunler = [servis.izlenen_ekle(s, "sok", f"/u-p-{i}", f"Ürün {i}", "adet", 1) for i in range(5)]
    for u in urunler:
        servis.fiyat_yaz(s, u, date(2026, 1, 3), 10)
        servis.fiyat_yaz(s, u, date(2026, 2, 3), 11)
    [seri] = servis.dis_seriler(s)
    assert seri["uyarilar"] == []
