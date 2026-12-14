"""CSV dosyalarını okur. Biçimler data/ornek/ ve data/sablon/ altındaki dosyalarla belgelenmiştir.

Fiş CSV'si Excel ya da Google E-Tablolar'dan kaydedilmiş olabilir. Bu yüzden:
- ayırıcı virgül, noktalı virgül ya da sekme olabilir (ilk satırdan anlaşılır),
- kodlama UTF-8 (BOM'lu ya da BOM'suz) ya da Windows Türkçe (cp1254) olabilir,
- tarih 2026-01-05, 05.01.2026 ya da 05/01/2026 biçiminde olabilir,
- sayılar 1.234,50 ya da 1234.50 biçiminde olabilir,
- sütun adları Türkçe harflerle (Ürün, Şube, Paket Miktarı) yazılmış olabilir.
"""

import csv
import io
import statistics
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

from .endeks import Ay, birim_fiyat
from .modeller import BIRIMLER
from .servis import SatirGirdi

FIS_SUTUNLARI = ["tarih", "zincir", "sube", "urun", "birim", "kategori", "adet", "paket_miktari", "tutar"]

_HARF = str.maketrans("ıüşçğö", "iuscgo")
_BIRIM_ESLER = {"kg": "kg", "kilo": "kg", "kilogram": "kg", "l": "l", "lt": "l", "litre": "l",
                "adet": "adet", "ad": "adet", "ad.": "adet"}
_TARIH_BICIMLERI = ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y")


def _sayi(metin: str) -> float:
    """'1.234,50' ve '1234.50' biçimlerini kabul eder."""
    metin = metin.strip().replace(" ", "")
    if "," in metin:
        metin = metin.replace(".", "").replace(",", ".")
    return float(metin)


def _tarih(metin: str) -> date:
    metin = metin.strip()
    for bicim in _TARIH_BICIMLERI:
        try:
            return datetime.strptime(metin, bicim).date()
        except ValueError:
            continue
    raise ValueError(f"tarih anlaşılmadı: '{metin}' (2026-01-05 ya da 05.01.2026 yaz)")


def _birim(metin: str) -> str:
    b = _BIRIM_ESLER.get(metin.strip().lower())
    if b is None:
        raise ValueError(f"birim anlaşılmadı: '{metin}' ({', '.join(BIRIMLER)} olmalı)")
    return b


def sutun_adi(ad: str) -> str:
    """'Paket Miktarı' → 'paket_miktari', 'Ürün' → 'urun', 'ŞUBE' → 'sube'."""
    ad = ad.strip().lstrip("﻿").replace("İ", "i").replace("I", "ı").lower()
    return ad.translate(_HARF).replace(" ", "_")


def _metni_oku(yol: Path) -> str:
    return metni_coz(yol.read_bytes())


def metni_coz(ham: bytes) -> str:
    """UTF-8 (BOM'lu ya da BOM'suz) ya da Windows Türkçe kodlamasını çözer."""
    try:
        return ham.decode("utf-8-sig")
    except UnicodeDecodeError:
        return ham.decode("cp1254")  # Türkçe Windows'ta Excel'in eski "CSV" çıktısı


def _okuyucu(metin: str) -> csv.DictReader:
    ilk_satir = metin.split("\n", 1)[0]
    ayirici = max([",", ";", "\t"], key=ilk_satir.count)
    okuyucu = csv.DictReader(io.StringIO(metin, newline=""), delimiter=ayirici)
    okuyucu.fieldnames = [sutun_adi(a) for a in (okuyucu.fieldnames or [])]
    return okuyucu


def fis_csv_oku(yol: Path) -> dict[tuple[date, str, str], list[SatirGirdi]]:
    """Her satır bir fiş satırıdır. Aynı (tarih, zincir, şube) satırları tek fiş olur.
    Tamamen boş satırlar atlanır (Excel dosya sonuna boş satır bırakabilir)."""
    return fis_csv_metinden(_metni_oku(yol), yol.name)


def fis_csv_metinden(metin: str, ad: str = "dosya") -> dict[tuple[date, str, str], list[SatirGirdi]]:
    """fis_csv_oku'nun metin alan hali; panelden yüklenen dosya için."""
    fisler: dict[tuple[date, str, str], list[SatirGirdi]] = defaultdict(list)
    okuyucu = _okuyucu(metin)
    eksik = set(FIS_SUTUNLARI) - set(okuyucu.fieldnames or [])
    if eksik:
        raise ValueError(f"CSV'de eksik sütunlar: {sorted(eksik)}. Şablon: data/sablon/fis_sablonu.csv")
    for no, ham in enumerate(okuyucu, start=2):
        r = {k: (v or "") for k, v in ham.items() if k is not None}
        if not any(v.strip() for v in r.values()):
            continue
        try:
            if not r["urun"].strip():
                raise ValueError("ürün adı boş")
            satir = SatirGirdi(
                urun=r["urun"].strip(),
                birim=_birim(r["birim"]),
                kategori=r["kategori"].strip() or None,
                adet=_sayi(r["adet"]),
                paket_miktari=_sayi(r["paket_miktari"]),
                tutar=_sayi(r["tutar"]),
            )
            if satir.adet <= 0 or satir.paket_miktari <= 0:
                raise ValueError("adet ve paket_miktari sıfırdan büyük olmalı")
            if satir.tutar < 0:
                raise ValueError("tutar eksi olamaz (indirimi satırın tutarından düş)")
            anahtar = (_tarih(r["tarih"]), r["zincir"].strip(), r["sube"].strip())
            fisler[anahtar].append(satir)
        except (ValueError, KeyError) as e:
            raise ValueError(f"{ad} satır {no}: {e}") from e
    if not fisler:
        raise ValueError(f"{ad} içinde fiş satırı yok")
    return dict(fisler)


def fis_denetle(fisler: dict[tuple[date, str, str], list[SatirGirdi]], kat: float = 4.0) -> list[str]:
    """Yüklemeden önce olası yazım hatalarını bulur. Hata değil uyarıdır; karar kullanıcının.

    - Aynı ürün dosyada farklı birimlerle yazılmışsa.
    - Bir satırın birim fiyatı, aynı ürünün dosyadaki medyanının `kat` katından fazla
      ya da `kat`ta birinden az ise. En sık neden: 500 g için paket_miktari'na 0.5 yerine 500 yazmak.
    """
    uyarilar = []
    birimler: dict[str, set[str]] = defaultdict(set)
    fiyatlar: dict[str, list[tuple[date, float, str]]] = defaultdict(list)
    for (tarih, _zincir, _sube), satirlar in fisler.items():
        for s in satirlar:
            birimler[s.urun].add(s.birim)
            if s.tutar > 0:
                fiyatlar[s.urun].append((tarih, birim_fiyat(s.tutar, s.adet, s.paket_miktari), s.birim))
    for urun, b in sorted(birimler.items()):
        if len(b) > 1:
            uyarilar.append(f"'{urun}' farklı birimlerle yazılmış: {', '.join(sorted(b))}")
    for urun, liste in sorted(fiyatlar.items()):
        if len(liste) < 3:
            continue
        medyan = statistics.median(f for _, f, _ in liste)
        for tarih, f, birim in sorted(liste):
            if f > medyan * kat or f < medyan / kat:
                uyarilar.append(
                    f"'{urun}' {tarih}: birim fiyat {f:.2f} TL/{birim}, bu ürünün medyanı {medyan:.2f}. "
                    "adet ve paket_miktari doğru mu?"
                )
    return uyarilar


def sablon_yaz(yol: Path) -> None:
    """Boş fiş şablonu: noktalı virgülle ayrılmış, UTF-8 BOM'lu (Türkçe Excel doğrudan açar)."""
    if yol.exists():
        raise ValueError(f"{yol} zaten var; üzerine yazılmadı")
    yol.write_text(";".join(FIS_SUTUNLARI) + "\n", encoding="utf-8-sig")


def _tr_sayi(x: float) -> str:
    """79.9 → '79,9'; 0.5 → '0,5'. Türkçe Excel'in doğrudan sayı olarak okuduğu biçim."""
    metin = f"{x:.3f}".rstrip("0").rstrip(".")
    return metin.replace(".", ",")


def fis_csv_satirlari(tarih: date, zincir: str | None, sube: str, satirlar: list[SatirGirdi]) -> list[str]:
    """Bir fişi şablon biçiminde CSV satırlarına çevirir (başlıksız, noktalı virgüllü)."""
    def hucre(metin: str) -> str:
        metin = metin.replace("\n", " ").strip()
        return f'"{metin.replace(chr(34), chr(34) * 2)}"' if any(c in metin for c in ';"') else metin

    return [
        ";".join([
            f"{tarih:%d.%m.%Y}", hucre(zincir or ""), hucre(sube or ""), hucre(sat.urun), sat.birim,
            hucre(sat.kategori or ""), _tr_sayi(sat.adet), _tr_sayi(sat.paket_miktari), f"{sat.tutar:.2f}".replace(".", ","),
        ])
        for sat in satirlar
    ]


def fis_csv_metni(tarih: date, zincir: str | None, sube: str, satirlar: list[SatirGirdi]) -> str:
    """Başlıklı, tek fişlik şablon CSV'si. `fis-yukle` ve Excel doğrudan okur."""
    return "\n".join([";".join(FIS_SUTUNLARI), *fis_csv_satirlari(tarih, zincir, sube, satirlar)]) + "\n"


def fis_csv_ekle(yol: Path, tarih: date, zincir: str | None, sube: str, satirlar: list[SatirGirdi]) -> None:
    """Fişi şablon dosyasının sonuna ekler; dosya yoksa başlıkla oluşturur.
    Var olan dosyanın ayırıcısı virgülse yeni satırlar da virgülle yazılmaz; karışmaması için hata verilir."""
    if not yol.exists():
        yol.write_text(fis_csv_metni(tarih, zincir, sube, satirlar), encoding="utf-8-sig")
        return
    try:
        metin = yol.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError(f"{yol.name} Windows Türkçe kodlamasıyla kaydedilmiş; karışmaması için yeni bir dosya adı ver.")
    ilk = metin.split("\n", 1)[0]
    if ilk.count(";") < ilk.count(","):
        raise ValueError(f"{yol.name} virgülle ayrılmış; fiş noktalı virgülle eklenemez. Yeni bir dosya adı ver.")
    ek = "\n".join(fis_csv_satirlari(tarih, zincir, sube, satirlar)) + "\n"
    with open(yol, "a", encoding="utf-8") as f:
        f.write(("" if metin.endswith("\n") else "\n") + ek)


def resmi_csv_oku(yol: Path) -> dict[Ay, float]:
    """Sütunlar: ay (YYYY-MM), deger."""
    with open(yol, newline="", encoding="utf-8") as f:
        sonuc = {}
        for r in csv.DictReader(f):
            yil, ay = r["ay"].strip().split("-")
            sonuc[(int(yil), int(ay))] = _sayi(r["deger"])
        return sonuc
