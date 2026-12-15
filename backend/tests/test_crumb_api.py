"""Crumb uçları: gizli zam, tasarruf, eşleşme düzeltme, liste, bütçe. Hepsi kişiye özel."""

from datetime import date

import pytest

from sepet import servis
from tests.conftest import giris_yapmis_istemci

BUGUN = date(2026, 3, 31)


@pytest.fixture(autouse=True)
def sabit_gun(monkeypatch):
    monkeypatch.setattr(servis, "bugun", lambda: BUGUN)


def fis(tarih, zincir, *satirlar):
    return {"tarih": tarih, "zincir": zincir, "satirlar": [
        {"urun": u, "birim": b, "adet": a, "paket_miktari": p, "tutar": t} for u, b, a, p, t in satirlar
    ]}


def doldur(c):
    c.post("/fisler", json=fis("2026-01-10", "Migros", ("Makarna 500 g", "kg", 2, 0.5, 50), ("Süt 1 L", "l", 2, 1, 40)))
    c.post("/fisler", json=fis("2026-02-10", "Migros", ("Makarna 500 g", "kg", 1, 0.5, 25), ("Süt 1 L", "l", 2, 1, 42)))
    c.post("/fisler", json=fis("2026-03-10", "ŞOK", ("Makarna 400 g", "kg", 1, 0.4, 25), ("Süt 1 L", "l", 2, 1, 36)))
    c.post("/fisler", json=fis("2026-03-20", "Migros", ("Makarna 400 g", "kg", 2, 0.4, 50), ("Süt 1 L", "l", 2, 1, 44)))


def test_gizli_zam_ucu(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    doldur(c)
    g = c.get("/gizli-zam").json()
    [o] = g["olaylar"]
    assert (o["urun"], o["tur"], o["birim_fiyat_degisim_yuzde"]) == ("Makarna 400 g", "gizli", 25.0)
    assert set(o["zincirler"]) == {"Migros", "ŞOK"}
    # Başkası kendi fişleri olmadan hiçbir şey görmez
    assert giris_yapmis_istemci("ikinci").get("/gizli-zam").json()["olaylar"] == []


def test_tasarruf_kendi_marketleri_ve_dis_raf(istemci_ve_oturum):
    c, Oturum = istemci_ve_oturum
    doldur(c)
    with Oturum() as s:
        sok = servis.izlenen_ekle(s, "sok", "/sut-p-1", "Süt 1 L", "l", 1)
        servis.fiyat_yaz(s, sok, date(2026, 3, 18), 19.0)
        s.commit()
    t = c.get("/tasarruf", params={"gun": 90}).json()
    kendi = {u["urun"]: u for u in t["kendi_magazalar"]["urunler"]}
    assert kendi["Süt 1 L"]["en_ucuz_zincir"] == "ŞOK"
    # Şubatta Migros'ta 500 g paketin kilosu (50 TL), Mart'ta ŞOK'taki 400 g'ınkinden (62,5 TL) ucuzdu
    assert kendi["Makarna 400 g"]["en_ucuz_zincir"] == "Migros"
    [r] = t["dis_kaynaklar"]["raf"]
    assert r["son_alim"]["zincir"] == "Migros" and r["tasarruf"] == 6.0  # (22-19) x 2 L
    assert t["donem"]["son"] == "2026-03-31"

    # Eşleşmeyi kapat: dış tasarruf kaybolur
    urun_id = next(u["id"] for u in c.get("/urunler").json() if u["ad"] == "Süt 1 L")
    assert c.put("/eslesmeler", json={"urun_id": urun_id, "izlenen_id": None}).status_code == 204
    assert c.get("/tasarruf").json()["dis_kaynaklar"]["raf"] == []
    assert c.delete(f"/eslesmeler/{urun_id}").status_code == 204
    assert c.get("/tasarruf").json()["dis_kaynaklar"]["raf"] != []
    assert c.delete(f"/eslesmeler/{urun_id}").status_code == 404
    # Almadığı ürüne eşleşme yazılamaz
    b = giris_yapmis_istemci("ikinci")
    assert b.put("/eslesmeler", json={"urun_id": urun_id, "izlenen_id": None}).status_code == 404
    assert c.put("/eslesmeler", json={"urun_id": urun_id, "izlenen_id": 999}).status_code == 404


def test_liste_oneri_ve_tahmin(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    doldur(c)
    o = c.get("/liste/oneriler").json()
    assert o["bugun"] == "2026-03-31"
    assert "Süt 1 L" in [x["urun"] for x in o["sik_alinan"]]
    t = c.post("/liste/tahmin", json={"kalemler": [{"ad": "süt", "adet": 2}, {"ad": "ekmek"}]}).json()
    assert t["kalemler"][0]["tahmini_tutar"] == 44.0 and t["bilinmeyen"] == 1
    assert c.post("/liste/tahmin", json={"kalemler": [{"ad": ""}]}).status_code == 422


def test_butce_koy_oku_kaldir(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    doldur(c)
    d = c.get("/butce").json()
    assert d["sinir"] is None and d["harcanan"] == 155.0 and d["seviye"] == "sinir_yok"
    d = c.put("/butce", json={"aylik_sinir": 150}).json()
    assert d["sinir"] == 150 and d["seviye"] == "asildi"
    assert c.put("/butce", json={"aylik_sinir": -5}).status_code == 422
    assert c.put("/butce", json={"aylik_sinir": None}).json()["sinir"] is None
    assert giris_yapmis_istemci("ikinci").get("/butce").json()["harcanan"] == 0


def test_yeni_uclar_giris_ister(istemci_ve_oturum):
    from fastapi.testclient import TestClient

    from sepet.api import app

    anonim = TestClient(app)
    for yol in ("/gizli-zam", "/tasarruf", "/liste/oneriler", "/butce"):
        assert anonim.get(yol).status_code == 401
