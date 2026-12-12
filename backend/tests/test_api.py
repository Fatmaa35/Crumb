"""API uçtan uca testleri. Hız için bellek içi SQLite kullanır;
gerçek PostgreSQL ile çalıştırma README'deki adımlarla yapılır."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from sepet import servis
from sepet.api import app
from sepet.modeller import Taban
from sepet.veritabani import oturum


@pytest.fixture
def istemci_ve_oturum():
    motor = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Taban.metadata.create_all(motor)
    Oturum = sessionmaker(motor, expire_on_commit=False)

    def test_oturumu():
        with Oturum() as s:
            yield s

    app.dependency_overrides[oturum] = test_oturumu
    yield TestClient(app), Oturum
    app.dependency_overrides.clear()


def fis(tarih, tutar, urun="Süt 1 L", adet=1, paket=1):
    return {
        "tarih": tarih,
        "zincir": "Örnek Market",
        "satirlar": [{"urun": urun, "birim": "l", "adet": adet, "paket_miktari": paket, "tutar": tutar}],
    }


def test_fis_ekle_ve_endeks(istemci_ve_oturum):
    c, Oturum = istemci_ve_oturum
    assert c.post("/fisler", json=fis("2026-01-10", 40)).status_code == 201
    assert c.post("/fisler", json=fis("2026-02-10", 88, adet=2)).status_code == 201  # 44 TL/l

    with Oturum.begin() as s:
        servis.resmi_seri_yaz(s, "ORNEK", "örnek seri", "test", {(2026, 1): 200.0, (2026, 2): 206.0})

    yanit = c.get("/endeks", params={"seri": "ORNEK"}).json()
    aylar = yanit["aylar"]
    assert [a["ay"] for a in aylar] == ["2026-01", "2026-02"]
    assert aylar[1]["kisisel_endeks"] == 110.0
    assert aylar[1]["kisisel_aylik_yuzde"] == 10.0
    assert aylar[1]["resmi_endeks"] == 103.0  # 206/200, ilk ay = 100
    assert aylar[1]["resmi_aylik_yuzde"] == 3.0


def test_endeks_serinin_kendi_adini_ve_kaynagini_doner(istemci_ve_oturum):
    c, Oturum = istemci_ve_oturum
    with Oturum.begin() as s:
        servis.resmi_seri_yaz(s, "BE", "Belçika gıda", "Eurostat", {(2026, 1): 100.0})

    yanit = c.get("/endeks", params={"seri": "BE"}).json()
    assert (yanit["resmi_ad"], yanit["resmi_kaynak"]) == ("Belçika gıda", "Eurostat")
    yok = c.get("/endeks", params={"seri": "YOK"}).json()
    assert (yok["resmi_ad"], yok["resmi_kaynak"]) == (None, None)


def test_gecersiz_fis_reddedilir(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    kotu = fis("2026-01-10", 40)
    kotu["satirlar"][0]["adet"] = 0
    assert c.post("/fisler", json=kotu).status_code == 422


def test_ayni_urun_farkli_birimle_reddedilir(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    c.post("/fisler", json=fis("2026-01-10", 40))
    kotu = fis("2026-01-11", 40)
    kotu["satirlar"][0]["birim"] = "kg"
    yanit = c.post("/fisler", json=kotu)
    assert yanit.status_code == 422
    assert "birimiyle" in yanit.json()["detail"]
    assert len(c.get("/urunler").json()) == 1


def test_fis_yoksa_endeks_bos(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    assert c.get("/endeks").json()["aylar"] == []


def test_seriler_ucu_bos_ve_dolu(istemci_ve_oturum):
    c, Oturum = istemci_ve_oturum
    assert c.get("/seriler").json() == []
    from datetime import date

    with Oturum.begin() as s:
        u = servis.izlenen_ekle(s, "izmir-hal", "DOMATES", "Domates", "kg")
        servis.fiyat_yaz(s, u, date(2026, 1, 2), 30)
        servis.fiyat_yaz(s, u, date(2026, 2, 2), 33)
    [seri] = c.get("/seriler").json()
    assert seri["tur"] == "hal" and [a["endeks"] for a in seri["aylar"]] == [100.0, 110.0]
