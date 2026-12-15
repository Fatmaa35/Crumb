"""Akıllı alışveriş listesi: geçmiş fişlerden öneri ve listenin tahmini tutarı.

Liste telefonda tutulur (markette bağlantı olmasa da açılsın diye); sunucu yalnız iki soruya
cevap verir:

- **Ne alma zamanı geldi?** Bir ürünü en az iki farklı günde aldıysan, iki alım arasındaki
  günlerin medyanı o ürünün "aralığı"dır. Son alımın üstüne aralık eklenince sıradaki alım
  günü çıkar. O gün geldiyse (ya da 2 gün içindeyse) ürün önerilir.
- **Bu liste kaça çıkar?** Listedeki her ad kendi ürünlerinle eşleştirilir ve en son ödediğin
  birim fiyatla, her zamanki miktarın üzerinden tutar tahmin edilir. Hiç almadığın bir ürünün
  fiyatı bilinmez; toplamda ayrıca söylenir.

Modül veritabanından bağımsızdır.
"""

from __future__ import annotations

from datetime import date, timedelta
from statistics import median

from .eslestirme import Alim, ailelere_ayir, gorunen_ad, miktar_metni, sorgu_kapsama

YAKLASAN_GUN = 2  # sıradaki alım günü bu kadar yakınsa "zamanı geldi"
ESKI_FIYAT_GUN = 60  # fiyat bundan eskiyse tahmin düşük kalabilir
SORGU_ESIK = 0.67


def _aile_ozeti(liste: list[Alim], bugun: date) -> dict:
    gunler = sorted({a.tarih for a in liste})
    son_alim = max(liste, key=lambda a: (a.tarih, a.fis_id or 0))
    son_gun = gunler[-1]
    aralik = median((b - a).days for a, b in zip(gunler, gunler[1:])) if len(gunler) >= 2 else None
    adet = median(a.adet for a in liste)
    son_boylar = {a.paket_miktari for a in sorted(liste, key=lambda a: a.tarih)[-3:]}
    tam_adet = round(adet)
    if len(son_boylar) == 1 and tam_adet >= 1 and abs(adet - tam_adet) < 1e-9:
        # Paketli ürün: her zaman aldığın paket sayısı, bugünkü paket boyuyla. Paket küçüldüyse
        # yine 2 paket alırsın, eski boyun kilosunu değil.
        miktar = tam_adet * son_alim.paket_miktari
        miktar_yazisi = miktar_metni(son_alim.paket_miktari, son_alim.birim)
        if tam_adet > 1:
            miktar_yazisi = f"{tam_adet} x {miktar_yazisi}"
    else:
        # Tartılan ya da boyu değişen ürün: alımların ortanca miktarı.
        miktar = median(a.miktar for a in liste)
        miktar_yazisi = miktar_metni(miktar, son_alim.birim)
    tahmini = son_alim.birim_fiyat * miktar
    son_magazalar: dict[str, Alim] = {}
    for a in liste:
        if a.zincir and (bugun - a.tarih).days <= ESKI_FIYAT_GUN:
            son_magazalar[a.zincir] = a
    en_ucuz = min(son_magazalar.values(), key=lambda a: a.birim_fiyat) if len(son_magazalar) >= 2 else None
    return {
        "urun": gorunen_ad(liste),
        "birim": son_alim.birim,
        "alim_gunu": len(gunler),
        "son_alim": son_gun.isoformat(),
        "aralik_gun": None if aralik is None else round(aralik, 1),
        "sonraki": None if aralik is None else (son_gun + timedelta(days=round(aralik))).isoformat(),
        "her_zamanki_miktar": round(miktar, 3),
        "her_zamanki_miktar_metni": miktar_yazisi,
        "her_zamanki_adet": round(adet, 2),
        "paket_miktari": son_alim.paket_miktari,
        "son_birim_fiyat": round(son_alim.birim_fiyat, 2),
        "son_paket_fiyati": round(son_alim.paket_fiyati, 2),
        "tahmini_tutar": round(tahmini, 2),
        "fiyat_tarihi": son_alim.tarih.isoformat(),
        "fiyat_eski": (bugun - son_alim.tarih).days > ESKI_FIYAT_GUN,
        "son_zincir": son_alim.zincir,
        "en_ucuz": None if en_ucuz is None or en_ucuz.zincir == son_alim.zincir else {
            "zincir": en_ucuz.zincir,
            "birim_fiyat": round(en_ucuz.birim_fiyat, 2),
            "tahmini_tutar": round(en_ucuz.birim_fiyat * miktar, 2),
            "tarih": en_ucuz.tarih.isoformat(),
        },
    }


def oneriler(alimlar: list[Alim], bugun: date, en_cok: int = 20) -> dict:
    """Alma zamanı gelenler (en gecikmiş önce) ve en sık alınanlar."""
    zamani_gelen, yakinda, sik = [], [], []
    for _, liste in ailelere_ayir(alimlar).items():
        oz = _aile_ozeti(liste, bugun)
        if oz["aralik_gun"] is None:
            continue
        aralik = max(oz["aralik_gun"], 1)
        gecen = (bugun - date.fromisoformat(oz["son_alim"])).days
        if gecen > 3 * aralik + 30:
            continue  # uzun zamandır alınmıyor: artık almıyor olabilirsin
        oz["gecikme_gun"] = round(gecen - aralik)
        if gecen >= aralik - YAKLASAN_GUN:
            oz["durum"] = "zamani_geldi"
            zamani_gelen.append(oz)
        elif gecen >= aralik - 7:
            oz["durum"] = "yakinda"
            yakinda.append(oz)
        else:
            oz["durum"] = "sonra"
        sik.append(oz)
    zamani_gelen.sort(key=lambda o: (-o["gecikme_gun"] / max(o["aralik_gun"], 1), -o["alim_gunu"]))
    yakinda.sort(key=lambda o: -o["gecikme_gun"])
    sik.sort(key=lambda o: (-o["alim_gunu"], o["urun"]))
    return {
        "bugun": bugun.isoformat(),
        "zamani_gelen": zamani_gelen[:en_cok],
        "yakinda": yakinda[:en_cok],
        "sik_alinan": sik[:en_cok],
        "tahmini_toplam": round(sum(o["tahmini_tutar"] for o in zamani_gelen[:en_cok]), 2),
        "not": "Öneri için bir ürünü en az iki farklı günde almış olman gerekir. Aralık, alımlar arasındaki günlerin medyanıdır.",
    }


def tahmin(kalemler: list[dict], alimlar: list[Alim], bugun: date) -> dict:
    """Listedeki her kalemin tahmini tutarı.

    Kalem: {"ad": "süt", "adet": 2 | None}. `adet` paket sayısıdır; verilmezse her zamanki
    miktar kullanılır. Ad, kendi ürünlerinden sözcükleri en çok örtüşenle eşleşir; eşitlikte
    en sık aldığın seçilir."""
    aileler = ailelere_ayir(alimlar)
    ozetler = {anahtar: _aile_ozeti(liste, bugun) for anahtar, liste in aileler.items()}
    satirlar = []
    for k in kalemler:
        ad = str(k.get("ad", "")).strip()
        adet = k.get("adet")
        en_iyi = None
        for anahtar, liste in aileler.items():
            puan = max(sorgu_kapsama(ad, gorunen_ad(liste)), sorgu_kapsama(ad, anahtar[0]))
            if puan < SORGU_ESIK:
                continue
            siralama = (puan, len({a.tarih for a in liste}), max(a.tarih for a in liste))
            if en_iyi is None or siralama > en_iyi[0]:
                en_iyi = (siralama, anahtar)
        if en_iyi is None:
            satirlar.append({"ad": ad, "adet": adet, "eslesen": None, "tahmini_tutar": None})
            continue
        oz = ozetler[en_iyi[1]]
        if adet:
            tutar = float(adet) * oz["son_paket_fiyati"]
            ucuz = None if oz["en_ucuz"] is None else round(oz["en_ucuz"]["birim_fiyat"] * oz["paket_miktari"] * float(adet), 2)
        else:
            tutar = oz["tahmini_tutar"]
            ucuz = None if oz["en_ucuz"] is None else oz["en_ucuz"]["tahmini_tutar"]
        satirlar.append({
            "ad": ad,
            "adet": adet,
            "eslesen": oz["urun"],
            "miktar_metni": (
                f"{adet:g} x {miktar_metni(oz['paket_miktari'], oz['birim'])}" if adet else oz["her_zamanki_miktar_metni"]
            ),
            "tahmini_tutar": round(tutar, 2),
            "fiyat_tarihi": oz["fiyat_tarihi"],
            "fiyat_eski": oz["fiyat_eski"],
            "son_zincir": oz["son_zincir"],
            "en_ucuz_zincir": None if oz["en_ucuz"] is None else oz["en_ucuz"]["zincir"],
            "en_ucuz_tutar": ucuz,
        })
    bilinen = [s for s in satirlar if s["tahmini_tutar"] is not None]
    return {
        "kalemler": satirlar,
        "toplam": round(sum(s["tahmini_tutar"] for s in bilinen), 2),
        "bilinmeyen": len(satirlar) - len(bilinen),
        "eski_fiyatli": sum(1 for s in bilinen if s["fiyat_eski"]),
        "en_ucuzla_toplam": round(sum(s["en_ucuz_tutar"] or s["tahmini_tutar"] for s in bilinen), 2),
    }
