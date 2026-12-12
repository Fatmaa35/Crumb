from datetime import date

import pytest

from sepet.iceaktar import fis_csv_oku, resmi_csv_oku

BASLIK = "tarih,zincir,sube,urun,birim,kategori,adet,paket_miktari,tutar\n"


def test_ayni_fisin_satirlari_gruplanir(tmp_path):
    p = tmp_path / "f.csv"
    p.write_text(
        BASLIK
        + "2026-01-05,A,Merkez,Makarna 500 g,kg,Temel Gıda,3,0.5,\"1.234,50\"\n"
        + "2026-01-05,A,Merkez,Süt 1 L,l,Süt,1,1,40\n"
        + "2026-01-06,B,,Süt 1 L,l,Süt,1,1,41\n",
        encoding="utf-8",
    )
    fisler = fis_csv_oku(p)
    assert len(fisler) == 2
    ilk = fisler[(date(2026, 1, 5), "A", "Merkez")]
    assert [s.urun for s in ilk] == ["Makarna 500 g", "Süt 1 L"]
    assert ilk[0].tutar == 1234.5  # Türkçe sayı biçimi


def test_hatali_satir_numarasiyla_bildirilir(tmp_path):
    p = tmp_path / "f.csv"
    p.write_text(BASLIK + "2026-13-01,A,,Süt,l,,1,1,40\n", encoding="utf-8")
    with pytest.raises(ValueError, match="satır 2"):
        fis_csv_oku(p)


def test_eksik_sutun(tmp_path):
    p = tmp_path / "f.csv"
    p.write_text("tarih,urun\n2026-01-01,Süt\n", encoding="utf-8")
    with pytest.raises(ValueError, match="eksik sütunlar"):
        fis_csv_oku(p)


def test_resmi_csv(tmp_path):
    p = tmp_path / "r.csv"
    p.write_text("ay,deger\n2026-01,103.5\n2026-02,105.2\n", encoding="utf-8")
    assert resmi_csv_oku(p) == {(2026, 1): 103.5, (2026, 2): 105.2}
