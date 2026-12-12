import pytest

from sepet.demo import paket_coz, viaene_satirlari
from sepet.iceaktar import fis_csv_oku

BASLIK = "household_ID;week;order_ID;item_id;amount;price_unit;price_total;date;day;timestamp;time;store_type;store_name;promo;item_type;category\n"


@pytest.mark.parametrize(
    ("ad", "beklenen"),
    [
        ("BONI tomatensoep met balletjes 950ml", ("l", 0.95)),
        ("RABEKO choco light 250g", ("kg", 0.25)),
        ("LIEBIG DELISOUP 9 groenten brik 1L", ("l", 1.0)),
        ("BONI plat water 1,5l", ("l", 1.5)),
        ("COCA-COLA Zero Sugar 33cl", ("l", 0.33)),
        ("ICED TEA GREEN 6X33CL", ("l", 1.98)),
        ("400GR 365 APPELCOMP", ("kg", 0.4)),
        ("CHOCOLADEKOEK", ("adet", 1.0)),
        ("KIPFILET 1/2", ("adet", 1.0)),
        ("CRODINO 8+2", ("adet", 1.0)),
    ],
)
def test_paket_coz(ad, beklenen):
    assert paket_coz(ad) == beklenen


def test_hane_suzulur_gida_disi_ve_alkol_cikar(tmp_path):
    kaynak = tmp_path / "k.csv"
    kaynak.write_text(
        "﻿" + BASLIK
        + "2;1;1;HALFVOLLE MELK 50CL;2;0,47;0,94;2021-11-23;Tuesday;10:00;morning;supermarket;Aldi;0;milk;dairy & plant based\r\n"
        + "2;1;1;JUPILER 6X25CL;1;4,99;4,99;2021-11-23;Tuesday;10:00;morning;supermarket;Aldi;0;beer;beverages\r\n"
        + "2;1;1;Mondkapjes 50 stuks;1;3,99;3,99;2021-11-23;Tuesday;10:00;morning;supermarket;Aldi;0;face masks;non-food\r\n"
        + "1;1;2;SANDWICH;4;0,60;2,4;2021-11-23;Tuesday;12:39;noon;bakery;Sys;0;sandwich;bakery\r\n",
        encoding="utf-8",
    )
    satirlar = viaene_satirlari(kaynak, 2)
    assert len(satirlar) == 1
    s = satirlar[0]
    assert (s["urun"], s["birim"], s["adet"], s["paket_miktari"], s["tutar"]) == ("HALFVOLLE MELK 50CL", "l", "2", "0.5", "0.94")
    assert s["zincir"] == "Aldi" and s["sube"] == ""


def test_olmayan_hane_hata_verir(tmp_path):
    kaynak = tmp_path / "k.csv"
    kaynak.write_text(BASLIK + "1;1;2;SANDWICH;4;0,60;2,4;2021-11-23;Tuesday;12:39;noon;bakery;Sys;0;sandwich;bakery\n", encoding="utf-8")
    with pytest.raises(ValueError, match="satır bulunamadı"):
        viaene_satirlari(kaynak, 9)


def test_paketteki_demo_dosyasi_okunabilir():
    """Depodaki çevrilmiş demo dosyası fiş içe aktarıcısının biçimine uymalı."""
    from pathlib import Path

    yol = Path(__file__).resolve().parents[2] / "data" / "demo" / "hane2_fisler.csv"
    fisler = fis_csv_oku(yol)
    assert len(fisler) == 16
    assert sum(len(v) for v in fisler.values()) == 248
