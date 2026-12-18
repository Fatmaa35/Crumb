"""Crumb logosunu ve uygulama ikonlarını üretir. Pillow gerekir.

    python scripts/ikon_uret.py

Logo: noktalardan bir C. Karşılama sayfasındaki noktalı sepetle aynı dil. Noktalar C'nin ucuna doğru
büyür ve son ikisi buğday sarısına döner (fiyatlar yükseliyor), uçtan bir kırıntı kopar (Crumb).
Küçük boylar (sekme simgesi) için nokta sayısı azalır, noktalar irileşir.

Üretilenler:
  public/logo.svg                 şeffaf zeminde logo (README, dış kullanım)
  app/icon.svg, app/icon.png      tarayıcı sekmesi simgesi (küçük çizim)
  app/apple-icon.png              iPhone ana ekranı (köşeleri iOS yuvarlar)
  public/ikon/ikon-192.png, -512  ana ekran ikonu
  public/ikon/ikon-maskeli-512    Android maskelenebilir ikon (çizim ortadaki güvenli alanda)
Başlıktaki logo aynı ölçülerle app/Logo.tsx içinde çiziliyor; ölçü değişirse orayı da güncelle.
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw

PATLICAN = "#2d1230"
KREM = "#fbf3f8"
BUGDAY = "#f2a93b"
BUGDAY_KOYU = "#d98a1c"  # açık zeminde
KOK = Path(__file__).resolve().parent.parent


def noktalar(kucuk: bool) -> list[tuple[float, float, float, bool]]:
    """64x64 ızgarada (x, y, yarıçap, vurgulu mu) listesi."""
    n, r0, dr = (7, 3.6, 2.6) if kucuk else (9, 2.5, 2.7)
    sonuc = []
    for i in range(n):
        t = i / (n - 1)
        aci = math.radians(48 + t * 258)  # sağ alttan başlar, alttan ve soldan dolaşıp sağ üstte biter
        sonuc.append((32 + 19.5 * math.cos(aci), 33 + 19.5 * math.sin(aci), r0 + dr * t, i >= n - 2))
    return sonuc


def kirinti(kucuk: bool) -> tuple[list[tuple[float, float]], float]:
    """Kopan kırıntı: düzensiz altıgen ve köşelerini yuvarlayan kalınlık."""
    cx, cy, r, tohum = (54, 12.6, 3.6, 0.9) if kucuk else (53.5, 13.2, 3.0, 0.9)
    pts = []
    for i in range(6):
        a = 2 * math.pi * i / 6 + tohum
        rr = r * 0.82 * (0.78 + 0.22 * math.sin(tohum * 3.1 + i * 2.3))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts, r * 0.36


def svg(ana: str, vurgu: str, kucuk: bool = False, zemin: str | None = None) -> str:
    parca = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">']
    ic = []
    for x, y, r, v in noktalar(kucuk):
        ic.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{vurgu if v else ana}"/>')
    pts, w = kirinti(kucuk)
    ic.append(
        f'<polygon points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in pts)}" fill="{vurgu}" '
        f'stroke="{vurgu}" stroke-width="{w:.2f}" stroke-linejoin="round"/>'
    )
    if zemin:
        parca.append(f'<rect width="64" height="64" rx="14" fill="{zemin}"/>')
        parca.append('<g transform="translate(4.48 4.48) scale(0.86)">' + "".join(ic) + "</g>")
    else:
        parca.extend(ic)
    parca.append("</svg>")
    return "\n".join(parca) + "\n"


def png(boyut: int, maskeli: bool, kucuk: bool = False) -> Image.Image:
    S = 4  # yumuşak kenarlar için büyük çiz, sonra küçült
    n = boyut * S
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if maskeli:
        d.rectangle([0, 0, n, n], fill=PATLICAN)
        olcek = 0.72
    else:
        d.rounded_rectangle([0, 0, n - 1, n - 1], radius=int(n * 14 / 64), fill=PATLICAN)
        olcek = 0.86
    b = n / 64

    def p(x: float, y: float) -> tuple[float, float]:
        return ((32 + (x - 32) * olcek) * b, (32 + (y - 32) * olcek) * b)

    for x, y, r, v in noktalar(kucuk):
        cx, cy = p(x, y)
        rr = r * olcek * b
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=BUGDAY if v else KREM)
    pts, w = kirinti(kucuk)
    kose = [p(x, y) for x, y in pts]
    d.polygon(kose, fill=BUGDAY)
    yw = w * olcek * b
    d.line(kose + [kose[0]], fill=BUGDAY, width=max(1, round(yw)))
    for x, y in kose:
        d.ellipse([x - yw / 2, y - yw / 2, x + yw / 2, y + yw / 2], fill=BUGDAY)
    return img.resize((boyut, boyut), Image.LANCZOS)


def main() -> None:
    yazilar = {
        KOK / "public/logo.svg": svg(PATLICAN, BUGDAY_KOYU),
        KOK / "app/icon.svg": svg(KREM, BUGDAY, kucuk=True, zemin=PATLICAN),
    }
    for yol, metin in yazilar.items():
        yol.write_text(metin, encoding="utf-8")
        print(yol.relative_to(KOK))
    resimler = {
        KOK / "public/ikon/ikon-192.png": (192, False, False),
        KOK / "public/ikon/ikon-512.png": (512, False, False),
        KOK / "public/ikon/ikon-maskeli-512.png": (512, True, False),
        KOK / "app/apple-icon.png": (180, True, False),  # iOS köşeleri kendisi yuvarlar
        KOK / "app/icon.png": (64, False, True),
    }
    for yol, (boyut, maskeli, kucuk) in resimler.items():
        yol.parent.mkdir(parents=True, exist_ok=True)
        png(boyut, maskeli, kucuk).save(yol, optimize=True)
        print(yol.relative_to(KOK))


if __name__ == "__main__":
    main()
