"""Fiş okumanın doğruluğunu gerçek fiş fotoğraflarıyla ölçer.

Kullanım (backend klasöründen):
    python -m olcum.gercek                 # tests/veri/gercek_fisler içindeki fotoğraflar
    python -m olcum.gercek --bozuk         # ayrıca telefonla çekilmiş gibi bozulmuş kopyalar
    python -m olcum.gercek --ham           # OCR'ın okuduğu satırları da yazdır

Beklenen değerler tests/veri/gercek_fisler/beklenen.json dosyasındadır. Her fiş için sayılanlar:
- fiyat: tutarı fiş satırından kuruşu kuruşuna doğru okunan ürün (TOPLAM'dan hesaplananlar sayılmaz),
- ad: ürün adının okunabilen kısmı adın içinde birebir geçiyor mu (Türkçe harfler katlanarak, boşluksuz),
- benzerlik: ad karakter benzerliği ortalaması,
- miktar: tartılan ya da adetli üründe kilo/adet doğru mu,
- fazla: fişte olmayan, uydurulmuş ürün satırı,
- tarih, zincir, TOPLAM.

Bozulmuş kopyalar fotoğrafı döndürür, perspektif verir, koyu bir zemine koyar, küçültür, gölge ve
JPEG kaybı ekler. Bunlar gerçek telefon çekimine yakınlık içindir, gerçek fotoğrafın yerini tutmaz.
"""

import argparse
import difflib
import json
from datetime import date
from pathlib import Path

import cv2
import numpy as np

from sepet.fis_okuma.ayristir import _sade
from sepet.fis_okuma.okuyucu import fis_oku

KLASOR = Path(__file__).resolve().parents[1] / "tests" / "veri" / "gercek_fisler"


def _katla(metin: str) -> str:
    return "".join(c for c in _sade(metin) if c.isalnum())


def kismi_benzerlik(beklenen: str, okunan: str) -> float:
    """Beklenen adın okunan ad içindeki en iyi eşleşen parçaya benzerliği (önekler bulanık olabilir)."""
    b, o = _katla(beklenen), _katla(okunan)
    if not b or not o:
        return 0.0
    if b in o:
        return 1.0
    en_iyi = 0.0
    for i in range(max(len(o) - len(b), 0) + 1):
        en_iyi = max(en_iyi, difflib.SequenceMatcher(None, b, o[i:i + len(b)]).ratio())
    return en_iyi


def esle(beklenen: list[dict], okunan: list) -> list[tuple[dict, object | None]]:
    """Sıra korunarak en iyi eşleştirme (dinamik programlama): ad benzerliği ve tutar uyumu birlikte."""
    def puan(b, o) -> float:
        p = kismi_benzerlik(b["ad"], o.urun) + (0.5 if abs(o.tutar - b["tutar"]) < 0.005 else 0)
        return p if p >= 0.6 else -1.0

    n, m = len(beklenen), len(okunan)
    tablo = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for k in range(m - 1, -1, -1):
            p = puan(beklenen[i], okunan[k])
            tablo[i][k] = max(tablo[i + 1][k], tablo[i][k + 1], p + tablo[i + 1][k + 1] if p > 0 else -1.0)
    sonuc, i, k = [], 0, 0
    while i < n:
        if k < m:
            p = puan(beklenen[i], okunan[k])
            if p > 0 and abs(tablo[i][k] - (p + tablo[i + 1][k + 1])) < 1e-9:
                sonuc.append((beklenen[i], okunan[k]))
                i, k = i + 1, k + 1
                continue
            if abs(tablo[i][k] - tablo[i][k + 1]) < 1e-9 and tablo[i][k] != tablo[i + 1][k]:
                k += 1
                continue
        sonuc.append((beklenen[i], None))
        i += 1
    return sonuc


def puanla(fis, beklenen: dict) -> dict:
    eslesme = esle(beklenen["satirlar"], fis.satirlar)
    eslesen = [(b, o) for b, o in eslesme if o is not None]
    hesaplanan = lambda o: any("hesaplandı" in u for u in o.uyarilar)  # noqa: E731
    miktarli = [(b, o) for b, o in eslesme if "miktar" in b]

    def miktar_dogru(b, o) -> bool:
        if o is None:
            return False
        if b["birim"] == "kg":
            return o.birim == "kg" and abs(o.paket_miktari - b["miktar"]) < 1e-3
        return abs(o.adet - b["miktar"]) < 1e-6

    tarih = date.fromisoformat(beklenen["tarih"]) if beklenen["tarih"] else None
    return {
        "urun": len(beklenen["satirlar"]),
        "bulunan": len(eslesen),
        "fazla": len(fis.satirlar) - len(eslesen),
        "fiyat": sum(abs(o.tutar - b["tutar"]) < 0.005 and not hesaplanan(o) for b, o in eslesen),
        "ad": sum(kismi_benzerlik(b["ad"], o.urun) == 1.0 for b, o in eslesen),
        "benzerlik": sum(kismi_benzerlik(b["ad"], o.urun) for b, o in eslesen) / len(beklenen["satirlar"]),
        "miktarli": len(miktarli),
        "miktar": sum(miktar_dogru(b, o) for b, o in miktarli),
        "tarih": fis.tarih == tarih,
        "zincir": fis.zincir == beklenen["zincir"],
        "toplam": fis.toplam == beklenen["toplam"],
        "eslesme": eslesme,
    }


# --- telefonla çekilmiş gibi bozma -------------------------------------------------------------

def _zemine_koy(bgr: np.ndarray, koseler: np.ndarray, boyut: tuple[int, int], tohum: int) -> np.ndarray:
    h, w = bgr.shape[:2]
    rng = np.random.default_rng(tohum)
    zemin = rng.integers(40, 110, size=(boyut[1] // 16 + 1, boyut[0] // 16 + 1, 3), dtype=np.uint8)
    zemin = cv2.resize(zemin, boyut, interpolation=cv2.INTER_CUBIC)
    kaynak = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    M = cv2.getPerspectiveTransform(kaynak, np.float32(koseler))
    fis = cv2.warpPerspective(bgr, M, boyut, flags=cv2.INTER_CUBIC)
    maske = cv2.warpPerspective(np.full((h, w), 255, np.uint8), M, boyut)
    return np.where(maske[..., None] > 0, fis, zemin)


def bozulmuslar(bgr: np.ndarray) -> dict[str, np.ndarray]:
    h, w = bgr.shape[:2]
    W, H = int(w * 1.6), int(h * 1.35)
    ox, oy = (W - w) / 2, (H - h) / 2

    def dondur(aci: float) -> np.ndarray:
        merkez = np.array([W / 2, H / 2])
        r = np.deg2rad(aci)
        R = np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])
        k = np.array([[ox, oy], [ox + w, oy], [ox + w, oy + h], [ox, oy + h]]) * 0.9 + merkez * 0.1
        return (k - merkez) @ R.T + merkez

    sonuc = {
        "zemin_don4": _zemine_koy(bgr, dondur(4), (W, H), 1),
        "zemin_don-8": _zemine_koy(bgr, dondur(-8), (W, H), 2),
        "perspektif": _zemine_koy(
            bgr, np.array([[ox + 0.08 * w, oy], [ox + 0.92 * w, oy + 0.03 * h], [ox + w, oy + h], [ox, oy + 0.97 * h]]),
            (W, H), 3),
    }
    kucuk = cv2.resize(bgr, None, fx=0.7, fy=0.7, interpolation=cv2.INTER_AREA)
    sonuc["kucuk"] = kucuk
    golge = np.linspace(0.45, 1.0, w)[None, :, None] * np.linspace(1.0, 0.8, h)[:, None, None]
    sonuc["golge"] = np.clip(bgr * golge, 0, 255).astype(np.uint8)
    _, jpg = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 30])
    sonuc["jpeg30"] = cv2.imdecode(jpg, cv2.IMREAD_COLOR)
    return sonuc


def _bayt(bgr: np.ndarray) -> bytes:
    return cv2.imencode(".png", bgr)[1].tobytes()


def ozet_satiri(ad: str, p: dict, sure: float) -> str:
    return (f"{ad:28} fiyat {p['fiyat']:2}/{p['urun']:<2} ad {p['ad']:2}/{p['urun']:<2} "
            f"benzerlik {p['benzerlik']:.2f}  miktar {p['miktar']}/{p['miktarli']}  fazla {p['fazla']}  "
            f"tarih {'+' if p['tarih'] else '-'} zincir {'+' if p['zincir'] else '-'} "
            f"TOPLAM {'+' if p['toplam'] else '-'}  {sure:.1f} sn")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--klasor", type=Path, default=KLASOR)
    ap.add_argument("--bozuk", action="store_true", help="bozulmuş kopyaları da ölç")
    ap.add_argument("--ham", action="store_true", help="OCR satırlarını ve eşleşmeleri yazdır")
    ap.add_argument("--motor", default="rapidocr")
    args = ap.parse_args(argv)

    beklenenler = json.loads((args.klasor / "beklenen.json").read_text(encoding="utf-8"))
    toplam = {"fiyat": 0, "ad": 0, "urun": 0, "miktar": 0, "miktarli": 0, "fazla": 0}
    for dosya, beklenen in beklenenler.items():
        if dosya.startswith("_"):
            continue
        veri = (args.klasor / dosya).read_bytes()
        denemeler = {dosya: veri}
        if args.bozuk:
            bgr = cv2.imdecode(np.frombuffer(veri, np.uint8), cv2.IMREAD_COLOR)
            denemeler |= {f"{dosya}:{ad}": _bayt(g) for ad, g in bozulmuslar(bgr).items()}
        for ad, v in denemeler.items():
            sonuc = fis_oku(v, args.motor)
            p = puanla(sonuc.fis, beklenen)
            print(ozet_satiri(ad, p, sonuc.sure_sn))
            for k in toplam:
                toplam[k] += p[k]
            if args.ham:
                for s in sonuc.ham_satirlar:
                    print("    |", s)
                for b, o in p["eslesme"]:
                    durum = "YOK" if o is None else f"{o.urun!r} {o.tutar:.2f} {o.birim} {o.adet}x{o.paket_miktari}"
                    print(f"    {b['ad']:24} {b['tutar']:6.2f} -> {durum}")
    print(f"\nTOPLAM: fiyat {toplam['fiyat']}/{toplam['urun']}  ad {toplam['ad']}/{toplam['urun']}  "
          f"miktar {toplam['miktar']}/{toplam['miktarli']}  fazla {toplam['fazla']}")


if __name__ == "__main__":
    main()
