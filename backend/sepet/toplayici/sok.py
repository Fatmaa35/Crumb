"""ŞOK ürün sayfasından fiyat okuma.

Yalnızca kullanıcının izleme listesine eklediği ürün sayfaları okunur;
kategori ya da arama sayfası taranmaz (/arama zaten robots.txt'de kapalı).
Fiyat bulunamazsa ya da sayfada birden çok farklı fiyat varsa (eski fiyat +
kampanya fiyatı gibi) tahmin yürütülmez, o gün o ürün için kayıt yazılmaz.
"""

import json
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

SOK_HOST = "www.sokmarket.com.tr"
_URUN_YOLU = re.compile(r"^/[a-z0-9-]+-p-\d+$")


def urun_yolu(adres: str) -> str:
    """Tam adresi ya da yolu doğrular ve '/...-p-123' biçiminde döndürür."""
    p = urlsplit(adres if "://" in adres else "https://" + SOK_HOST + adres)
    if p.scheme != "https" or p.netloc != SOK_HOST:
        raise ValueError(f"ŞOK ürün adresi {SOK_HOST} üzerinde olmalı: {adres}")
    if p.query or p.fragment or not _URUN_YOLU.match(p.path):
        raise ValueError(f"ürün sayfası adresi değil (…-p-123 biçiminde olmalı): {adres}")
    return p.path


def tam_adres(yol: str) -> str:
    return f"https://{SOK_HOST}{yol}"


@dataclass(frozen=True)
class Okuma:
    fiyat: Decimal | None
    yontem: str  # json-ld | itemprop | metin | belirsiz | bulunamadi


def tl_coz(metin: str) -> Decimal:
    """'1.234,50' ya da '65,00' ya da '65.00' → Decimal."""
    t = metin.strip().replace("₺", "").replace("TL", "").strip()
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        d = Decimal(t)
    except InvalidOperation as e:
        raise ValueError(f"fiyat okunamadı: {metin!r}") from e
    if d <= 0:
        raise ValueError(f"fiyat pozitif olmalı: {metin!r}")
    return d


def _json_ld_fiyati(html: str) -> Decimal | None:
    for blok in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            veri = json.loads(blok)
        except json.JSONDecodeError:
            continue
        for oge in veri if isinstance(veri, list) else [veri]:
            if not isinstance(oge, dict) or oge.get("@type") != "Product":
                continue
            teklif = oge.get("offers")
            if isinstance(teklif, list):
                teklif = teklif[0] if teklif else None
            if isinstance(teklif, dict) and teklif.get("price") is not None:
                if teklif.get("priceCurrency", "TRY") != "TRY":
                    continue
                return tl_coz(str(teklif["price"]))
    return None


# "65,00 ₺" ve sitenin kullandığı "65<span>,00</span>₺" biçimi
_ETIK = r"\s*(?:<[^>]*>\s*)*"
_FIYAT_METNI = re.compile(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})*)" + _ETIK + r"(,\d{2})" + _ETIK + "₺")


def fiyat_oku(html: str) -> Okuma:
    f = _json_ld_fiyati(html)
    if f is not None:
        return Okuma(f, "json-ld")
    m = re.search(r'itemprop=["\']price["\'][^>]*content=["\']([\d.,]+)["\']', html)
    if m:
        return Okuma(tl_coz(m.group(1)), "itemprop")
    # Son çare: sayfa metnindeki "65,00 ₺" kalıpları. Tek bir farklı değer varsa kabul edilir.
    govde = re.sub(r"<(script|style)\b.*?</\1>", "", html, flags=re.S | re.I)
    bulunan = {tl_coz(tam + kurus) for tam, kurus in _FIYAT_METNI.findall(govde)}
    if len(bulunan) == 1:
        return Okuma(bulunan.pop(), "metin")
    return Okuma(None, "belirsiz" if bulunan else "bulunamadi")
