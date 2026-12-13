"""Open Prices (Open Food Facts) fiyatları. Veri ODbL lisanslıdır.

Open Prices'a fiyatları gönüllüler girer: raf etiketi ya da fiş fotoğrafı yükleyip
barkod ve fiyatı yazarlar. Bu yüzden Türkiye için veri azdır ve şehir, mağaza ve
tarih bakımından dağınıktır. Bu modül yalnızca kullanıcının izleme listesine
eklediği barkodların Türk lirası fiyatlarını okur.

Fiyatı giren kişinin kullanıcı adı ve mağaza konumu saklanmaz; yalnızca tarih ve fiyat alınır.
Lisans koşulu: kaynak belirtilmeli; veri, açık olmayan veriyle birleştirilip yayımlanmamalı.
"""

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

from .nazik import NazikIstemci

ATIF = "Open Prices (Open Food Facts katkıcıları), ODbL"
VARSAYILAN_API = "https://prices.openfoodfacts.org/api/v1/prices"
# API ülke süzgecini kabul etmiyor (13 Ara 2026'da denendi); Türkiye fiyatları para birimiyle seçilir.
PARA_BIRIMI = "TRY"


def barkod_normalle(metin: str) -> str:
    b = re.sub(r"\s+", "", metin)
    if not re.fullmatch(r"\d{8,14}", b):
        raise ValueError(f"barkod 8-14 haneli bir sayı olmalı: '{metin}'")
    return b


@dataclass(frozen=True)
class OpFiyat:
    tarih: date
    barkod: str
    fiyat: Decimal
    indirimli: bool
    urun_adi: str | None = None


def fiyat_coz(k: dict) -> OpFiyat | None:
    """API'den gelen bir fiyat kaydını çözer. Kullanılamayan kayıt için None."""
    if k.get("currency") != PARA_BIRIMI or k.get("type", "PRODUCT") != "PRODUCT":
        return None
    if k.get("duplicate_of") or not k.get("product_code"):
        return None
    try:
        fiyat = Decimal(str(k["price"]))
        tarih = date.fromisoformat(str(k["date"]))
    except (KeyError, ValueError, InvalidOperation):
        return None
    if fiyat <= 0:
        return None
    urun = k.get("product") or {}
    ad = (urun.get("product_name") or k.get("product_name") or "").strip() or None
    return OpFiyat(tarih, str(k["product_code"]), fiyat, bool(k.get("price_is_discounted")), ad)


def _sayfalar(istemci: NazikIstemci, params: dict, api: str, sayfa: int, en_cok_sayfa: int):
    for no in range(1, en_cok_sayfa + 1):
        yanit = istemci.get(api, params={**params, "size": sayfa, "page": no, "order_by": "-date"}).json()
        for k in yanit.get("items", []):
            yield k
        if no >= int(yanit.get("pages") or 1):
            return


def fiyatlari_cek(
    istemci: NazikIstemci, barkod: str, api: str = VARSAYILAN_API, sayfa: int = 100, en_cok_sayfa: int = 10
) -> list[OpFiyat]:
    """Bir barkodun Türk lirası fiyatları, yeniden eskiye."""
    params = {"product_code": barkod_normalle(barkod), "currency": PARA_BIRIMI}
    return [f for k in _sayfalar(istemci, params, api, sayfa, en_cok_sayfa) if (f := fiyat_coz(k))]


def tum_tl_fiyatlari(
    istemci: NazikIstemci, api: str = VARSAYILAN_API, sayfa: int = 100, en_cok_sayfa: int = 20
) -> list[OpFiyat]:
    """Open Prices'taki bütün Türk lirası fiyatları (ne kadar veri olduğunu görmek için)."""
    params = {"currency": PARA_BIRIMI}
    return [f for k in _sayfalar(istemci, params, api, sayfa, en_cok_sayfa) if (f := fiyat_coz(k))]


@dataclass(frozen=True)
class BarkodOzeti:
    barkod: str
    ad: str | None
    fiyat_sayisi: int
    ay_sayisi: int
    ilk: date
    son: date


def ozetle(fiyatlar: list[OpFiyat]) -> list[BarkodOzeti]:
    """Barkod başına kaç fiyat ve kaç farklı ay var. Seri için bir ürünün en az iki
    farklı ayda fiyatı olmalı; bu yüzden ay sayısına göre sıralanır."""
    gruplar: dict[str, list[OpFiyat]] = {}
    for f in fiyatlar:
        gruplar.setdefault(f.barkod, []).append(f)
    sonuc = []
    for barkod, liste in gruplar.items():
        ad = next((f.urun_adi for f in liste if f.urun_adi), None)
        aylar = {(f.tarih.year, f.tarih.month) for f in liste}
        tarihler = [f.tarih for f in liste]
        sonuc.append(BarkodOzeti(barkod, ad, len(liste), len(aylar), min(tarihler), max(tarihler)))
    return sorted(sonuc, key=lambda o: (-o.ay_sayisi, -o.fiyat_sayisi, o.barkod))
