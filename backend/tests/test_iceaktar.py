from datetime import date

import pytest

from sepet.iceaktar import fis_csv_oku, fis_denetle, resmi_csv_oku, sablon_yaz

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


def test_excel_turkce_csv(tmp_path):
    """Türkçe Excel: noktalı virgül, cp1254, GG.AA.YYYY, Türkçe sütun adları, sonda boş satır."""
    p = tmp_path / "excel.csv"
    p.write_bytes(
        (
            "Tarih;Zincir;Şube;Ürün;Birim;Kategori;Adet;Paket Miktarı;Tutar\n"
            "05.01.2026;ŞOK;Merkez;Makarna 500 g;KG;;3;0,5;74,25\n"
            "05.01.2026;ŞOK;Merkez;Süt 1 L;lt;Süt;2;1;79,90\n"
            ";;;;;;;;\n"
        ).encode("cp1254")
    )
    fisler = fis_csv_oku(p)
    [(anahtar, satirlar)] = fisler.items()
    assert anahtar == (date(2026, 1, 5), "ŞOK", "Merkez")
    assert [(s.urun, s.birim, s.paket_miktari, s.tutar) for s in satirlar] == [
        ("Makarna 500 g", "kg", 0.5, 74.25),
        ("Süt 1 L", "l", 1.0, 79.9),
    ]


def test_sablon_bom_ve_noktali_virgul_ile_okunur(tmp_path):
    p = tmp_path / "sablon.csv"
    sablon_yaz(p)
    assert p.read_bytes().startswith(b"\xef\xbb\xbf")
    with open(p, "a", encoding="utf-8") as f:
        f.write("2026-01-05;A;;Süt 1 L;l;;1;1;40\n")
    assert len(fis_csv_oku(p)) == 1
    with pytest.raises(ValueError, match="zaten var"):
        sablon_yaz(p)  # kullanıcının doldurduğu dosyanın üzerine yazılmaz


def test_depodaki_sablon_dosyasi_gecerli():
    from pathlib import Path

    from sepet.iceaktar import FIS_SUTUNLARI, _okuyucu, _metni_oku

    yol = Path(__file__).parents[2] / "data" / "sablon" / "fis_sablonu.csv"
    assert _okuyucu(_metni_oku(yol)).fieldnames == FIS_SUTUNLARI


@pytest.mark.parametrize(
    "satir, mesaj",
    [
        ("2026-01-05,A,,Süt,litre?,,1,1,40", "birim anlaşılmadı"),
        ("2026-01-05,A,,Süt,l,,0,1,40", "sıfırdan büyük"),
        ("2026-01-05,A,,Süt,l,,1,1,-5", "eksi olamaz"),
        ("2026-01-05,A,,,l,,1,1,40", "ürün adı boş"),
        ("5 Ocak,A,,Süt,l,,1,1,40", "tarih anlaşılmadı"),
    ],
)
def test_anlasilir_hata(tmp_path, satir, mesaj):
    p = tmp_path / "f.csv"
    p.write_text(BASLIK + satir + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match=mesaj):
        fis_csv_oku(p)


def test_bos_dosya(tmp_path):
    p = tmp_path / "f.csv"
    p.write_text(BASLIK, encoding="utf-8")
    with pytest.raises(ValueError, match="fiş satırı yok"):
        fis_csv_oku(p)


def test_denetim_paket_miktari_hatasini_yakalar(tmp_path):
    p = tmp_path / "f.csv"
    p.write_text(
        BASLIK
        + "2026-01-05,A,,Makarna 500 g,kg,,1,0.5,25\n"
        + "2026-02-05,A,,Makarna 500 g,kg,,1,0.5,26\n"
        + "2026-03-05,A,,Makarna 500 g,kg,,1,500,27\n"  # gram yazılmış
        + "2026-03-05,A,,Peynir,kg,,1,1,300\n"
        + "2026-03-06,B,,Peynir,adet,,1,1,300\n",
        encoding="utf-8",
    )
    uyarilar = fis_denetle(fis_csv_oku(p))
    assert len(uyarilar) == 2
    assert "'Peynir' farklı birimlerle" in uyarilar[0]
    assert "'Makarna 500 g' 2026-03-05" in uyarilar[1]
