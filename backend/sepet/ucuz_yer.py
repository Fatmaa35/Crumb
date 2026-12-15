"""Nerede daha ucuzdu: aldığın ürünün aynı dönemde başka yerdeki fiyatı.

İki ayrı karşılaştırma yapılır ve sonuçlar karıştırılmaz:

1. **Kendi mağazaların.** Aynı ürünü farklı marketlerden aldıysan, her alım aynı ürünün
   ±30 gün içinde başka bir markette ödediğin birim fiyatla karşılaştırılır. Kaynak senin
   fişlerin olduğu için en güvenilir karşılaştırma budur.
2. **Dış raf fiyatları.** ŞOK sitesindeki raf fiyatı ve Open Prices gönüllü fiyatları, ürün
   adı eşleşirse ±7 gün içindeki gözlemle karşılaştırılır. ŞOK'tan aldığın bir ürün ŞOK'un
   kendi fiyatıyla karşılaştırılmaz.

Hal fiyatı toptan fiyattır; markette hal fiyatına almak mümkün değildir. Bu yüzden tasarrufa
hiç katılmaz, yalnız "ödediğin fiyat hal fiyatının kaç katı" olarak ayrıca gösterilir.

Modül veritabanından bağımsızdır.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from statistics import median

from .eslestirme import Alim, ailelere_ayir, en_iyi_eslesme, gorunen_ad, katla

KENDI_PENCERE_GUN = 30
DIS_PENCERE_GUN = 7
EN_AZ_FARK = 0.02  # %2'den küçük farklar tasarruf sayılmaz (yuvarlama, tartı farkı)
DIS_ESIK = 0.75


@dataclass(frozen=True)
class DisUrun:
    id: int
    kaynak: str  # sok | izmir-hal | open-prices
    tur: str  # raf | hal | gonullu
    kaynak_adi: str
    ad: str
    birim: str


@dataclass(frozen=True)
class DisGozlem:
    izlenen_id: int
    tarih: date
    birim_fiyat: float


def _zincir(z: str | None) -> str:
    return katla(z or "")


def kendi_magazalar(alimlar: list[Alim]) -> dict:
    """Her alımı, aynı ürünün yakın tarihte başka bir markette ödenen en düşük medyan birim fiyatıyla karşılaştırır."""
    urunler = []
    zincir_ozeti: dict[str, dict] = defaultdict(lambda: {"alim": 0, "pahali_alim": 0, "tasarruf": 0.0})
    for _, liste in ailelere_ayir([a for a in alimlar if a.zincir]).items():
        if len({_zincir(a.zincir) for a in liste}) < 2:
            continue
        satir_tasarruf, ornekler = 0.0, []
        en_ucuz_sayac: dict[str, int] = defaultdict(int)
        for a in liste:
            zincir_ozeti[a.zincir]["alim"] += 1
            yakin: dict[str, list[float]] = defaultdict(list)
            adlar: dict[str, str] = {}
            for b in liste:
                if _zincir(b.zincir) == _zincir(a.zincir) or abs((b.tarih - a.tarih).days) > KENDI_PENCERE_GUN:
                    continue
                yakin[_zincir(b.zincir)].append(b.birim_fiyat)
                adlar[_zincir(b.zincir)] = b.zincir
            if not yakin:
                continue
            z, fiyat = min(((z, median(f)) for z, f in yakin.items()), key=lambda x: x[1])
            if fiyat >= a.birim_fiyat * (1 - EN_AZ_FARK):
                continue
            kazanc = (a.birim_fiyat - fiyat) * a.miktar
            satir_tasarruf += kazanc
            en_ucuz_sayac[adlar[z]] += 1
            zincir_ozeti[a.zincir]["pahali_alim"] += 1
            zincir_ozeti[a.zincir]["tasarruf"] += kazanc
            ornekler.append({
                "tarih": a.tarih.isoformat(),
                "zincir": a.zincir,
                "odedigin_birim_fiyat": round(a.birim_fiyat, 2),
                "ucuz_zincir": adlar[z],
                "ucuz_birim_fiyat": round(fiyat, 2),
                "tasarruf": round(kazanc, 2),
            })
        if not ornekler:
            continue
        son = {}
        for a in liste:  # her marketteki en son birim fiyat
            son[a.zincir] = a
        urunler.append({
            "urun": gorunen_ad(liste),
            "birim": liste[0].birim,
            "en_ucuz_zincir": max(en_ucuz_sayac, key=en_ucuz_sayac.get),
            "olasi_tasarruf": round(satir_tasarruf, 2),
            "pahali_alim_sayisi": len(ornekler),
            "alim_sayisi": len(liste),
            "son_fiyatlar": sorted(
                ({"zincir": z, "birim_fiyat": round(a.birim_fiyat, 2), "tarih": a.tarih.isoformat()} for z, a in son.items()),
                key=lambda x: x["birim_fiyat"],
            ),
            "ornekler": ornekler[-5:],
        })
    urunler.sort(key=lambda u: -u["olasi_tasarruf"])
    zincirler = [
        {"zincir": z, "alim": v["alim"], "pahali_alim": v["pahali_alim"], "tasarruf": round(v["tasarruf"], 2)}
        for z, v in zincir_ozeti.items()
    ]
    zincirler.sort(key=lambda z: -z["tasarruf"])
    return {
        "urunler": urunler,
        "zincirler": zincirler,
        "toplam_tasarruf": round(sum(u["olasi_tasarruf"] for u in urunler), 2),
    }


def eslesmeleri_kur(
    alimlar: list[Alim], dis_urunler: list[DisUrun], elle: dict[int, int | None]
) -> dict[int, list[tuple[DisUrun, float, bool]]]:
    """Kişinin her ürünü (urun_id) için eşleşen dış ürünler: (dış ürün, puan, elle mi).

    Tür başına (raf, gönüllü, hal) en çok bir dış ürün seçilir; böylece bir ürün hem bir raf
    fiyatıyla hem bir hal fiyatıyla karşılaştırılabilir.
    `elle`: kişinin düzelttiği eşleşmeler; değeri None ise o ürün hiçbir dış ürünle eşleşmez."""
    sonuc: dict[int, list[tuple[DisUrun, float, bool]]] = {}
    dis_by_id = {d.id: d for d in dis_urunler}
    urunler = {a.urun_id: a for a in alimlar}
    for urun_id, a in urunler.items():
        if urun_id in elle:
            hedef = elle[urun_id]
            sonuc[urun_id] = [(dis_by_id[hedef], 1.0, True)] if hedef in dis_by_id else []
            continue
        secilen = []
        for tur in ("raf", "gonullu", "hal"):
            adaylar = {d.id: d.ad for d in dis_urunler if d.tur == tur and d.birim == a.birim}
            bulunan = en_iyi_eslesme(a.urun, adaylar, DIS_ESIK)
            if bulunan:
                secilen.append((dis_by_id[bulunan[0]], round(bulunan[1], 2), False))
        sonuc[urun_id] = secilen
    return sonuc


def _yakin_gozlem(gozlemler: list[DisGozlem], gun: date) -> DisGozlem | None:
    """±7 gün içindeki en yakın gözlem; eşitlikte alımdan önceki (o gün rafta olan) seçilir."""
    adaylar = [g for g in gozlemler if abs((g.tarih - gun).days) <= DIS_PENCERE_GUN]
    if not adaylar:
        return None
    return min(adaylar, key=lambda g: (abs((g.tarih - gun).days), g.tarih > gun))


def dis_kaynaklar(
    alimlar: list[Alim],
    dis_urunler: list[DisUrun],
    gozlemler: list[DisGozlem],
    elle: dict[int, int | None] | None = None,
) -> dict:
    elle = elle or {}
    eslesmeler = eslesmeleri_kur(alimlar, dis_urunler, elle)
    gozlem_by: dict[int, list[DisGozlem]] = defaultdict(list)
    for g in gozlemler:
        gozlem_by[g.izlenen_id].append(g)

    raf: dict[tuple[int, int], dict] = {}
    hal: dict[tuple[int, int], dict] = {}
    for a in alimlar:
        for d, puan, el in eslesmeler.get(a.urun_id) or []:
            if d.kaynak == "sok" and _zincir(a.zincir) == "SOK":
                continue  # ŞOK'tan alınanı ŞOK'un kendi rafıyla karşılaştırmanın anlamı yok
            g = _yakin_gozlem(gozlem_by[d.id], a.tarih)
            if g is None or g.birim_fiyat <= 0:
                continue
            anahtar = (a.urun_id, d.id)
            if d.tur == "hal":
                k = hal.setdefault(anahtar, {"urun": a.urun, "birim": a.birim, "dis_ad": d.ad, "kaynak": d.kaynak_adi,
                                             "oranlar": [], "son": None})
                k["oranlar"].append(a.birim_fiyat / g.birim_fiyat)
                k["son"] = (a, g)
                continue
            k = raf.setdefault(anahtar, {"urun": a.urun, "birim": a.birim, "dis_ad": d.ad, "kaynak": d.kaynak_adi,
                                         "kaynak_kodu": d.kaynak, "puan": puan, "elle": el,
                                         "karsilastirilan": 0, "pahali": 0, "tasarruf": 0.0, "son": None})
            k["karsilastirilan"] += 1
            k["son"] = (a, g)
            if g.birim_fiyat < a.birim_fiyat * (1 - EN_AZ_FARK):
                k["pahali"] += 1
                k["tasarruf"] += (a.birim_fiyat - g.birim_fiyat) * a.miktar

    raf_satirlari = []
    for k in raf.values():
        a, g = k.pop("son")
        k["tasarruf"] = round(k["tasarruf"], 2)
        k["son_alim"] = {"tarih": a.tarih.isoformat(), "zincir": a.zincir, "birim_fiyat": round(a.birim_fiyat, 2)}
        k["son_dis"] = {"tarih": g.tarih.isoformat(), "birim_fiyat": round(g.birim_fiyat, 2)}
        raf_satirlari.append(k)
    raf_satirlari.sort(key=lambda k: (-k["tasarruf"], k["urun"]))

    hal_satirlari = []
    for k in hal.values():
        a, g = k.pop("son")
        k["kat"] = round(median(k.pop("oranlar")), 2)
        k["son_alim"] = {"tarih": a.tarih.isoformat(), "birim_fiyat": round(a.birim_fiyat, 2)}
        k["son_hal"] = {"tarih": g.tarih.isoformat(), "birim_fiyat": round(g.birim_fiyat, 2)}
        hal_satirlari.append(k)
    hal_satirlari.sort(key=lambda k: -k["kat"])

    eslesme_listesi = []
    adlar = {a.urun_id: a.urun for a in alimlar}
    for urun_id, secilen in sorted(eslesmeler.items(), key=lambda x: adlar[x[0]]):
        if urun_id in elle and elle[urun_id] is None:
            eslesme_listesi.append({"urun_id": urun_id, "urun": adlar[urun_id], "izlenen_id": None, "dis_ad": None,
                                    "kaynak": None, "puan": None, "elle": True})
        for d, puan, el in secilen or []:
            eslesme_listesi.append({"urun_id": urun_id, "urun": adlar[urun_id], "izlenen_id": d.id, "dis_ad": d.ad,
                                    "kaynak": d.kaynak_adi, "puan": puan, "elle": el})
    return {
        "raf": raf_satirlari,
        "hal": hal_satirlari,
        "eslesmeler": eslesme_listesi,
        "toplam_tasarruf": round(sum(k["tasarruf"] for k in raf_satirlari), 2),
    }


def karsilastir(
    alimlar: list[Alim],
    dis_urunler: list[DisUrun],
    gozlemler: list[DisGozlem],
    elle: dict[int, int | None] | None = None,
) -> dict:
    kendi = kendi_magazalar(alimlar)
    dis = dis_kaynaklar(alimlar, dis_urunler, gozlemler, elle)
    uyarilar = []
    if not alimlar:
        uyarilar.append("Bu dönemde fiş yok.")
    elif not kendi["urunler"] and len({_zincir(a.zincir) for a in alimlar if a.zincir}) < 2:
        uyarilar.append("Kendi fişlerinde karşılaştırma için aynı ürünü en az iki farklı marketten almış olman gerekiyor.")
    if not dis_urunler:
        uyarilar.append("Dış raf fiyatı yok. ŞOK ürünü izlemek için: sepet izle-ekle sok <ürün sayfası> ...")
    return {
        "kendi_magazalar": kendi,
        "dis_kaynaklar": dis,
        "toplam_tasarruf": round(kendi["toplam_tasarruf"] + dis["toplam_tasarruf"], 2),
        "uyarilar": uyarilar,
        "not": (
            "Tasarruf, aynı ürünü aynı dönemde diğer yerdeki birim fiyattan alsaydın ne kadar az ödeyeceğindir. "
            "Raf fiyatı kampanyalı olabilir ve her şubede aynı olmayabilir. Hal fiyatı toptandır; tasarrufa katılmaz."
        ),
    }
