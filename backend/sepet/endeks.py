"""Kişisel sepet enflasyonu hesabı.

Bu modül veritabanından bağımsızdır: düz Python verisi alır, düz Python verisi
döndürür. Böylece yöntemin her adımı birim testleriyle doğrulanabilir.

Yöntem (ayrıntısı docs/TASARIM.md içinde):
1. Her fiş satırından birim fiyat çıkar (TL/kg, TL/l ya da TL/adet).
2. Her ürün için ayın fiyatı = o aydaki birim fiyatların medyanı.
3. Ürün bir ay alınmadıysa son fiyat en çok `en_cok_tasima` ay ileri taşınır.
4. Aylık bağ = sabit harcama ağırlıklı fiyat oranlarının ortalaması
   (Laspeyres tipi). Yalnız iki ayda da fiyatı olan ürünler girer; ağırlıklar
   onlar arasında yeniden ölçeklenir.
5. Endeks bağlar çarpılarak zincirlenir, ilk ay = 100.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from statistics import median

Ay = tuple[int, int]  # (yıl, ay)


@dataclass(frozen=True)
class Gozlem:
    """Tek bir fiş satırından çıkan birim fiyat gözlemi."""

    urun_id: int
    tarih: date
    birim_fiyat: float  # TL / temel birim
    harcama: float  # satır tutarı, TL


@dataclass(frozen=True)
class EndeksNoktasi:
    ay: Ay
    endeks: float
    aylik_degisim: float | None  # yüzde, ilk ayda None
    kapsama: float  # ağırlığın gerçekten gözlenen (taşınmamış) payı, 0-1


def ay_of(d: date) -> Ay:
    return (d.year, d.month)


def sonraki_ay(a: Ay) -> Ay:
    yil, ay = a
    return (yil + 1, 1) if ay == 12 else (yil, ay + 1)


def ay_araligi(bas: Ay, son: Ay) -> list[Ay]:
    aylar = [bas]
    while aylar[-1] < son:
        aylar.append(sonraki_ay(aylar[-1]))
    return aylar


def birim_fiyat(satir_tutari: float, adet: float, paket_miktari: float) -> float:
    """3 paket x 0,5 kg için 90 TL -> 60 TL/kg."""
    toplam = adet * paket_miktari
    if toplam <= 0:
        raise ValueError("adet ve paket miktarı pozitif olmalı")
    return satir_tutari / toplam


def harcama_agirliklari(gozlemler: list[Gozlem]) -> dict[int, float]:
    """Her ürünün toplam harcama içindeki payı. Toplamı 1 olur."""
    toplamlar: dict[int, float] = defaultdict(float)
    for g in gozlemler:
        toplamlar[g.urun_id] += g.harcama
    genel = sum(toplamlar.values())
    if genel <= 0:
        return {}
    return {u: t / genel for u, t in toplamlar.items()}


def aylik_fiyatlar(
    gozlemler: list[Gozlem], en_cok_tasima: int = 3
) -> tuple[list[Ay], dict[int, dict[Ay, tuple[float, bool]]]]:
    """Ürün -> ay -> (fiyat, tasindi_mi). Taşıma sınırını aşan aylar boş kalır."""
    if not gozlemler:
        return [], {}
    ham: dict[int, dict[Ay, list[float]]] = defaultdict(lambda: defaultdict(list))
    for g in gozlemler:
        ham[g.urun_id][ay_of(g.tarih)].append(g.birim_fiyat)

    aylar = ay_araligi(min(ay_of(g.tarih) for g in gozlemler), max(ay_of(g.tarih) for g in gozlemler))
    sonuc: dict[int, dict[Ay, tuple[float, bool]]] = {}
    for urun, ay_fiyat in ham.items():
        seri: dict[Ay, tuple[float, bool]] = {}
        son_fiyat: float | None = None
        bosluk = 0
        for a in aylar:
            if a in ay_fiyat:
                son_fiyat = median(ay_fiyat[a])
                bosluk = 0
                seri[a] = (son_fiyat, False)
            elif son_fiyat is not None and bosluk < en_cok_tasima:
                bosluk += 1
                seri[a] = (son_fiyat, True)
            else:
                bosluk += 1
        sonuc[urun] = seri
    return aylar, sonuc


def kisisel_endeks(
    gozlemler: list[Gozlem],
    agirliklar: dict[int, float] | None = None,
    en_cok_tasima: int = 3,
) -> list[EndeksNoktasi]:
    """Zincirlenmiş, sabit ağırlıklı kişisel sepet endeksi (ilk ay = 100)."""
    aylar, fiyatlar = aylik_fiyatlar(gozlemler, en_cok_tasima)
    if not aylar:
        return []
    w = agirliklar if agirliklar is not None else harcama_agirliklari(gozlemler)

    def kapsama(a: Ay) -> float:
        gozlenen = sum(w.get(u, 0) for u, s in fiyatlar.items() if a in s and not s[a][1])
        return gozlenen / sum(w.values()) if w else 0.0

    noktalar = [EndeksNoktasi(aylar[0], 100.0, None, kapsama(aylar[0]))]
    for onceki, simdiki in zip(aylar, aylar[1:]):
        eslesen = [u for u, s in fiyatlar.items() if onceki in s and simdiki in s and w.get(u, 0) > 0]
        toplam_w = sum(w[u] for u in eslesen)
        if toplam_w > 0:
            bag = sum(w[u] * fiyatlar[u][simdiki][0] / fiyatlar[u][onceki][0] for u in eslesen) / toplam_w
        else:
            bag = 1.0  # bu ay hiç karşılaştırılabilir fiyat yok; endeks yerinde kalır
        yeni = noktalar[-1].endeks * bag
        noktalar.append(EndeksNoktasi(simdiki, yeni, (bag - 1) * 100, kapsama(simdiki)))
    return noktalar


def yeniden_bazla(seri: dict[Ay, float], baz: Ay) -> dict[Ay, float]:
    """Seriyi `baz` ayı = 100 olacak şekilde ölçekler."""
    if baz not in seri:
        raise KeyError(f"baz ayı seride yok: {baz}")
    b = seri[baz]
    return {a: 100 * v / b for a, v in seri.items()}


def zincirle(eski: dict[Ay, float], yeni: dict[Ay, float]) -> dict[Ay, float]:
    """Farklı baz yıllı iki resmî seriyi (ör. 2003=100 ve 2025=100) birleştirir.

    En son ortak ayda eski seri yeni serinin ölçeğine çekilir; ortak aydan
    sonrası için yeni seri kullanılır. Böylece aylık ve yıllık değişimler korunur.
    """
    ortak = sorted(set(eski) & set(yeni))
    if not ortak:
        raise ValueError("iki serinin ortak ayı yok, zincirlenemez")
    m = ortak[-1]
    oran = yeni[m] / eski[m]
    birlesik = {a: v * oran for a, v in eski.items() if a <= m}
    birlesik.update({a: v for a, v in yeni.items() if a >= m})
    return birlesik


def yillik_degisim(seri: dict[Ay, float]) -> dict[Ay, float]:
    """12 ay önceye göre yüzde değişim; 12 ay öncesi olmayan aylar atlanır."""
    sonuc = {}
    for (yil, ay), v in seri.items():
        onceki = seri.get((yil - 1, ay))
        if onceki:
            sonuc[(yil, ay)] = (v / onceki - 1) * 100
    return sonuc
