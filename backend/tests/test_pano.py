"""Pano hesapları (saf fonksiyonlar) ve /pano ucu."""

from datetime import date

from sepet import kategoriler, pano
from sepet.endeks import Gozlem


def g(urun, yil, ay, fiyat, harcama=None):
    return Gozlem(urun, date(yil, ay, 10), fiyat, fiyat if harcama is None else harcama)


URUNLER = {
    1: pano.UrunBilgi("Süt 1 L", "l", None),
    2: pano.UrunBilgi("Makarna 500 g", "kg", None),
    3: pano.UrunBilgi("Peynir", "kg", "Kahvaltılık"),
}


def test_kategori_tahmini():
    assert kategoriler.tahmin_et("SÜT TAM YAĞLI 1 L") == "Süt, peynir ve yumurta"
    assert kategoriler.tahmin_et("Tuzlu Fıstık") == "Meyveler ve kuruyemiş"  # 'un' 'tuzlu'yu yakalamaz
    assert kategoriler.tahmin_et("Un 1 kg") == "Ekmek ve tahıllar"
    assert kategoriler.tahmin_et("Erikli Su 5 L") == "İçecekler"
    assert kategoriler.tahmin_et("Zeytinyağı") == "Yağlar"
    assert kategoriler.tahmin_et("Bilinmeyen şey") == kategoriler.DIGER
    assert kategoriler.kategori("Kahvaltılık", "Peynir") == ("Kahvaltılık", False)
    assert kategoriler.kategori(None, "Peynir") == ("Süt, peynir ve yumurta", True)


def test_donem_kes_son_13_ay():
    gozlemler = [g(1, 2025, 1, 10), g(1, 2025, 12, 11), g(1, 2026, 12, 12)]
    assert [x.tarih.year * 100 + x.tarih.month for x in pano.donem_kes(gozlemler, 13)] == [202512, 202612]
    assert pano.donem_kes(gozlemler, None) == gozlemler
    assert pano.donem_kes([], 13) == []


def test_aylik_harcama_bos_aylari_sifirla_doldurur():
    satir = pano.aylik_harcama([g(1, 2026, 1, 40), g(2, 2026, 1, 60), g(1, 2026, 3, 45)])
    assert satir == [
        {"ay": "2026-01", "harcama": 100.0},
        {"ay": "2026-02", "harcama": 0.0},
        {"ay": "2026-03", "harcama": 45.0},
    ]
    assert pano.aylik_harcama([]) == []


def test_kategori_kirilimi_pay_degisim_ve_uyari():
    gozlemler = [
        g(1, 2026, 1, 40), g(1, 2026, 2, 44),  # süt %10
        g(2, 2026, 1, 50, 100), g(2, 2026, 2, 50, 100),  # makarna sabit
        g(3, 2026, 2, 300),  # peynir yalnız bir ay
    ]
    k = {x["kategori"]: x for x in pano.kategori_kirilimi(gozlemler, URUNLER)}
    assert set(k) == {"Süt, peynir ve yumurta", "Ekmek ve tahıllar", "Kahvaltılık"}
    assert k["Süt, peynir ve yumurta"]["degisim_yuzde"] == 10.0
    assert k["Süt, peynir ve yumurta"]["tahmini_urun_sayisi"] == 1
    assert k["Ekmek ve tahıllar"]["degisim_yuzde"] == 0.0
    assert k["Kahvaltılık"]["degisim_yuzde"] is None and "Tek ayda" in k["Kahvaltılık"]["uyari"]
    assert k["Kahvaltılık"]["tahmini_urun_sayisi"] == 0
    assert round(sum(x["pay"] for x in k.values()), 3) == 1.0
    # En çok harcanan önce
    assert list(k)[0] == "Kahvaltılık"


def test_urun_degisimleri_ilk_ve_son_ayi_karsilastirir():
    gozlemler = [
        g(1, 2026, 1, 40), g(1, 2026, 1, 42), g(1, 2026, 3, 50),  # medyan 41 -> 50
        g(2, 2026, 1, 60), g(2, 2026, 2, 54),  # %-10
        g(3, 2026, 2, 300),  # tek ay: karşılaştırılamaz
    ]
    sonuc = pano.urun_degisimleri(gozlemler, URUNLER)
    assert (sonuc["karsilastirilabilir_urun"], sonuc["toplam_urun"]) == (2, 3)
    [artan] = sonuc["artanlar"]
    assert artan["urun"] == "Süt 1 L" and artan["degisim_yuzde"] == 22.0
    assert (artan["ilk_ay"], artan["son_ay"], artan["ilk_birim_fiyat"], artan["son_birim_fiyat"]) == (
        "2026-01", "2026-03", 41.0, 50.0)
    [dusen] = sonuc["dusenler"]
    assert dusen["urun"] == "Makarna 500 g" and dusen["degisim_yuzde"] == -10.0


def test_donem_degisimi():
    aylar = [
        {"ay": "2026-01", "kisisel_endeks": 100.0, "resmi_endeks": 100.0},
        {"ay": "2026-02", "kisisel_endeks": 112.5, "resmi_endeks": 103.0},
    ]
    assert pano.donem_degisimi(aylar) == {"bas_ay": "2026-01", "son_ay": "2026-02", "kisisel_yuzde": 12.5, "resmi_yuzde": 3.0}
    aylar[-1]["resmi_endeks"] = None
    assert pano.donem_degisimi(aylar)["resmi_yuzde"] is None
    assert pano.donem_degisimi([])["kisisel_yuzde"] is None


def test_az_veri_uyarilari():
    tek_ay = [{"ay": "2026-01", "kapsama": 1.0}]
    u = pano.kisisel_uyarilar(2, tek_ay, 1)
    assert any("ürün var" in x for x in u) and any("iki ay yok" in x for x in u) and any("1 fiş" in x for x in u)
    iki_ay = tek_ay + [{"ay": "2026-02", "kapsama": 1.0}]
    assert any("Yalnız 2 ay" in x for x in pano.kisisel_uyarilar(10, iki_ay, 20))
    bol = [{"ay": f"2026-{m:02d}", "kapsama": 1.0} for m in range(1, 7)]
    assert pano.kisisel_uyarilar(10, bol, 20) == []


def test_pano_ucu(istemci_ve_oturum):
    from sepet import servis

    c, Oturum = istemci_ve_oturum
    bos = c.get("/pano").json()
    assert bos["aylar"] == [] and bos["ozet"]["toplam_fis_sayisi"] == 0 and bos["kategoriler"] == []

    def fis(tarih, satirlar):
        return {"tarih": tarih, "zincir": "Market A", "satirlar": [
            {"urun": u, "birim": b, "adet": 1, "paket_miktari": 1, "tutar": t} for u, b, t in satirlar]}

    c.post("/fisler", json=fis("2025-01-05", [("Süt 1 L", "l", 30), ("Makarna", "kg", 50)]))
    c.post("/fisler", json=fis("2026-01-05", [("Süt 1 L", "l", 40), ("Makarna", "kg", 50)]))
    c.post("/fisler", json=fis("2026-02-05", [("Süt 1 L", "l", 44), ("Makarna", "kg", 55)]))
    with Oturum.begin() as s:
        servis.resmi_seri_yaz(s, "ORNEK", "örnek", "test", {(2025, 1): 100.0, (2026, 1): 130.0, (2026, 2): 133.0})

    tum = c.get("/pano", params={"seri": "ORNEK"}).json()
    assert tum["ozet"]["fis_sayisi"] == 3 and tum["ozet"]["urun_sayisi"] == 2
    assert tum["ozet"]["harcama"] == 269.0
    assert tum["donem_degisimi"]["bas_ay"] == "2025-01" and tum["donem_degisimi"]["resmi_yuzde"] == 33.0
    assert len(tum["aylik_harcama"]) == 14
    assert tum["urunler"]["artanlar"][0]["urun"] == "Süt 1 L"
    assert {k["kategori"] for k in tum["kategoriler"]} == {"Süt, peynir ve yumurta", "Ekmek ve tahıllar"}
    assert any("fiş var" in u for u in tum["uyarilar"])  # 3 fiş: az veri uyarısı

    yil = c.get("/pano", params={"seri": "ORNEK", "donem": "yil"}).json()
    assert yil["donem"] == "yil" and yil["donem_degisimi"]["bas_ay"] == "2026-01"  # pencerede ilk fiş
    assert yil["ozet"]["fis_sayisi"] == 2 and yil["ozet"]["toplam_fis_sayisi"] == 3
    assert c.get("/pano", params={"donem": "hafta"}).status_code == 422
