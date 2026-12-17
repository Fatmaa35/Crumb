"""Uygulama ikonlarını üretir (public/ikon/ ve app/icon.png). Pillow gerekir.

    python scripts/ikon_uret.py

Çizim: patlıcan moru zemin üzerinde beyaz sepet ve sepetin üstünde yükselen turuncu çizgi.
Maskelenebilir ikonda çizim ortadaki güvenli alanda (%80) kalır, zemin kenara kadar uzanır.
"""

from pathlib import Path

from PIL import Image, ImageDraw

ZEMIN, BEYAZ, TURUNCU = (106, 44, 95), (255, 255, 255), (245, 166, 35)
KOK = Path(__file__).resolve().parent.parent


def ciz(boyut: int, maskeli: bool) -> Image.Image:
    S = 4  # yumuşak kenarlar için büyük çiz, sonra küçült
    n = boyut * S
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if maskeli:
        d.rectangle([0, 0, n, n], fill=ZEMIN)
        olcek, kay = 0.72, n * 0.14
    else:
        d.rounded_rectangle([0, 0, n - 1, n - 1], radius=int(n * 0.22), fill=ZEMIN)
        olcek, kay = 0.9, n * 0.05

    def p(x: float, y: float) -> tuple[float, float]:
        return (kay + x * n * olcek, kay + y * n * olcek)

    k = n * olcek
    # Sepet gövdesi (yamuk) ve kulp
    d.polygon([p(0.16, 0.48), p(0.84, 0.48), p(0.74, 0.86), p(0.26, 0.86)], fill=BEYAZ)
    d.arc([*p(0.30, 0.26), *p(0.70, 0.70)], start=200, end=340, fill=BEYAZ, width=int(k * 0.06))
    # Sepet çizgileri
    for x in (0.38, 0.5, 0.62):
        d.line([p(x, 0.55), p(x, 0.79)], fill=ZEMIN, width=int(k * 0.035))
    # Yükselen çizgi
    d.line([p(0.14, 0.40), p(0.36, 0.28), p(0.52, 0.34), p(0.82, 0.12)], fill=TURUNCU, width=int(k * 0.07), joint="curve")
    d.polygon([p(0.88, 0.07), p(0.86, 0.22), p(0.73, 0.12)], fill=TURUNCU)
    return img.resize((boyut, boyut), Image.LANCZOS)


def main() -> None:
    hedefler = {
        KOK / "public/ikon/ikon-192.png": (192, False),
        KOK / "public/ikon/ikon-512.png": (512, False),
        KOK / "public/ikon/ikon-maskeli-512.png": (512, True),
        KOK / "app/apple-icon.png": (180, True),  # iOS köşeleri kendisi yuvarlar
        KOK / "app/icon.png": (64, False),
    }
    for yol, (boyut, maskeli) in hedefler.items():
        yol.parent.mkdir(parents=True, exist_ok=True)
        ciz(boyut, maskeli).save(yol, optimize=True)
        print(yol.relative_to(KOK))


if __name__ == "__main__":
    main()
