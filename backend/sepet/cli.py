"""Komut satırı: veritabanı kurulumu, veri içe aktarma ve rapor.

Örnek: sepet fis-yukle ../data/ornek/fisler.csv
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from . import evds, iceaktar, servis
from .ayarlar import ayarlar
from .veritabani import OturumYap, tablolari_kur


def _ay(metin: str) -> tuple[int, int]:
    yil, ay = metin.split("-")
    return int(yil), int(ay)


def veritabani_kur(_args) -> None:
    tablolari_kur()
    print("Tablolar hazır.")


def fis_yukle(args) -> None:
    fisler = iceaktar.fis_csv_oku(Path(args.dosya))
    with OturumYap.begin() as s:  # hepsi ya yüklenir ya hiçbiri
        for (tarih, zincir, sube), satirlar in sorted(fisler.items()):
            servis.fis_ekle(s, tarih, zincir or None, sube, satirlar, kaynak="csv")
    print(f"{len(fisler)} fiş, {sum(len(v) for v in fisler.values())} satır yüklendi.")


def resmi_yukle(args) -> None:
    degerler = iceaktar.resmi_csv_oku(Path(args.dosya))
    with OturumYap.begin() as s:
        n = servis.resmi_seri_yaz(s, args.kod, args.ad, args.kaynak, degerler)
    print(f"{args.kod}: {n} ay yazıldı.")


def evds_cek(args) -> None:
    if not ayarlar.evds_api_key:
        sys.exit("EVDS_API_KEY tanımlı değil. backend/.env dosyasına ekle (README).")
    kod = args.kod or ayarlar.gida_seri_kodu
    if not kod:
        sys.exit("Seri kodu yok: --kod ver ya da GIDA_SERI_KODU tanımla.")
    bugun = date.today()
    degerler = evds.seri_cek(ayarlar.evds_base_url, ayarlar.evds_api_key, kod, _ay(args.baslangic), (bugun.year, bugun.month))
    with OturumYap.begin() as s:
        n = servis.resmi_seri_yaz(s, kod, args.ad, "TÜİK, TCMB EVDS üzerinden", degerler)
    print(f"{kod}: {n} ay EVDS'den çekildi ve yazıldı.")


def rapor(args) -> None:
    with OturumYap() as s:
        satirlar = servis.karsilastirma(s, args.seri or ayarlar.gida_seri_kodu, ayarlar.en_cok_tasima_ay)
    if not satirlar:
        print("Henüz fiş yok.")
        return
    sutunlar = [
        ("Ay", "ay"), ("Kişisel", "kisisel_endeks"), ("Aylık %", "kisisel_aylik_yuzde"),
        ("Yıllık %", "kisisel_yillik_yuzde"), ("Resmî", "resmi_endeks"), ("Aylık %", "resmi_aylik_yuzde"),
        ("Yıllık %", "resmi_yillik_yuzde"),
    ]
    print(" ".join(f"{b:>9}" for b, _ in sutunlar) + "   Kapsama")
    for r in satirlar:
        hucreler = ["-" if r[k] is None else r[k] for _, k in sutunlar]
        print(" ".join(f"{h:>9}" for h in hucreler) + f"   {r['kapsama']:.0%}")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="sepet", description="Kişisel sepet enflasyonu takipçisi")
    alt = p.add_subparsers(required=True)

    alt.add_parser("veritabani-kur", help="Tabloları oluşturur").set_defaults(f=veritabani_kur)

    k = alt.add_parser("fis-yukle", help="Fiş satırlarını CSV'den yükler")
    k.add_argument("dosya")
    k.set_defaults(f=fis_yukle)

    k = alt.add_parser("resmi-yukle", help="Resmî aylık seriyi CSV'den yükler (ay,deger)")
    k.add_argument("dosya")
    k.add_argument("--kod", required=True)
    k.add_argument("--ad", required=True)
    k.add_argument("--kaynak", default="elle yüklendi")
    k.set_defaults(f=resmi_yukle)

    k = alt.add_parser("evds-cek", help="Resmî seriyi EVDS'den çeker (API anahtarı gerekir)")
    k.add_argument("--kod", help="EVDS seri kodu; verilmezse GIDA_SERI_KODU")
    k.add_argument("--ad", default="TÜFE gıda ve alkolsüz içecekler")
    k.add_argument("--baslangic", default="2025-01", help="YYYY-MM")
    k.set_defaults(f=evds_cek)

    k = alt.add_parser("rapor", help="Kişisel ve resmî endeksi yan yana yazdırır")
    k.add_argument("--seri", help="Resmî seri kodu; verilmezse GIDA_SERI_KODU")
    k.set_defaults(f=rapor)

    args = p.parse_args(argv)
    args.f(args)


if __name__ == "__main__":
    main()
