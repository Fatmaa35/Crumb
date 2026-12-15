"""Nerede daha ucuzdu: kendi marketlerin, dış raf fiyatı, hal yalnız referans."""

from datetime import date

from sepet import ucuz_yer
from sepet.eslestirme import Alim


def al(gun, ad, zincir, tutar, paket=1.0, adet=1, urun_id=1, birim="l"):
    return Alim(date(2026, 3, gun), urun_id, ad, birim, adet, paket, tutar, zincir)


def test_kendi_marketlerin_arasinda_ucuz_olani_bulur():
    alimlar = [
        al(1, "Süt 1 L", "Migros", 40, adet=2),  # 2 x 1 L için 40 TL: 20 TL/L
        al(3, "Süt 1 L", "ŞOK", 36, adet=2),  # 18 TL/L
        al(20, "Süt 1 L", "Migros", 42, adet=2),  # 21 TL/L
    ]
    k = ucuz_yer.kendi_magazalar(alimlar)
    [u] = k["urunler"]
    assert u["en_ucuz_zincir"] == "ŞOK"
    assert u["pahali_alim_sayisi"] == 2
    # 1 Mart: (20-18)*2 = 4; 20 Mart: (21-18)*2 = 6
    assert u["olasi_tasarruf"] == 10.0
    assert [f["zincir"] for f in u["son_fiyatlar"]] == ["ŞOK", "Migros"]
    migros = next(z for z in k["zincirler"] if z["zincir"] == "Migros")
    assert (migros["alim"], migros["pahali_alim"], migros["tasarruf"]) == (2, 2, 10.0)


def test_kendi_marketlerde_uzak_tarihler_karsilastirilmaz():
    alimlar = [al(1, "Süt 1 L", "Migros", 20), Alim(date(2026, 6, 1), 1, "Süt 1 L", "l", 1, 1, 30, "ŞOK")]
    assert ucuz_yer.kendi_magazalar(alimlar)["urunler"] == []


SOK = ucuz_yer.DisUrun(10, "sok", "raf", "ŞOK raf fiyatı", "Süt Tam Yağlı 1 L", "l")
HAL = ucuz_yer.DisUrun(20, "izmir-hal", "hal", "İzmir hal", "DOMATES", "kg")


def test_dis_raf_fiyatiyla_tasarruf_ve_hal_yalniz_referans():
    alimlar = [
        al(5, "SÜT TAM YAĞLI 1 L", "Migros", 50, adet=2, urun_id=1),  # 25 TL/L
        al(5, "Domates", "Migros", 60, paket=1.5, urun_id=2, birim="kg"),  # 40 TL/kg
    ]
    gozlemler = [
        ucuz_yer.DisGozlem(10, date(2026, 3, 1), 22.0),  # 4 gün önce
        ucuz_yer.DisGozlem(10, date(2026, 3, 20), 10.0),  # pencere dışı
        ucuz_yer.DisGozlem(20, date(2026, 3, 5), 16.0),
    ]
    d = ucuz_yer.dis_kaynaklar(alimlar, [SOK, HAL], gozlemler)
    [r] = d["raf"]
    assert r["urun"] == "SÜT TAM YAĞLI 1 L" and r["dis_ad"] == "Süt Tam Yağlı 1 L"
    assert r["tasarruf"] == 6.0 and r["son_dis"]["birim_fiyat"] == 22.0
    [h] = d["hal"]
    assert h["kat"] == 2.5
    assert d["toplam_tasarruf"] == 6.0  # hal tasarrufa girmez


def test_sok_alimi_sok_rafiyla_karsilastirilmaz_ve_elle_eslesme_kapatir():
    alimlar = [al(5, "Süt Tam Yağlı 1 L", "ŞOK", 30, urun_id=1)]
    g = [ucuz_yer.DisGozlem(10, date(2026, 3, 5), 20.0)]
    assert ucuz_yer.dis_kaynaklar(alimlar, [SOK], g)["raf"] == []
    alimlar = [al(5, "Süt Tam Yağlı 1 L", "Migros", 30, urun_id=1)]
    assert ucuz_yer.dis_kaynaklar(alimlar, [SOK], g)["toplam_tasarruf"] == 10.0
    kapali = ucuz_yer.dis_kaynaklar(alimlar, [SOK], g, elle={1: None})
    assert kapali["raf"] == [] and kapali["eslesmeler"][0]["izlenen_id"] is None


def test_elle_eslesme_ad_benzemese_de_kullanilir():
    alimlar = [al(5, "SÜT 1 L", "Migros", 30, urun_id=1)]
    baska = ucuz_yer.DisUrun(11, "sok", "raf", "ŞOK", "Pınar Günlük Süt 1 L", "l")
    g = [ucuz_yer.DisGozlem(11, date(2026, 3, 5), 27.0)]
    assert ucuz_yer.dis_kaynaklar(alimlar, [baska], g)["raf"] == []  # ad yeterince benzemiyor
    d = ucuz_yer.dis_kaynaklar(alimlar, [baska], g, elle={1: 11})
    assert d["raf"][0]["elle"] is True and d["toplam_tasarruf"] == 3.0


def test_karsilastir_uyarilari():
    sonuc = ucuz_yer.karsilastir([al(5, "Süt 1 L", "Migros", 30)], [], [])
    assert sonuc["toplam_tasarruf"] == 0
    assert any("iki farklı market" in u for u in sonuc["uyarilar"])
    assert any("Dış raf fiyatı yok" in u for u in sonuc["uyarilar"])
