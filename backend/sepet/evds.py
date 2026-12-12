"""TCMB EVDS web servisi istemcisi.

EVDS verisi kaynak gösterilerek kullanılabilir (EVDS kullanım koşulları).
API anahtarı EVDS'ye üye olup profil sayfasından alınır ve istek başlığında
`key` adıyla gönderilir. İstek biçimi EVDS 2 kılavuzuna ve EVDS 3'ü kullanan
açık kaynak istemcilere dayanır; ilk canlı çalıştırmada doğrulanmalıdır.
"""

import re

import httpx

from .endeks import Ay


def seri_url(base_url: str, kod: str, baslangic: Ay, bitis: Ay) -> str:
    # EVDS tarihleri gg-aa-yyyy ister. Aylık seride gün 01 verilir.
    bas = f"01-{baslangic[1]:02d}-{baslangic[0]}"
    son = f"01-{bitis[1]:02d}-{bitis[0]}"
    return f"{base_url.rstrip('/')}/series={kod}&startDate={bas}&endDate={son}&type=json"


def _ay_coz(tarih: str) -> Ay:
    """EVDS aylık tarihleri '2026-1' ya da '01-2026' biçiminde gelebilir."""
    if m := re.fullmatch(r"(\d{4})-(\d{1,2})", tarih):
        return int(m[1]), int(m[2])
    if m := re.fullmatch(r"(\d{1,2})-(\d{4})", tarih):
        return int(m[2]), int(m[1])
    if m := re.fullmatch(r"\d{1,2}-(\d{1,2})-(\d{4})", tarih):
        return int(m[2]), int(m[1])
    raise ValueError(f"tanınmayan EVDS tarihi: {tarih!r}")


def yanit_coz(json_veri: dict, kod: str) -> dict[Ay, float]:
    """EVDS sütun adında noktalar alt çizgi olur: TP.ABC.X -> TP_ABC_X. Boş değerler atlanır."""
    sutun = kod.replace(".", "_")
    sonuc = {}
    for kayit in json_veri.get("items", []):
        deger = kayit.get(sutun)
        if deger in (None, "", "null"):
            continue
        sonuc[_ay_coz(kayit["Tarih"])] = float(deger)
    return sonuc


def seri_cek(base_url: str, api_key: str, kod: str, baslangic: Ay, bitis: Ay, istemci: httpx.Client | None = None) -> dict[Ay, float]:
    istemci = istemci or httpx.Client(timeout=30)
    yanit = istemci.get(seri_url(base_url, kod, baslangic, bitis), headers={"key": api_key})
    yanit.raise_for_status()
    veri = yanit_coz(yanit.json(), kod)
    if not veri:
        raise ValueError(f"EVDS '{kod}' için veri döndürmedi; seri kodunu ve tarih aralığını kontrol et")
    return veri
