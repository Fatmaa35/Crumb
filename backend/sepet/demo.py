"""Açık fiş veri setini bu projenin fiş CSV biçimine çevirir.

Kaynak: Emilia Viaene, "(Un)designing a Grocery Prediction Algorithm",
Zenodo, doi:10.5281/zenodo.20846790, CC BY 4.0. Belçika ve Hollanda'da yaşayan
beş hanenin Kasım 2021 - Şubat 2022 arasındaki market fişleri, satır satır.

Çeviride yapılanlar (lisansın istediği "değişiklikleri belirt" kuralı için):
- Yalnız seçilen hanenin satırları alınır.
- Gıda dışı satırlar (temizlik, bakım, diğer) ve alkollü içecekler çıkarılır,
  çünkü karşılaştırılan resmî seri "gıda ve alkolsüz içecekler"dir.
- Paket miktarı ürün adından okunur ("250g" -> 0.25 kg). Okunamazsa ürün
  adet olarak sayılır.
- Mağaza adı zincir olarak yazılır, şube boş kalır. Fiyatlar euro'dur.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

from .iceaktar import FIS_SUTUNLARI

KAYNAK_ATIF = (
    "Viaene, E. (2026). (Un)designing a Grocery Prediction Algorithm [Data set]. "
    "Zenodo. doi:10.5281/zenodo.20846790. Lisans: CC BY 4.0."
)

GIDA_DISI_KATEGORILER = {"household", "non-food", "care & hygiene", "care & hyygiene"}
ALKOLLU_TURLER = {"beer", "cider", "wine", "alcoholic drinks", "coffee filters"}

_BIRIM_CARPANI = {"kg": ("kg", 1.0), "g": ("kg", 0.001), "gr": ("kg", 0.001),
                  "l": ("l", 1.0), "lt": ("l", 1.0), "cl": ("l", 0.01), "ml": ("l", 0.001)}
_SAYI = r"\d+(?:[.,]\d+)?"
_PAKET = re.compile(
    rf"(?<![\w.,])(?:(\d+)\s*[x×]\s*)?({_SAYI})\s*(kg|gr|g|ml|cl|lt|l)\b", re.IGNORECASE
)


def paket_coz(ad: str) -> tuple[str, float]:
    """Ürün adından birim ve paket miktarı çıkarır.

    "BONI tomatensoep 950ml" -> ("l", 0.95); "6x33cl" -> ("l", 1.98).
    Ad bir miktar içermiyorsa ("adet", 1.0) döner. Birden çok eşleşme varsa
    sonuncusu alınır, çünkü fişlerde miktar genellikle adın sonundadır.
    """
    eslesmeler = list(_PAKET.finditer(ad))
    if not eslesmeler:
        return "adet", 1.0
    m = eslesmeler[-1]
    carpan = int(m.group(1)) if m.group(1) else 1
    miktar = float(m.group(2).replace(",", "."))
    birim, oran = _BIRIM_CARPANI[m.group(3).lower()]
    sonuc = carpan * miktar * oran
    if sonuc <= 0:
        return "adet", 1.0
    return birim, round(sonuc, 4)


def _sayi(metin: str) -> float:
    return float(metin.strip().replace(",", "."))


def viaene_satirlari(yol: Path, hane: int) -> list[dict[str, str]]:
    """Kaynak CSV'yi (noktalı virgülle ayrılmış) okuyup proje biçiminde satırlar döndürür."""
    satirlar: list[dict[str, str]] = []
    with open(yol, newline="", encoding="utf-8-sig") as f:
        okuyucu = csv.DictReader(f, delimiter=";")
        gerekli = {"household_ID", "item_id", "amount", "price_total", "date", "store_name", "category", "item_type"}
        eksik = gerekli - set(okuyucu.fieldnames or [])
        if eksik:
            raise ValueError(f"Kaynak dosyada eksik sütunlar: {sorted(eksik)}")
        for no, r in enumerate(okuyucu, start=2):
            if r["household_ID"].strip() != str(hane):
                continue
            kategori = r["category"].strip().lower()
            if kategori in GIDA_DISI_KATEGORILER or r["item_type"].strip().lower() in ALKOLLU_TURLER:
                continue
            ad = " ".join(r["item_id"].split())
            try:
                adet = _sayi(r["amount"])
                tutar = _sayi(r["price_total"])
            except ValueError as e:
                raise ValueError(f"{yol.name} satır {no}: {e}") from e
            if adet <= 0 or tutar <= 0:
                continue
            birim, paket = paket_coz(ad)
            satirlar.append({
                "tarih": r["date"].strip(),
                "zincir": r["store_name"].strip(),
                "sube": "",
                "urun": ad,
                "birim": birim,
                "kategori": kategori,
                "adet": f"{adet:g}",
                "paket_miktari": f"{paket:g}",
                "tutar": f"{tutar:.2f}",
            })
    if not satirlar:
        raise ValueError(f"{hane} numaralı hane için satır bulunamadı")
    return satirlar


def fis_csv_yaz(satirlar: list[dict[str, str]], cikti: Path) -> None:
    cikti.parent.mkdir(parents=True, exist_ok=True)
    with open(cikti, "w", newline="", encoding="utf-8") as f:
        yazici = csv.DictWriter(f, fieldnames=FIS_SUTUNLARI)
        yazici.writeheader()
        yazici.writerows(sorted(satirlar, key=lambda r: (r["tarih"], r["zincir"], r["urun"])))
