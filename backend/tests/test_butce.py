"""Aylık bütçe: ay sonu tahmini ve aşım uyarısı."""

from datetime import date

from sepet import butce


def test_gecmis_ay_yoksa_ilk_hafta_tahmin_yok():
    d = butce.durum(5000, date(2026, 3, 4), {date(2026, 3, 2): 900})
    assert d["harcanan"] == 900 and d["ay_sonu_tahmini"] is None
    assert d["seviye"] == "iyi" and "birkaç gün daha" in d["mesaj"]
    assert d["kalan"] == 4100 and d["gunluk_kalan"] == round(4100 / 28, 2)


def test_yalniz_bu_ayin_hiziyla_asim_tahmini():
    # 10 günde 2.000 TL -> 31 günlük ayda 6.200 TL
    d = butce.durum(5000, date(2026, 3, 10), {date(2026, 3, 3): 1200, date(2026, 3, 9): 800})
    assert d["ay_sonu_tahmini"] == 6200 and d["tahmin_yontemi"] == "bu ayın hızı"
    assert d["seviye"] == "asacak" and d["asim_tahmini"] == 1200
    assert "aşar" in d["mesaj"]


def test_gecmis_aylarla_karisik_tahmin():
    harcama = {date(2026, 1, 15): 3100, date(2026, 2, 10): 2800, date(2026, 3, 5): 600}
    d = butce.durum(None, date(2026, 3, 10), harcama)
    # geçmiş günlük ort: (3100/31 + 2800/28)/2 = 100; bu ay 60/gün; w = 10/31
    w = 10 / 31
    beklenen = 600 + (w * 60 + (1 - w) * 100) * 21
    assert d["ay_sonu_tahmini"] == round(beklenen, 2)
    assert d["seviye"] == "sinir_yok" and d["sinir"] is None
    assert [a["ay"] for a in d["gecmis_aylar"]] == ["2026-01", "2026-02"]


def test_asildi_ve_dikkat():
    assert butce.durum(1000, date(2026, 3, 20), {date(2026, 3, 1): 1200})["seviye"] == "asildi"
    d = butce.durum(1000, date(2026, 3, 28), {date(2026, 3, 1): 850})
    assert d["seviye"] == "dikkat"  # tahmin 941 < 1000 ama %85 harcandı


def test_gelecek_tarihli_fis_sayilmaz():
    d = butce.durum(1000, date(2026, 3, 10), {date(2026, 3, 9): 100, date(2026, 3, 25): 5000})
    assert d["harcanan"] == 100
