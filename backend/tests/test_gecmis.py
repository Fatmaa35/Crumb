"""Kişisel geçmiş: her kişi yalnız kendi fişlerini görür, siler, dışa aktarır ve yükler."""

from sepet import servis
from tests.conftest import giris_yapmis_istemci


def fis(tarih, tutar, urun="Süt 1 L", zincir="Örnek Market"):
    return {
        "tarih": tarih,
        "zincir": zincir,
        "satirlar": [{"urun": urun, "birim": "l", "adet": 1, "paket_miktari": 1, "tutar": tutar}],
    }


def test_herkes_yalniz_kendi_fislerini_gorur(istemci_ve_oturum):
    a, _ = istemci_ve_oturum
    b = giris_yapmis_istemci("ikinci")
    a.post("/fisler", json=fis("2026-01-10", 40))
    a.post("/fisler", json=fis("2026-02-10", 44))
    b.post("/fisler", json=fis("2026-01-10", 50, urun="Ayran 1 L"))

    assert a.get("/fisler").json()["toplam"] == 2
    gecmis_b = b.get("/fisler").json()
    assert gecmis_b["toplam"] == 1 and gecmis_b["fisler"][0]["satirlar"][0]["urun"] == "Ayran 1 L"
    # Endeks ve ürün listesi de kişiye özel
    assert [x["ay"] for x in a.get("/endeks").json()["aylar"]] == ["2026-01", "2026-02"]
    assert [x["ay"] for x in b.get("/endeks").json()["aylar"]] == ["2026-01"]
    assert [u["ad"] for u in b.get("/urunler").json()] == ["Ayran 1 L"]


def test_ayni_fis_baska_kisinin_kaydini_engellemez(istemci_ve_oturum):
    a, _ = istemci_ve_oturum
    b = giris_yapmis_istemci("ikinci")
    assert a.post("/fisler", json=fis("2026-01-10", 40)).status_code == 201
    assert a.post("/fisler", json=fis("2026-01-10", 40)).status_code == 409
    assert b.post("/fisler", json=fis("2026-01-10", 40)).status_code == 201


def test_gecmis_en_yeni_once_satirlarla_ve_ay_suzgeciyle(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    c.post("/fisler", json=fis("2026-01-10", 40))
    c.post("/fisler", json=fis("2026-02-03", 44))
    c.post("/fisler", json=fis("2026-02-20", 46))
    gecmis = c.get("/fisler").json()
    assert [f["tarih"] for f in gecmis["fisler"]] == ["2026-02-20", "2026-02-03", "2026-01-10"]
    ilk = gecmis["fisler"][0]
    assert ilk["zincir"] == "Örnek Market" and ilk["kaynak"] == "manuel" and ilk["toplam"] == 46.0
    assert ilk["eklenme"] is not None
    assert ilk["satirlar"][0]["birim_fiyat"] == 46.0
    assert ilk["satirlar"][0]["kategori"] == "Süt, peynir ve yumurta"  # addan tahmin
    subat = c.get("/fisler", params={"ay": "2026-02"}).json()
    assert subat["toplam"] == 2
    sayfa = c.get("/fisler", params={"sinir": 1, "atla": 1}).json()
    assert sayfa["toplam"] == 3 and [f["tarih"] for f in sayfa["fisler"]] == ["2026-02-03"]
    assert c.get("/fisler", params={"ay": "2026-13"}).status_code == 422


def test_yalniz_kendi_fisini_silebilir(istemci_ve_oturum):
    a, _ = istemci_ve_oturum
    b = giris_yapmis_istemci("ikinci")
    fis_id = a.post("/fisler", json=fis("2026-01-10", 40)).json()["id"]
    assert b.delete(f"/fisler/{fis_id}").status_code == 404
    assert a.get("/fisler").json()["toplam"] == 1
    assert a.delete(f"/fisler/{fis_id}").status_code == 204
    assert a.get("/fisler").json()["toplam"] == 0
    assert a.delete(f"/fisler/{fis_id}").status_code == 404


def test_disa_aktarilan_csv_geri_yuklenebilir(istemci_ve_oturum):
    a, _ = istemci_ve_oturum
    a.post("/fisler", json=fis("2026-01-10", 40))
    a.post("/fisler", json=fis("2026-02-10", 44.5, zincir="Market; Merkez"))
    yanit = a.get("/fisler/disa-aktar")
    assert yanit.status_code == 200 and "attachment" in yanit.headers["content-disposition"]
    metin = yanit.content.decode("utf-8-sig")
    assert metin.splitlines()[0].startswith("tarih;zincir;sube")
    assert "10.02.2026;\"Market; Merkez\"" in metin and "44,50" in metin

    b = giris_yapmis_istemci("ikinci")
    assert b.get("/fisler/disa-aktar").content.decode("utf-8-sig").count("\n") == 1  # yalnız başlık
    ozet = b.post("/fis-yukle", files={"dosya": ("yedek.csv", yanit.content, "text/csv")}).json()
    assert (ozet["fis_sayisi"], ozet["yuklenen"], ozet["atlanan"]) == (2, 2, 0)
    assert [x["ay"] for x in b.get("/endeks").json()["aylar"]] == ["2026-01", "2026-02"]


SABLON = (
    "tarih;zincir;sube;urun;birim;kategori;adet;paket_miktari;tutar\n"
    "05.01.2026;Market A;;Makarna 500 g;kg;;2;0,5;50\n"
    "05.01.2026;Market A;;Süt 1 L;l;;1;1;40\n"
    "07.02.2026;Market A;;Makarna 500 g;kg;;1;0,5;27,50\n"
).encode("utf-8-sig")


def test_csv_kuru_yukleme_hicbir_sey_yazmaz(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    ozet = c.post("/fis-yukle", files={"dosya": ("f.csv", SABLON, "text/csv")}, data={"kuru": "true"}).json()
    assert ozet["kuru"] is True and (ozet["fis_sayisi"], ozet["satir_sayisi"], ozet["urun_sayisi"]) == (2, 3, 2)
    assert (ozet["ilk_tarih"], ozet["son_tarih"]) == ("2026-01-05", "2026-02-07")
    assert ozet["yuklenen"] == 2
    assert c.get("/fisler").json()["toplam"] == 0


def test_csv_yukleme_ve_tekrar_korumasi(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    ilk = c.post("/fis-yukle", files={"dosya": ("f.csv", SABLON, "text/csv")}).json()
    assert (ilk["yuklenen"], ilk["atlanan"]) == (2, 0)
    ikinci = c.post("/fis-yukle", files={"dosya": ("f.csv", SABLON, "text/csv")}).json()
    assert (ikinci["yuklenen"], ikinci["atlanan"]) == (0, 2)
    gecmis = c.get("/fisler").json()
    assert gecmis["toplam"] == 2 and {f["kaynak"] for f in gecmis["fisler"]} == {"csv"}


def test_bozuk_csv_hicbir_sey_yuklemez(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    bozuk = SABLON + "08.02.2026;Market A;;Süt 1 L;kg;;1;1;40\n".encode()  # aynı ürün farklı birim
    yanit = c.post("/fis-yukle", files={"dosya": ("f.csv", bozuk, "text/csv")})
    assert yanit.status_code == 422 and "Hiçbir fiş yüklenmedi" in yanit.json()["detail"]
    assert c.get("/fisler").json()["toplam"] == 0
    eksik = c.post("/fis-yukle", files={"dosya": ("f.csv", b"tarih;urun\n", "text/csv")})
    assert eksik.status_code == 422 and "eksik sütunlar" in eksik.json()["detail"]


def test_sahipsiz_fisler_bir_hesaba_baglanir(istemci_ve_oturum):
    from datetime import date

    from sepet.hesap import kullanici_bul

    c, Oturum = istemci_ve_oturum
    with Oturum.begin() as s:  # hesaplardan önce komut satırıyla yüklenmiş fiş
        servis.fis_ekle(s, date(2026, 1, 5), "Market A", "", [servis.SatirGirdi("Süt 1 L", "l", 1, 1, 40)])
    assert c.get("/fisler").json()["toplam"] == 0
    with Oturum.begin() as s:
        assert servis.sahipsizleri_ata(s, kullanici_bul(s, "deneme").id) == 1
        assert servis.sahipsizleri_ata(s, kullanici_bul(s, "deneme").id) == 0
    assert c.get("/fisler").json()["toplam"] == 1
