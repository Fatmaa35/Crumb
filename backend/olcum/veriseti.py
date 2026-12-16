"""Fiş okumayı açık bir gerçek fiş veri setiyle ölçer: SCU-CENG Receipt-Dataset (MIT lisanslı,
Türkiye'de telefonla çekilmiş 1.068 fiş fotoğrafı ve her fişin firma, tarih, toplam ve ürün tutarları).

Veri seti depoya konmaz; ayrıca indirilir:
    git clone --depth 1 https://github.com/SCU-CENG/Receipt-Dataset ../receipt-dataset

Kullanım (backend klasöründen):
    python -m olcum.veriseti ../receipt-dataset                 # klasördeki bütün fotoğraflar
    python -m olcum.veriseti ../receipt-dataset --market --adet 150 --is 4

Fişler kimliğe göre ikiye ayrılır: kimliği 3'e tam bölünenler 'ayrık' kümedir. Geliştirme sırasında
yalnız 'gelistirme' kümesine bakılır; ayrık küme, yapılan iyileştirmelerin bu fişlere özel
kalmadığını göstermek içindir.

Sayılanlar:
- fiyat: veri setindeki ürün tutarı fişten kuruşu kuruşuna okunan ürün oranı (sıra korunarak eşlenir),
- fazla: veri setinde olmayan, uydurulmuş ürün satırı,
- toplam / tarih / zincir: fişteki TOPLAM, tarih ve market zinciri,
- tam doğru fiş: bütün ürün tutarları doğru, fazla satır yok ve TOPLAM doğru.

Veri setinin etiketleri de elle yazılmıştır ve yer yer hatalıdır; sonuçlar yaklaşık bir ölçüdür.
"""

import argparse
import json
import random
import re
import statistics
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

from sepet.fis_okuma.ayristir import _sade
from sepet.fis_okuma.okuyucu import fis_oku

from .gercek import kismi_benzerlik

_MARKET = re.compile(r"market|g[ıi]da|m[ıi]gros|b[ıi]m\b|b[ıi]m b|a101|yen[ıi] ma[gğ]aza|[şs]ok |carrefour|hakmar|"
                     r"tar[ıi]m kred|macro|bakkal|onur|f[ıi]le\b", re.IGNORECASE)
_ZINCIR = [("SOK MARKET", "ŞOK"), ("BIM", "BİM"), ("A101", "A101"), ("YENI MAGAZA", "A101"), ("MIGROS", "Migros"),
           ("CARREFOUR", "CarrefourSA"), ("MACROCENTER", "Macrocenter"), ("TARIM KREDI", "Tarım Kredi"),
           ("HAKMAR", "Hakmar"), ("METRO", "Metro"), ("FILE", "File")]


def _tutar(metin: str) -> float | None:
    try:
        return round(float(str(metin).replace(",", ".")), 2)
    except ValueError:
        return None


def beklenen_zincir(firma: str) -> str | None:
    sade = _sade(firma)
    for anahtar, ad in _ZINCIR:
        if re.search(rf"(?<![A-Z]){anahtar}", sade):
            return ad
    return None


def esle_tutar(beklenen: list[dict], okunan: list) -> list[tuple[dict, object | None]]:
    """Sıra korunarak en iyi eşleşme: tutar uyuşması ağır basar, ad benzerliği eşitliği bozar."""
    def puan(b, o) -> float:
        p = (1.0 if b["tutar"] is not None and abs(o.tutar - b["tutar"]) < 0.005 else 0.0)
        p += 0.5 * kismi_benzerlik(b["ad"], o.urun)
        return p if p >= 0.4 else -1.0

    n, m = len(beklenen), len(okunan)
    t = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for k in range(m - 1, -1, -1):
            p = puan(beklenen[i], okunan[k])
            t[i][k] = max(t[i + 1][k], t[i][k + 1], p + t[i + 1][k + 1] if p > 0 else -1.0)
    sonuc, i, k = [], 0, 0
    while i < n:
        if k < m:
            p = puan(beklenen[i], okunan[k])
            if p > 0 and abs(t[i][k] - (p + t[i + 1][k + 1])) < 1e-9:
                sonuc.append((beklenen[i], okunan[k]))
                i, k = i + 1, k + 1
                continue
            if abs(t[i][k] - t[i][k + 1]) < 1e-9 and t[i][k] != t[i + 1][k]:
                k += 1
                continue
        sonuc.append((beklenen[i], None))
        i += 1
    return sonuc


def _etiket(json_yolu: Path) -> dict:
    a = json.loads(json_yolu.read_text(encoding="utf-8"))
    try:
        g, ay, y = a.get("date", "").split("-")
        tarih = date(int(y), int(ay), int(g))
    except ValueError:
        tarih = None
    return {
        "firma": a.get("company", ""),
        "tarih": tarih,
        "toplam": _tutar(a.get("total_amount", "")),
        "satirlar": _indirimleri_birlestir(
            [{"ad": u.get("name", ""), "tutar": _tutar(u.get("amount", ""))} for u in a.get("item_list") or []]
        ),
    }


def _indirimleri_birlestir(satirlar: list[dict]) -> list[dict]:
    """Veri seti indirimleri ayrı, eksi tutarlı satır olarak yazıyor; Crumb ise indirimi bir önceki
    ürünün tutarından düşüyor. Karşılaştırma için etiketteki indirim de önceki ürüne katılır."""
    sonuc: list[dict] = []
    for s in satirlar:
        if s["tutar"] is not None and s["tutar"] < 0 and sonuc and sonuc[-1]["tutar"] is not None:
            sonuc[-1] = {**sonuc[-1], "tutar": round(sonuc[-1]["tutar"] + s["tutar"], 2)}
        else:
            sonuc.append(s)
    return sonuc


def bir_fis(arg: tuple[str, str, str]) -> dict:
    kimlik, resim, etiket_yolu = arg
    e = _etiket(Path(etiket_yolu))
    try:
        s = fis_oku(Path(resim).read_bytes())
    except Exception as hata:  # bozuk fotoğraf: ölçümü durdurmasın
        return {"kimlik": kimlik, "hata": str(hata)}
    fis = s.fis
    eslesme = esle_tutar(e["satirlar"], fis.satirlar)
    eslesen = [(b, o) for b, o in eslesme if o is not None]
    fiyat = sum(b["tutar"] is not None and abs(o.tutar - b["tutar"]) < 0.005 for b, o in eslesen)
    fazla = len(fis.satirlar) - len(eslesen)
    toplam = e["toplam"] is not None and fis.toplam is not None and abs(fis.toplam - e["toplam"]) < 0.005
    return {
        "kimlik": kimlik, "urun": len(e["satirlar"]), "fiyat": fiyat, "fazla": fazla, "toplam": toplam,
        "toplam_tutuyor": bool(fis.toplam_tutuyor),
        "tarih": e["tarih"] is not None and fis.tarih == e["tarih"],
        "zincir_beklenen": beklenen_zincir(e["firma"]), "zincir": fis.zincir,
        "tam": fiyat == len(e["satirlar"]) and fazla == 0 and toplam,
        "sure": s.sure_sn,
        "ayrinti": [(b["ad"], b["tutar"], None if o is None else (o.urun, o.tutar)) for b, o in eslesme],
        "ham": s.ham_satirlar,
    }


def ozet(sonuclar: list[dict]) -> dict:
    s = [x for x in sonuclar if "hata" not in x]
    if not s:
        return {}
    urun = sum(x["urun"] for x in s)
    zincirli = [x for x in s if x["zincir_beklenen"]]
    return {
        "fis": len(s),
        "fiyat_%": round(100 * sum(x["fiyat"] for x in s) / max(urun, 1), 1),
        "fazla_satir_fis_basina": round(sum(x["fazla"] for x in s) / len(s), 2),
        "toplam_%": round(100 * sum(x["toplam"] for x in s) / len(s), 1),
        "tarih_%": round(100 * sum(x["tarih"] for x in s) / len(s), 1),
        "zincir_%": round(100 * sum(x["zincir"] == x["zincir_beklenen"] for x in zincirli) / max(len(zincirli), 1), 1),
        "toplam_tutan_fis_%": round(100 * sum(x["toplam_tutuyor"] for x in s) / len(s), 1),
        "tam_dogru_fis_%": round(100 * sum(x["tam"] for x in s) / len(s), 1),
        "sn_medyan": round(statistics.median(x["sure"] for x in s), 2),
        "hata": len(sonuclar) - len(s),
    }


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("klasor", type=Path, help="SCU-CENG Receipt-Dataset klonu")
    ap.add_argument("--market", action="store_true", help="yalnız market fişleri (firma adına göre), en az 2 ürün")
    ap.add_argument("--adet", type=int, default=0, help="rastgele bu kadar fiş (0: hepsi)")
    ap.add_argument("--kume", choices=["gelistirme", "ayrik", "hepsi"], default="hepsi")
    ap.add_argument("--is", dest="is_sayisi", type=int, default=1, help="paralel süreç sayısı")
    ap.add_argument("--cikti", type=Path, help="fiş fiş sonuçların yazılacağı JSON")
    args = ap.parse_args(argv)

    etiketler = args.klasor / "Infromation Extraction Json"
    resimler = {p.stem: p for p in (args.klasor / "Original Image").iterdir() if p.is_file()}
    isler = []
    for kimlik, resim in sorted(resimler.items()):
        ej = etiketler / f"{kimlik}.json"
        if not ej.exists():
            continue
        if args.market:
            e = _etiket(ej)
            if len(e["satirlar"]) < 2 or not _MARKET.search(e["firma"]):
                continue
        ayrik = kimlik.isdigit() and int(kimlik) % 3 == 0
        if args.kume == "ayrik" and not ayrik or args.kume == "gelistirme" and ayrik:
            continue
        isler.append((kimlik, str(resim), str(ej)))
    if args.adet and args.adet < len(isler):
        isler = sorted(random.Random(0).sample(isler, args.adet))

    with ProcessPoolExecutor(args.is_sayisi) as havuz:
        sonuclar = list(havuz.map(bir_fis, isler))
    ayrik = [x for x in sonuclar if x["kimlik"].isdigit() and int(x["kimlik"]) % 3 == 0]
    gelistirme = [x for x in sonuclar if x not in ayrik]
    print(json.dumps({"gelistirme": ozet(gelistirme), "ayrik": ozet(ayrik), "hepsi": ozet(sonuclar)},
                     ensure_ascii=False, indent=1))
    if args.cikti:
        args.cikti.write_text(json.dumps(sonuclar, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
