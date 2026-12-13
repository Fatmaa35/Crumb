"""Fiş okumanın doğruluğunu yapay fişlerle ölçer.

Kullanım (backend klasöründen):
    python -m olcum.olc --adet 30 --motor rapidocr tesseract

Her fiş için okunan satırlar doğru satırlarla sırayla eşleştirilir ve şunlar sayılır:
- fiyat: tutarı kuruşu kuruşuna doğru okunan ürün satırı oranı (en önemli ölçü),
- satır: bulunan ürün satırı / gerçek ürün satırı, fazladan uydurulan satır,
- ad: ürün adının karakter doğruluğu (Türkçe harfler dahil) ve harf katlanmış hali (İ=I, Ğ=G),
- miktar: adet, birim ve paket içeriği üçü birden doğru olan satır oranı,
- toplam: satır toplamının fişteki TOPLAM ile tuttuğu fiş oranı ve bu durumda fiyatların gerçekten doğru olma oranı,
- süre: fotoğraf başına saniye.
"""

import argparse
import difflib
import json
import statistics
import sys
from pathlib import Path

from sepet.fis_okuma.ayristir import _sade
from sepet.fis_okuma.okuyucu import fis_oku

from .sentetik_fis import ZORLUK, uret


def _karakter_dogrulugu(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, a, b).ratio()


def fis_puanla(okunan, dogru: dict) -> dict:
    gercek = dogru["satirlar"]
    bulunan = okunan.fis.satirlar
    # sıra korunarak eşleştir: ad benzerliği en yüksek olanı al
    eslesme = []
    j = 0
    for g in gercek:
        en_iyi, en_iyi_k = None, 0.0
        for k in range(j, min(j + 3, len(bulunan))):
            o = _karakter_dogrulugu(_sade(g["urun"]), _sade(bulunan[k].urun))
            if o > en_iyi_k:
                en_iyi, en_iyi_k = k, o
        if en_iyi is not None and en_iyi_k >= 0.5:
            eslesme.append((g, bulunan[en_iyi]))
            j = en_iyi + 1
        else:
            eslesme.append((g, None))
    eslesen = [(g, b) for g, b in eslesme if b is not None]
    fiyat_dogru = sum(abs(g["tutar"] - b.tutar) < 0.005 for g, b in eslesen)
    miktar_dogru = sum(
        g["birim"] == b.birim and abs(g["adet"] - b.adet) < 1e-6 and abs(g["paket_miktari"] - b.paket_miktari) < 1e-3
        for g, b in eslesen
    )
    return {
        "gercek": len(gercek),
        "bulunan": len(eslesen),
        "fazla": len(bulunan) - len(eslesen),
        "fiyat_dogru": fiyat_dogru,
        "miktar_dogru": miktar_dogru,
        "ad_tam": [_karakter_dogrulugu(g["urun"], b.urun) for g, b in eslesen],
        "ad_katlanmis": [_karakter_dogrulugu(_sade(g["urun"]), _sade(b.urun)) for g, b in eslesen],
        "tarih_dogru": str(okunan.fis.tarih) == dogru["tarih"],
        "toplam_tutuyor": bool(okunan.fis.toplam_tutuyor),
        "hepsi_dogru": fiyat_dogru == len(gercek) and len(bulunan) == len(gercek),
        "sure": okunan.sure_sn,
    }


def ozet(puanlar: list[dict]) -> dict:
    n_satir = sum(p["gercek"] for p in puanlar)
    tutan = [p for p in puanlar if p["toplam_tutuyor"]]
    return {
        "fis": len(puanlar),
        "satir": n_satir,
        "fiyat_dogru_%": round(100 * sum(p["fiyat_dogru"] for p in puanlar) / n_satir, 1),
        "satir_bulundu_%": round(100 * sum(p["bulunan"] for p in puanlar) / n_satir, 1),
        "fazla_satir": sum(p["fazla"] for p in puanlar),
        "miktar_dogru_%": round(100 * sum(p["miktar_dogru"] for p in puanlar) / n_satir, 1),
        "ad_karakter_%": round(100 * statistics.mean(x for p in puanlar for x in p["ad_tam"] or [0]), 1),
        "ad_harf_katlanmis_%": round(100 * statistics.mean(x for p in puanlar for x in p["ad_katlanmis"] or [0]), 1),
        "tarih_dogru_%": round(100 * sum(p["tarih_dogru"] for p in puanlar) / len(puanlar), 1),
        "toplam_tutan_fis_%": round(100 * len(tutan) / len(puanlar), 1),
        "tutan_fiste_hepsi_dogru_%": round(100 * sum(p["hepsi_dogru"] for p in tutan) / len(tutan), 1) if tutan else None,
        "hepsi_dogru_fis_%": round(100 * sum(p["hepsi_dogru"] for p in puanlar) / len(puanlar), 1),
        "sn_fis_medyan": round(statistics.median(p["sure"] for p in puanlar), 2),
    }


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--adet", type=int, default=30, help="her zorluk için fiş sayısı")
    ap.add_argument("--motor", nargs="+", default=["rapidocr"])
    ap.add_argument("--klasor", type=Path, default=Path("olcum/cikti"))
    ap.add_argument("--zorluk", nargs="+", default=list(ZORLUK))
    ap.add_argument("--tohum", type=int, default=0)
    args = ap.parse_args(argv)
    sonuc = {}
    for zorluk in args.zorluk:
        fisler = uret(args.klasor, args.adet, zorluk, args.tohum)
        for m in args.motor:
            puanlar = []
            for yol, dogru in fisler:
                okunan = fis_oku(yol.read_bytes(), m)
                d = json.loads(yol.with_suffix(".json").read_text())
                puanlar.append(fis_puanla(okunan, d))
            sonuc[f"{zorluk}/{m}"] = ozet(puanlar)
            print(zorluk, m, json.dumps(sonuc[f"{zorluk}/{m}"], ensure_ascii=False), file=sys.stderr)
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
