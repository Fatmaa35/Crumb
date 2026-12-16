"""Gerçek fiş fotoğraflarıyla regresyon testleri ve onlarda görülen OCR hatalarına göre ayrıştırıcı testleri.

Beklenen değerler tests/veri/gercek_fisler/beklenen.json içinde, fotoğraflardan gözle yazıldı.
"""

import json
from datetime import date
from pathlib import Path

import pytest

from sepet.fis_okuma.ayristir import ad_duzelt, ayristir

VERI = Path(__file__).parent / "veri" / "gercek_fisler"
BEKLENEN = json.loads((VERI / "beklenen.json").read_text(encoding="utf-8"))


# --- Ayrıştırıcı: gerçek fişlerde görülen OCR biçimleri ---------------------------------


def test_kilo_satiri_k6_ve_tl_ekiyle_okunur():
    fis = ayristir([
        "FIS NO:0012",
        "1,44 K6 X 1,65 TL",
        "DOMATES           x08     *2,38",
        "TOPLAM                    *2,38",
    ])
    (s,) = fis.satirlar
    assert s.urun.startswith("DOMATES") and s.tutar == 2.38
    assert s.birim == "kg" and s.paket_miktari == pytest.approx(1.44)


@pytest.mark.parametrize("kdv", ["x08", "z08", "Z08", "208", "%1."])
def test_bozuk_kdv_isareti_ada_girmez(kdv):
    fis = ayristir(["FIS NO:1", f"SUT 1LT Y.        {kdv}     *1,65", "TOPLAM *1,65"])
    assert fis.satirlar[0].urun == "SUT 1LT Y"


def test_kesir_cizgisiyle_okunan_kurus():
    fis = ayristir(["FIS NO:1", "SU 1,5 LT   %08   *1/80", "TOPLAM *1,80"])
    assert fis.satirlar[0].tutar == 1.80


def test_bitisik_okunan_tarih_ve_unvandan_zincir():
    fis = ayristir([
        "SOKMARKETLERTICA.S",
        "TARIH:2710712024  SAAT:12:30",
        "FIS NO:0045",
        "ULKER RULOKAT 204 GR   %1   *37,50",
        "TOPLAM *37,50",
    ])
    assert fis.zincir == "ŞOK"
    assert fis.tarih == date(2024, 7, 27)


def test_karta_ait_tarih_toplamdan_sonra_urunleri_kesmez():
    fis = ayristir([
        "TARIH:01.02.2024",
        "FIS NO:0007",
        "EKMEK        %1   *10,00",
        "PEYNIR       %1   *90,00",
        "TOPKDV            *1,00",
        "TOPLAM           *100,00",
        "KREDI KARTI      *100,00",
        "TARIH:01.02.2024 FIS NO:0007",
    ])
    assert [s.tutar for s in fis.satirlar] == [10.00, 90.00]
    assert fis.toplam == 100.00


def test_toplam_ocr_ile_toplm_okunsa_da_bulunur():
    fis = ayristir(["FIS NO:3", "EKMEK   %1   *10,00", "TOPLM   *10,00"])
    assert fis.toplam == 10.00
    assert len(fis.satirlar) == 1


def test_etiketler_ve_tutarlar_ayri_sutunda_okunursa_toplam_eslenir():
    fis = ayristir(["FIS NO:3", "EKMEK   %1   *10,00", "TOPKDV", "TOPLAM", "*0,10", "*10,00"])
    assert fis.toplam == 10.00


def test_ad_icinde_I_harfi_bir_okunur():
    assert ad_duzelt("SUT ILT Y.") == "SUT 1LT Y."


# --- Fotoğraftan uçtan uca -------------------------------------------------------------


def _oku(ad: str, dondur: int | None = None):
    pytest.importorskip("rapidocr")
    cv2 = pytest.importorskip("cv2")
    from sepet.fis_okuma.okuyucu import fis_oku

    veri = (VERI / ad).read_bytes()
    if dondur is not None:
        import numpy as np

        img = cv2.imdecode(np.frombuffer(veri, np.uint8), cv2.IMREAD_COLOR)
        img = cv2.rotate(img, dondur)
        veri = cv2.imencode(".jpg", img)[1].tobytes()
    return fis_oku(veri).fis


@pytest.mark.parametrize("ad", ["kilolu.jpg", "sok.jpg"])
def test_gercek_fis_fiyatlari_ve_ust_bilgisi(ad):
    b = BEKLENEN[ad]
    fis = _oku(ad)
    assert [s.tutar for s in fis.satirlar] == pytest.approx([x["tutar"] for x in b["satirlar"]])
    assert fis.toplam == b["toplam"]
    assert fis.zincir == b["zincir"]
    assert (fis.tarih.isoformat() if fis.tarih else None) == b["tarih"]


def test_gercek_fiste_tartilan_ve_adetli_miktarlar():
    fis = _oku("kilolu.jpg")
    for b, o in zip(BEKLENEN["kilolu.jpg"]["satirlar"], fis.satirlar):
        if b.get("birim") == "kg":
            assert o.birim == "kg" and o.paket_miktari == pytest.approx(b["miktar"]), b["ad"]
        elif b.get("birim") == "adet":
            assert o.adet == b["miktar"], b["ad"]


@pytest.mark.parametrize("yon", ["ROTATE_180", "ROTATE_90_CLOCKWISE", "ROTATE_90_COUNTERCLOCKWISE"])
def test_ters_ya_da_yan_cekilen_fis_duzeltilir(yon):
    cv2 = pytest.importorskip("cv2")
    fis = _oku("sok.jpg", getattr(cv2, yon))
    beklenen = [x["tutar"] for x in BEKLENEN["sok.jpg"]["satirlar"]]
    assert [s.tutar for s in fis.satirlar] == pytest.approx(beklenen)
