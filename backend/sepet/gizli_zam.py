"""Gizli zam: paket küçülürken fiyatın aynı kalması (ya da daha az düşmesi).

Raf fiyatına bakan biri zammı görmez; ama 500 g makarna 400 g olup aynı fiyattan satılıyorsa
kilogram fiyatı %25 artmıştır. Fişteki paket içeriği ve tutar bunu yakalamaya yeter.

Yöntem:
1. Alımlar aileye ayrılır (eslestirme.aile_anahtari): paket boyutu addan atılır, böylece
   'MAKARNA 500 G' ile 'MAKARNA 400 G' aynı ürünün iki boyutu sayılır.
2. Her ailede alımlar tarih sırasıyla aynı boyutlu dönemlere bölünür (%3'ten az fark aynı boyut).
3. Bir dönemden daha küçük boyutlu bir sonrakine geçiş, eski boyut o tarihten sonra hiç
   alınmamışsa ve yeni boyut daha önce hiç alınmamışsa "paket değişti" sayılır. Bu koşul, aynı
   ürünün iki boyutunu dönüşümlü alan birinde (1 kg ve 500 g) yanlış uyarıyı önler.
4. Paket fiyatı olarak her dönemin sınıra en yakın en çok 3 alımının medyanı alınır; tek bir
   indirimli fiş sonucu çevirmesin diye.
5. Birim fiyat en az %1 arttıysa uyarı verilir. Paket fiyatı aynı kaldıysa ya da düştüyse
   zammın tamamı gizlidir; paket fiyatı da arttıysa bir kısmı gizlidir.
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import median

from .eslestirme import Alim, ailelere_ayir, gorunen_ad, miktar_metni

AYNI_BOYUT_TOLERANSI = 0.03  # %3'ten az fark aynı paket sayılır (yuvarlama, OCR)
EN_AZ_BIRIM_ARTIS = 0.01
DONEM_ORNEK = 3


@dataclass
class _Donem:
    miktar: float
    alimlar: list[Alim]


def _ayni_boyut(a: float, b: float) -> bool:
    return abs(a - b) / max(a, b) < AYNI_BOYUT_TOLERANSI


def _donemlere_bol(alimlar: list[Alim]) -> list[_Donem]:
    donemler: list[_Donem] = []
    for a in alimlar:
        if donemler and _ayni_boyut(donemler[-1].miktar, a.paket_miktari):
            donemler[-1].alimlar.append(a)
        else:
            donemler.append(_Donem(a.paket_miktari, [a]))
    return donemler


def _yuzde(x: float) -> float:
    return round(x * 100, 1)


def _yuzde_metni(x: float) -> str:
    """0.325 -> '32,5' (Türkçe ondalık virgülü)."""
    return f"{_yuzde(x):g}".replace(".", ",")


def aile_incele(alimlar: list[Alim]) -> list[dict]:
    """Tek bir ailenin (tarihe göre sıralı alımları) içindeki paket küçülmeleri."""
    donemler = _donemlere_bol(alimlar)
    olaylar = []
    for i in range(1, len(donemler)):
        eski, yeni = donemler[i - 1], donemler[i]
        if yeni.miktar >= eski.miktar:
            continue
        sonraki = [a for d in donemler[i:] for a in d.alimlar]
        onceki = [a for d in donemler[:i] for a in d.alimlar]
        if any(_ayni_boyut(a.paket_miktari, eski.miktar) for a in sonraki):
            continue  # eski boyut hâlâ alınıyor: iki boyut yan yana, paket değişmedi
        if any(_ayni_boyut(a.paket_miktari, yeni.miktar) for a in onceki):
            continue  # küçük boyut zaten vardı
        eski_ornek = eski.alimlar[-DONEM_ORNEK:]
        yeni_ornek = yeni.alimlar[:DONEM_ORNEK]
        eski_paket = median(a.paket_fiyati for a in eski_ornek)
        yeni_paket = median(a.paket_fiyati for a in yeni_ornek)
        if eski_paket <= 0:
            continue
        eski_birim = eski_paket / eski.miktar
        yeni_birim = yeni_paket / yeni.miktar
        birim_artis = yeni_birim / eski_birim - 1
        if birim_artis < EN_AZ_BIRIM_ARTIS:
            continue  # fiyat da küçüldü: dürüst bir küçük paket
        paket_degisim = yeni_paket / eski_paket - 1
        kuculme = 1 - yeni.miktar / eski.miktar
        # Küçülmenin tek başına birim fiyata etkisi (paket fiyatı sabit olsaydı).
        kuculme_etkisi = eski.miktar / yeni.miktar - 1
        tur = "gizli" if paket_degisim <= 0.005 else "kismen"
        gizli_pay = 1.0 if tur == "gizli" else min(1.0, kuculme_etkisi / birim_artis)
        # Yeni boyutta aldıkların, eski kilogram fiyatıyla ne tutardı?
        fark = sum(a.tutar - a.miktar * eski_birim for a in yeni.alimlar)
        birim = alimlar[0].birim
        ad = gorunen_ad(alimlar)
        eski_m, yeni_m = miktar_metni(eski.miktar, birim), miktar_metni(yeni.miktar, birim)
        if tur == "gizli":
            aciklama = (
                f"Paket {eski_m} → {yeni_m} küçüldü, paket fiyatı {'aynı kaldı' if abs(paket_degisim) < 0.005 else 'neredeyse aynı kaldı'}; "
                f"{birim} fiyatı %{_yuzde_metni(birim_artis)} arttı."
            )
        else:
            aciklama = (
                f"Paket {eski_m} → {yeni_m} küçüldü ve paket fiyatı da %{_yuzde_metni(paket_degisim)} arttı; "
                f"{birim} fiyatındaki %{_yuzde_metni(birim_artis)} artışın yaklaşık %{round(gizli_pay * 100)} kadarı küçülmeden geliyor."
            )
        olaylar.append({
            "urun": ad,
            "eski_ad": eski.alimlar[-1].urun,
            "yeni_ad": yeni.alimlar[0].urun,
            "birim": birim,
            "tur": tur,
            "eski_miktar": round(eski.miktar, 4),
            "yeni_miktar": round(yeni.miktar, 4),
            "eski_miktar_metni": eski_m,
            "yeni_miktar_metni": yeni_m,
            "kuculme_yuzde": _yuzde(kuculme),
            "eski_paket_fiyati": round(eski_paket, 2),
            "yeni_paket_fiyati": round(yeni_paket, 2),
            "paket_fiyat_degisim_yuzde": _yuzde(paket_degisim),
            "eski_birim_fiyat": round(eski_birim, 2),
            "yeni_birim_fiyat": round(yeni_birim, 2),
            "birim_fiyat_degisim_yuzde": _yuzde(birim_artis),
            "gizli_pay_yuzde": round(gizli_pay * 100),
            "son_eski_tarih": eski.alimlar[-1].tarih.isoformat(),
            "ilk_yeni_tarih": yeni.alimlar[0].tarih.isoformat(),
            "eski_alim_sayisi": len(eski.alimlar),
            "yeni_alim_sayisi": len(yeni.alimlar),
            "zincirler": sorted({a.zincir for a in eski_ornek + yeni_ornek if a.zincir}),
            "fazladan_odenen": round(max(fark, 0.0), 2),
            # Tek fişe dayanan sonuç, bir indirim ya da yanlış girilmiş paket boyutu olabilir.
            "guven": "yuksek" if len(eski.alimlar) >= 2 and len(yeni.alimlar) >= 2 else "dusuk",
            "aciklama": aciklama,
        })
    return olaylar


def bul(alimlar: list[Alim]) -> dict:
    """Bütün alımlardaki paket küçülmeleri, en yenisi önce."""
    olaylar = []
    for _, liste in ailelere_ayir(alimlar).items():
        olaylar += aile_incele(liste)
    olaylar.sort(key=lambda o: (o["ilk_yeni_tarih"], o["birim_fiyat_degisim_yuzde"]), reverse=True)
    return {
        "olaylar": olaylar,
        "incelenen_urun": len({a.aile for a in alimlar}),
        "toplam_fazladan": round(sum(o["fazladan_odenen"] for o in olaylar), 2),
        "not": (
            "Paket boyutu fişteki ürün adından ya da senin girdiğin paket içeriğinden alınır. "
            "Bir ürünü hep aynı boyutta aldıysan, küçülme ancak yeni boyuttaki ilk fişte görünür."
        ),
    }
