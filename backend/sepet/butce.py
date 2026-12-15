"""Aylık bütçe: bu ay ne harcadın, ay sonunda nereye varırsın, sınırı aşar mısın?

Market harcaması düzensizdir: haftalık büyük alışveriş bir günde ayın dörtte birini harcatır.
Bu yüzden ay sonu tahmini iki hızın karışımıdır:

- **Bu ayın hızı**: şimdiye kadar harcanan / geçen gün.
- **Geçmiş aylar**: önceki en çok 3 ayın günlük ortalaması (fiş olan aylar).

Ay ilerledikçe bu ayın hızının ağırlığı artar (geçen gün / ayın gün sayısı). Geçmiş ay yoksa ve
ayın ilk haftası bitmediyse tahmin yapılmaz; üç günlük veriden ay sonu söylemek yanıltır.

Modül veritabanından bağımsızdır.
"""

from __future__ import annotations

import calendar
from collections import defaultdict
from datetime import date

GECMIS_AY = 3
EN_AZ_GUN = 7  # geçmiş ay yoksa bu kadar gün geçmeden tahmin yok
DIKKAT_ORANI = 0.8


def _ay(d: date) -> tuple[int, int]:
    return d.year, d.month


def _onceki_ay(a: tuple[int, int]) -> tuple[int, int]:
    return (a[0] - 1, 12) if a[1] == 1 else (a[0], a[1] - 1)


def _gun_sayisi(a: tuple[int, int]) -> int:
    return calendar.monthrange(*a)[1]


def _tl(x: float) -> str:
    return f"{x:,.0f} TL".replace(",", ".")


def durum(sinir: float | None, bugun: date, harcamalar: dict[date, float]) -> dict:
    """`harcamalar`: gün -> o gün fişlerde ödenen toplam. Bugünden sonraki günler sayılmaz."""
    bu_ay = _ay(bugun)
    gun_sayisi = _gun_sayisi(bu_ay)
    gecen = bugun.day
    kalan_gun = gun_sayisi - gecen
    harcanan = sum(t for g, t in harcamalar.items() if _ay(g) == bu_ay and g <= bugun)

    aylik: dict[tuple[int, int], float] = defaultdict(float)
    for g, t in harcamalar.items():
        aylik[_ay(g)] += t
    gecmis = []
    a = _onceki_ay(bu_ay)
    ilk_ay = min(aylik) if aylik else bu_ay
    while len(gecmis) < GECMIS_AY and a >= ilk_ay:
        if aylik.get(a, 0) > 0:
            gecmis.append((a, aylik[a]))
        a = _onceki_ay(a)
    gecmis_gunluk = sum(t / _gun_sayisi(a) for a, t in gecmis) / len(gecmis) if gecmis else None
    bu_ay_gunluk = harcanan / gecen

    if gecmis_gunluk is not None:
        w = gecen / gun_sayisi
        gunluk = w * bu_ay_gunluk + (1 - w) * gecmis_gunluk
        tahmin = harcanan + gunluk * kalan_gun
        yontem = f"bu ayın hızı ve önceki {len(gecmis)} ayın ortalaması"
    elif gecen >= EN_AZ_GUN and harcanan > 0:
        tahmin = bu_ay_gunluk * gun_sayisi
        yontem = "bu ayın hızı"
    else:
        tahmin, yontem = None, None

    sonuc = {
        "ay": f"{bu_ay[0]}-{bu_ay[1]:02d}",
        "bugun": bugun.isoformat(),
        "sinir": sinir,
        "harcanan": round(harcanan, 2),
        "gecen_gun": gecen,
        "kalan_gun": kalan_gun,
        "ay_sonu_tahmini": None if tahmin is None else round(tahmin, 2),
        "tahmin_yontemi": yontem,
        "gecmis_aylar": [{"ay": f"{a[0]}-{a[1]:02d}", "harcama": round(t, 2)} for a, t in reversed(gecmis)],
        "kalan": None,
        "gunluk_kalan": None,
        "asim_tahmini": None,
        "seviye": "sinir_yok",
        "mesaj": None,
    }
    if not sinir:
        if tahmin is not None:
            sonuc["mesaj"] = f"Bu ay {_tl(harcanan)} harcadın; bu gidişle ay sonunda yaklaşık {_tl(tahmin)} olur."
        return sonuc

    kalan = sinir - harcanan
    sonuc["kalan"] = round(kalan, 2)
    # Bugün de alışveriş yapılabilir; kalan bütçe bugün dahil kalan günlere bölünür.
    sonuc["gunluk_kalan"] = round(max(kalan, 0) / (kalan_gun + 1), 2)
    if harcanan > sinir:
        sonuc["seviye"] = "asildi"
        sonuc["mesaj"] = f"Bu ayki {_tl(sinir)} sınırını {_tl(harcanan - sinir)} aştın."
    elif tahmin is not None and tahmin > sinir:
        sonuc["seviye"] = "asacak"
        sonuc["asim_tahmini"] = round(tahmin - sinir, 2)
        sonuc["mesaj"] = (
            f"Bu gidişle ay sonunda yaklaşık {_tl(tahmin)} harcayacaksın; {_tl(sinir)} sınırını "
            f"{_tl(tahmin - sinir)} aşar. Sınırda kalmak için günde en çok {_tl(sonuc['gunluk_kalan'])} harcayabilirsin."
        )
    elif harcanan >= DIKKAT_ORANI * sinir:
        sonuc["seviye"] = "dikkat"
        sonuc["mesaj"] = f"Sınırın %{round(harcanan / sinir * 100)}'ini harcadın; {_tl(kalan)} kaldı, ay bitimine {kalan_gun} gün var."
    else:
        sonuc["seviye"] = "iyi"
        if tahmin is None:
            sonuc["mesaj"] = f"{_tl(harcanan)} harcadın, {_tl(kalan)} kaldı. Ay sonu tahmini için birkaç gün daha fiş gerekiyor."
        else:
            sonuc["mesaj"] = f"{_tl(harcanan)} harcadın, {_tl(kalan)} kaldı. Bu gidişle ay sonunda yaklaşık {_tl(tahmin)} olur."
    return sonuc
