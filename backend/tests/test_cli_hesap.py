"""Komut satırında hesap açma, fişlerin sahibini belirtme ve sahipsiz fişleri bağlama."""

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from sepet import cli
from sepet.modeller import Fis, Taban

CSV = "tarih;zincir;sube;urun;birim;kategori;adet;paket_miktari;tutar\n05.01.2026;Market A;;Süt 1 L;l;;1;1;40\n"


@pytest.fixture
def vt(monkeypatch, tmp_path):
    motor = create_engine(f"sqlite:///{tmp_path / 'vt.sqlite'}")
    Taban.metadata.create_all(motor)
    Oturum = sessionmaker(motor, expire_on_commit=False)
    monkeypatch.setattr(cli, "OturumYap", Oturum)
    dosya = tmp_path / "f.csv"
    dosya.write_text(CSV, encoding="utf-8")
    return Oturum, dosya


def test_hesap_yokken_fisler_sahipsiz_yuklenir_sonra_baglanir(vt, capsys):
    Oturum, dosya = vt
    cli.main(["fis-yukle", str(dosya)])
    cli.main(["kullanici-ekle", "Fatma", "--parola", "parola-123"])
    cli.main(["kullanicilar"])
    assert "(sahipsiz)" in capsys.readouterr().out
    cli.main(["sahiplen", "fatma"])
    assert "1 fiş 'fatma' hesabına bağlandı" in capsys.readouterr().out
    with Oturum() as s:
        assert [f.kullanici_id for f in s.scalars(select(Fis))] == [1]


def test_hesap_varken_sahip_belirtilmeli(vt, capsys):
    _, dosya = vt
    cli.main(["kullanici-ekle", "fatma", "--parola", "parola-123"])
    with pytest.raises(SystemExit) as hata:
        cli.main(["fis-yukle", str(dosya)])
    assert "--kullanici" in str(hata.value)
    with pytest.raises(SystemExit) as hata:
        cli.main(["fis-yukle", str(dosya), "--kullanici", "olmayan"])
    assert "kullanici-ekle olmayan" in str(hata.value)
    cli.main(["fis-yukle", str(dosya), "--kullanici", "fatma"])
    cli.main(["fis-yukle", str(dosya), "--kullanici", "fatma"])  # ikinci kez: atlanır
    assert "zaten kayıtlı" in capsys.readouterr().out
    cli.main(["rapor", "--kullanici", "fatma"])
    assert "2026-01" in capsys.readouterr().out
