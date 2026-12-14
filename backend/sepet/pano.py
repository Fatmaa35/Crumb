"""Pano hesapları: kategori kırılımı, en çok artan ürünler, aylık harcama.

endeks.py gibi veritabanından bağımsızdır: düz veri alır, düz veri döndürür.
Hepsi tek bir kullanıcının gözlemleriyle çağrılır.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from statistics import median

from . import endeks, kategoriler
from .endeks import Ay, Gozlem

DONEMLER = {"tum": None, "yil": 13}  # "yil": aynı aydan aynı aya, değişim = yıllık değişim
AZ_AY = 3  # bundan az aylık veride eğilim yorumlanmamalı


@dataclass(frozen=True)
class UrunBilgi:
    ad: str
    birim: str
    kategori: str | None


def ay_metni(a: Ay) -> str:
    return f"{a[0]}-{a[1]:02d}"


def donem_kes(gozlemler: list[Gozlem], ay_sayisi: int | None) -> list[Gozlem]:
    """Son gözlemin ayıyla biten `ay_sayisi` aylık pencere. None: hepsi."""
    if not ay_sayisi or not gozlemler:
        return list(gozlemler)
    son = max(endeks.ay_of(g.tarih) for g in gozlemler)
    toplam = son[0] * 12 + son[1] - 1 - (ay_sayisi - 1)
    bas = (toplam // 12, toplam % 12 + 1)
    return [g for g in gozlemler if endeks.ay_of(g.tarih) >= bas]


def aylik_harcama(gozlemler: list[Gozlem]) -> list[dict]:
    """Her ay fişlerdeki toplam tutar; fiş girilmeyen aylar 0 olarak görünür."""
    if not gozlemler:
        return []
    toplam: dict[Ay, float] = defaultdict(float)
    for g in gozlemler:
        toplam[endeks.ay_of(g.tarih)] += g.harcama
    aylar = endeks.ay_araligi(min(toplam), max(toplam))
    return [{"ay": ay_metni(a), "harcama": round(toplam.get(a, 0.0), 2)} for a in aylar]


def kategori_kirilimi(
    gozlemler: list[Gozlem], urunler: dict[int, UrunBilgi], en_cok_tasima: int = 3
) -> list[dict]:
    """Her kategori için harcama payı ve dönem içi fiyat değişimi.

    Değişim, kategorinin kendi ürünleriyle (kendi harcama ağırlıklarıyla) hesaplanan endeksin
    son değeridir: 100 -> 112 ise %12. Kategori tek ayda görüldüyse değişim yoktur."""
    gruplar: dict[str, list[Gozlem]] = defaultdict(list)
    tahminli: dict[str, set[int]] = defaultdict(set)
    for g in gozlemler:
        bilgi = urunler.get(g.urun_id)
        ad, tahmin = kategoriler.kategori(bilgi.kategori if bilgi else None, bilgi.ad if bilgi else "")
        gruplar[ad].append(g)
        if tahmin:
            tahminli[ad].add(g.urun_id)
    genel = sum(g.harcama for g in gozlemler) or 1.0
    sonuc = []
    for ad, liste in gruplar.items():
        noktalar = endeks.kisisel_endeks(liste, en_cok_tasima=en_cok_tasima)
        urun_sayisi = len({g.urun_id for g in liste})
        degisim = round(noktalar[-1].endeks - 100, 2) if len(noktalar) >= 2 else None
        uyari = None
        if len(noktalar) < 2:
            uyari = "Tek ayda görüldü; değişim yok."
        elif urun_sayisi < 2:
            uyari = "Tek ürün; kategorinin genelini yansıtmayabilir."
        sonuc.append({
            "kategori": ad,
            "harcama": round(sum(g.harcama for g in liste), 2),
            "pay": round(sum(g.harcama for g in liste) / genel, 4),
            "urun_sayisi": urun_sayisi,
            "tahmini_urun_sayisi": len(tahminli[ad]),
            "degisim_yuzde": degisim,
            "son_aylik_yuzde": (
                None if len(noktalar) < 2 or noktalar[-1].aylik_degisim is None else round(noktalar[-1].aylik_degisim, 2)
            ),
            "seri": [{"ay": ay_metni(n.ay), "endeks": round(n.endeks, 2)} for n in noktalar],
            "uyari": uyari,
        })
    sonuc.sort(key=lambda k: -k["harcama"])
    return sonuc


def urun_degisimleri(gozlemler: list[Gozlem], urunler: dict[int, UrunBilgi], kac: int = 5) -> dict:
    """Her ürünün ilk ve son alındığı aydaki medyan birim fiyatı karşılaştırılır.

    Yalnız en az iki farklı ayda alınan ürünler girer; taşınan (tahmini) fiyat kullanılmaz."""
    fiyatlar: dict[int, dict[Ay, list[float]]] = defaultdict(lambda: defaultdict(list))
    harcama: dict[int, float] = defaultdict(float)
    for g in gozlemler:
        fiyatlar[g.urun_id][endeks.ay_of(g.tarih)].append(g.birim_fiyat)
        harcama[g.urun_id] += g.harcama
    satirlar = []
    for urun_id, aylar in fiyatlar.items():
        if len(aylar) < 2:
            continue
        ilk, son = min(aylar), max(aylar)
        f_ilk, f_son = median(aylar[ilk]), median(aylar[son])
        if f_ilk <= 0:
            continue
        bilgi = urunler.get(urun_id)
        satirlar.append({
            "urun": bilgi.ad if bilgi else str(urun_id),
            "birim": bilgi.birim if bilgi else "",
            "ilk_ay": ay_metni(ilk),
            "son_ay": ay_metni(son),
            "ilk_birim_fiyat": round(f_ilk, 2),
            "son_birim_fiyat": round(f_son, 2),
            "degisim_yuzde": round((f_son / f_ilk - 1) * 100, 1),
            "ay_sayisi": len(aylar),
            "harcama": round(harcama[urun_id], 2),
        })
    artanlar = sorted((r for r in satirlar if r["degisim_yuzde"] > 0), key=lambda r: -r["degisim_yuzde"])[:kac]
    dusenler = sorted((r for r in satirlar if r["degisim_yuzde"] < 0), key=lambda r: r["degisim_yuzde"])[:kac]
    return {
        "karsilastirilabilir_urun": len(satirlar),
        "toplam_urun": len(fiyatlar),
        "artanlar": artanlar,
        "dusenler": dusenler,
    }


def donem_degisimi(aylar: list[dict]) -> dict:
    """Karşılaştırma tablosundan dönemin başından sonuna toplam değişim (ilk ay = 100)."""
    if len(aylar) < 2:
        return {"bas_ay": aylar[0]["ay"] if aylar else None, "son_ay": aylar[-1]["ay"] if aylar else None,
                "kisisel_yuzde": None, "resmi_yuzde": None}
    bas, son = aylar[0], aylar[-1]
    resmi = None
    if son.get("resmi_endeks") is not None and bas.get("resmi_endeks"):
        resmi = round((son["resmi_endeks"] / bas["resmi_endeks"] - 1) * 100, 2)
    return {
        "bas_ay": bas["ay"],
        "son_ay": son["ay"],
        "kisisel_yuzde": round(son["kisisel_endeks"] / bas["kisisel_endeks"] * 100 - 100, 2),
        "resmi_yuzde": resmi,
    }


def kisisel_uyarilar(urun_sayisi: int, aylar: list[dict], fis_sayisi: int) -> list[str]:
    """Kişisel serinin neden henüz güvenilir olmayabileceğini açıkça söyler."""
    from .servis import veri_uyarilari  # döngüsel içe aktarmayı önlemek için

    uyarilar = veri_uyarilari(urun_sayisi, aylar)
    if 2 <= len(aylar) < AZ_AY:
        uyarilar.append(f"Yalnız {len(aylar)} ay var; eğilim yorumlamak için birkaç ay daha fiş gir.")
    if fis_sayisi < 5:
        uyarilar.append(f"Toplam {fis_sayisi} fiş var; az fişte tek bir indirim sonucu çok değiştirir.")
    return uyarilar
