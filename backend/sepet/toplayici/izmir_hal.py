"""İzmir Büyükşehir Belediyesi hal fiyatları (açık veri, CC BY 4.0).

Portal CKAN kullanıyor; veri `datastore_search` uç noktasından sayfa sayfa çekilir.
Alanlar: TARIH, MAL_TURU, MAL_ADI, BIRIM, ASGARI_UCRET, AZAMI_UCRET, ORTALAMA_UCRET.
Bunlar TOPTAN fiyatlardır; market fiyatı gibi sunulmamalıdır.
"""

import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from .nazik import NazikIstemci

ATIF = "İzmir Büyükşehir Belediyesi Açık Veri Portalı, CC BY 4.0"
VARSAYILAN_API = "https://acikveri.bizizmir.com/api/3/action/datastore_search"
# "Güncel Sebze ve Meyve Hal Fiyatları" kaynağı. Yıllık arşivlerin kimlikleri docs/VERI_ERISIMI.md'de.
GUNCEL_KAYNAK = "6457c22a-7eb5-47ec-959f-ae23eb29d502"

_BIRIMLER = {"kg": "kg", "kilogram": "kg", "adet": "adet", "ad": "adet", "lt": "l", "l": "l", "litre": "l"}


def ad_normalle(ad: str) -> str:
    """'ARMUT  S.MARIA ' → 'ARMUT S.MARIA'. Portal adlarında çift boşluk var."""
    return re.sub(r"\s+", " ", ad).strip().upper()


@dataclass(frozen=True)
class HalKaydi:
    tarih: date
    mal_adi: str
    birim: str | None  # kg | l | adet; tanınmayan birim için None
    ortalama: Decimal


def kayit_coz(k: dict) -> HalKaydi | None:
    try:
        tarih = datetime.fromisoformat(str(k["TARIH"])).date()
        ort = Decimal(str(k["ORTALAMA_UCRET"]))
    except (KeyError, ValueError, ArithmeticError):
        return None
    if ort <= 0:
        return None
    birim = _BIRIMLER.get(str(k.get("BIRIM", "")).strip().lower())
    return HalKaydi(tarih, ad_normalle(str(k.get("MAL_ADI", ""))), birim, ort)


def kayitlari_cek(
    istemci: NazikIstemci,
    adlar: set[str],
    baslangic: date,
    kaynak_kimligi: str = GUNCEL_KAYNAK,
    api: str = VARSAYILAN_API,
    sayfa: int = 1000,
) -> list[HalKaydi]:
    """İzlenen adların `baslangic`tan bu yana kayıtlarını döndürür.
    Yeni kayıtlardan eskiye doğru okur, başlangıçtan eskiye inince durur."""
    istenen = {ad_normalle(a) for a in adlar}
    sonuc: list[HalKaydi] = []
    ofset = 0
    while True:
        yanit = istemci.get(
            api,
            params={"resource_id": kaynak_kimligi, "limit": sayfa, "offset": ofset, "sort": "TARIH desc"},
        ).json()
        if not yanit.get("success"):
            raise RuntimeError(f"portal hata döndü: {yanit.get('error')}")
        kayitlar = yanit["result"]["records"]
        eskiye_indi = False
        for ham in kayitlar:
            k = kayit_coz(ham)
            if k is None:
                continue
            if k.tarih < baslangic:
                eskiye_indi = True
                continue
            if k.mal_adi in istenen:
                sonuc.append(k)
        if eskiye_indi or len(kayitlar) < sayfa:
            return sonuc
        ofset += sayfa
