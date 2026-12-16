"""Hesap açma, giriş, anahtar ve parola testleri."""

import pytest
from fastapi.testclient import TestClient

from sepet import api, hesap
from sepet.api import app
from sepet.ayarlar import ayarlar
from tests.conftest import giris_yapmis_istemci


def test_parola_ozeti_duz_metin_tutmaz_ve_dogrular():
    ozet = hesap.parola_ozeti("gizli-parola")
    assert "gizli-parola" not in ozet and ozet.startswith("scrypt$")
    assert hesap.parola_dogru("gizli-parola", ozet)
    assert not hesap.parola_dogru("yanlis-parola", ozet)
    assert not hesap.parola_dogru("gizli-parola", "bozuk")
    assert hesap.parola_ozeti("x" * 8) != hesap.parola_ozeti("x" * 8)  # her seferinde yeni tuz


@pytest.mark.parametrize("ad", ["ab", "fatma kaplan", "ışıl", "a" * 41])
def test_gecersiz_kullanici_adi_reddedilir(istemci_ve_oturum, ad):
    c = TestClient(app)
    yanit = c.post("/hesap/kayit", json={"ad": ad, "parola": "parola-123"})
    assert yanit.status_code == 422


def test_kisa_parola_ve_alinmis_ad_reddedilir(istemci_ve_oturum):
    c = TestClient(app)
    assert c.post("/hesap/kayit", json={"ad": "ali", "parola": "kisa"}).status_code == 422
    # fikstür "deneme" hesabını açtı; büyük harfle de aynı ad sayılır
    yanit = c.post("/hesap/kayit", json={"ad": "Deneme", "parola": "parola-123"})
    assert yanit.status_code == 422 and "alınmış" in yanit.json()["detail"]


def test_giris_ve_ben(istemci_ve_oturum):
    c = TestClient(app)
    yanit = c.post("/hesap/giris", json={"ad": "DENEME", "parola": "parola-123"})
    assert yanit.status_code == 200
    anahtar = yanit.json()["anahtar"]
    ben = c.get("/hesap/ben", headers={"Authorization": f"Bearer {anahtar}"}).json()
    assert ben["ad"] == "deneme" and ben["fis_sayisi"] == 0


def test_yanlis_parola_ad_mi_parola_mi_soylemez(istemci_ve_oturum):
    c = TestClient(app)
    a = c.post("/hesap/giris", json={"ad": "deneme", "parola": "yanlis-123"})
    b = c.post("/hesap/giris", json={"ad": "olmayan", "parola": "yanlis-123"})
    assert a.status_code == b.status_code == 401
    assert a.json()["detail"] == b.json()["detail"]


def test_cok_yanlis_denemede_bekletilir(istemci_ve_oturum):
    api._yanlis_denemeler.clear()
    c = TestClient(app)
    for _ in range(api.DENEME_SINIRI):
        assert c.post("/hesap/giris", json={"ad": "deneme", "parola": "yanlis-123"}).status_code == 401
    # Artık doğru parola da beklemeye takılır
    assert c.post("/hesap/giris", json={"ad": "deneme", "parola": "parola-123"}).status_code == 429
    api._yanlis_denemeler.clear()


@pytest.mark.parametrize(
    "yontem,yol",
    [("get", "/endeks"), ("get", "/pano"), ("get", "/seriler"), ("get", "/urunler"), ("get", "/fisler"),
     ("get", "/fisler/disa-aktar"), ("delete", "/fisler/1"), ("get", "/hesap/ben")],
)
def test_kisisel_uclar_giris_ister(istemci_ve_oturum, yontem, yol):
    c = TestClient(app)
    assert getattr(c, yontem)(yol).status_code == 401
    assert getattr(c, yontem)(yol, headers={"Authorization": "Bearer uydurma"}).status_code == 401


def test_yazma_uclari_giris_ister(istemci_ve_oturum):
    c = TestClient(app)
    fis = {"tarih": "2026-01-10", "satirlar": [{"urun": "Süt", "birim": "l", "adet": 1, "paket_miktari": 1, "tutar": 40}]}
    assert c.post("/fisler", json=fis).status_code == 401
    assert c.post("/fis-csv", json=fis).status_code == 401
    assert c.post("/fis-oku", files={"foto": ("f.jpg", b"x", "image/jpeg")}).status_code == 401
    assert c.post("/fis-yukle", files={"dosya": ("f.csv", b"x", "text/csv")}).status_code == 401


def test_cikis_anahtari_gecersiz_kilar(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    assert c.get("/hesap/ben").status_code == 200
    assert c.post("/hesap/cikis").status_code == 204
    assert c.get("/hesap/ben").status_code == 401


def test_parola_degisince_eski_girisler_kapanir(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    assert c.post("/hesap/parola", json={"eski": "yanlis-123", "yeni": "yeni-parola-1"}).status_code == 422
    assert c.post("/hesap/parola", json={"eski": "parola-123", "yeni": "yeni-parola-1"}).status_code == 204
    assert c.get("/hesap/ben").status_code == 401
    yeni = TestClient(app).post("/hesap/giris", json={"ad": "deneme", "parola": "yeni-parola-1"})
    assert yeni.status_code == 200


def test_kayit_kapatilabilir(istemci_ve_oturum, monkeypatch):
    monkeypatch.setattr(ayarlar, "kayit_acik", False)
    yanit = TestClient(app).post("/hesap/kayit", json={"ad": "yeni", "parola": "parola-123"})
    assert yanit.status_code == 403
    # Var olan hesap yine giriş yapar
    assert TestClient(app).post("/hesap/giris", json={"ad": "deneme", "parola": "parola-123"}).status_code == 200


def test_suresi_gecmis_anahtar_kabul_edilmez(istemci_ve_oturum):
    from datetime import datetime, timedelta, timezone

    from sepet.modeller import GirisAnahtari

    c, Oturum = istemci_ve_oturum
    with Oturum.begin() as s:
        for kayit in s.query(GirisAnahtari):
            kayit.son_gecerlilik = datetime.now(timezone.utc) - timedelta(minutes=1)
    assert c.get("/hesap/ben").status_code == 401


def test_ikinci_istemci_yardimcisi(istemci_ve_oturum):
    b = giris_yapmis_istemci("ikinci")
    assert b.get("/hesap/ben").json()["ad"] == "ikinci"


def test_beklenmeyen_hata_json_doner():
    """Çöken bir istek düz metin 500 değil JSON döner; panel bunu bağlantı kopukluğu sanmaz."""

    @app.get("/_deneme-cokus")
    def cokus():
        raise RuntimeError("deneme")

    try:
        yanit = TestClient(app, raise_server_exceptions=False).get("/_deneme-cokus")
    finally:
        app.router.routes[:] = [r for r in app.router.routes if getattr(r, "path", None) != "/_deneme-cokus"]
    assert yanit.status_code == 500
    assert yanit.headers["content-type"].startswith("application/json")
    assert "RuntimeError" in yanit.json()["detail"]
