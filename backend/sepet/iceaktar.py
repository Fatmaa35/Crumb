"""CSV dosyalarını okur. Biçimler data/ornek/ altındaki dosyalarla belgelenmiştir."""

import csv
from collections import defaultdict
from datetime import date
from pathlib import Path

from .endeks import Ay
from .servis import SatirGirdi

FIS_SUTUNLARI = ["tarih", "zincir", "sube", "urun", "birim", "kategori", "adet", "paket_miktari", "tutar"]


def _sayi(metin: str) -> float:
    """'1.234,50' ve '1234.50' biçimlerini kabul eder."""
    metin = metin.strip()
    if "," in metin:
        metin = metin.replace(".", "").replace(",", ".")
    return float(metin)


def fis_csv_oku(yol: Path) -> dict[tuple[date, str, str], list[SatirGirdi]]:
    """Her satır bir fiş satırıdır. Aynı (tarih, zincir, şube) satırları tek fiş olur."""
    fisler: dict[tuple[date, str, str], list[SatirGirdi]] = defaultdict(list)
    with open(yol, newline="", encoding="utf-8") as f:
        okuyucu = csv.DictReader(f)
        eksik = set(FIS_SUTUNLARI) - set(okuyucu.fieldnames or [])
        if eksik:
            raise ValueError(f"CSV'de eksik sütunlar: {sorted(eksik)}")
        for no, r in enumerate(okuyucu, start=2):
            try:
                anahtar = (date.fromisoformat(r["tarih"].strip()), r["zincir"].strip(), r["sube"].strip())
                fisler[anahtar].append(
                    SatirGirdi(
                        urun=r["urun"].strip(),
                        birim=r["birim"].strip(),
                        kategori=r["kategori"].strip() or None,
                        adet=_sayi(r["adet"]),
                        paket_miktari=_sayi(r["paket_miktari"]),
                        tutar=_sayi(r["tutar"]),
                    )
                )
            except (ValueError, KeyError) as e:
                raise ValueError(f"{yol.name} satır {no}: {e}") from e
    return dict(fisler)


def resmi_csv_oku(yol: Path) -> dict[Ay, float]:
    """Sütunlar: ay (YYYY-MM), deger."""
    with open(yol, newline="", encoding="utf-8") as f:
        sonuc = {}
        for r in csv.DictReader(f):
            yil, ay = r["ay"].strip().split("-")
            sonuc[(int(yil), int(ay))] = _sayi(r["deger"])
        return sonuc
