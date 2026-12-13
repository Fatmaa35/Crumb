"""Doğruluk ölçümü için yapay fiş fotoğrafları üretir.

Açık lisanslı Türkçe market fişi fotoğrafı bulunamadığı için ölçüm bu yapay fişlerle yapılır.
Fişler gerçek kasa fişlerinin düzenini taklit eder (miktar satırı, KDV oranı, indirim,
TOPKDV, TOPLAM); fotoğraf etkileri (eğim, perspektif, bulanıklık, gürültü, gölge, JPEG)
sonradan eklenir. Mağaza adları ve fiyatlar uydurmadır.

Gerçek telefon fotoğrafları bunlardan daha zor olabilir (buruşuk kâğıt, soluk termal baskı,
parlama). Sonuçlar bu yüzden bir üst sınır gibi okunmalı.
"""

import io
import json
import math
import random
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTLAR = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "/usr/share/fonts/truetype/freefont/FreeMono.ttf",
]

# (ad, birim, paket_miktari, birim fiyat aralığı TL) — fiyatlar uydurmadır
URUNLER = [
    ("SÜT TAM YAĞLI 1 L", "l", 1.0, (30, 45)), ("MAKARNA BURGU 500 G", "kg", 0.5, (18, 30)),
    ("YUMURTA 15'Lİ", "adet", 15.0, (90, 140)), ("ÇAY SİYAH 1000 G", "kg", 1.0, (180, 260)),
    ("AYÇİÇEK YAĞI 1 L", "l", 1.0, (60, 90)), ("BEYAZ PEYNİR 500 G", "kg", 0.5, (110, 170)),
    ("EKMEK 250 G", "kg", 0.25, (8, 15)), ("TOZ ŞEKER 1 KG", "kg", 1.0, (35, 50)),
    ("PİRİNÇ BALDO 1 KG", "kg", 1.0, (60, 95)), ("ZEYTİN SİYAH 500 G", "kg", 0.5, (85, 140)),
    ("YOĞURT 1500 G", "kg", 1.5, (55, 85)), ("UN 2 KG", "kg", 2.0, (45, 70)),
    ("MERCİMEK KIRMIZI 1 KG", "kg", 1.0, (45, 75)), ("DOMATES SALÇASI 830 G", "kg", 0.83, (55, 90)),
    ("MADEN SUYU 200 ML", "l", 0.2, (6, 12)), ("SU 5 L", "l", 5.0, (18, 30)),
    ("ÇİKOLATA SÜTLÜ 80 G", "kg", 0.08, (20, 40)), ("BİSKÜVİ 150 G", "kg", 0.15, (12, 25)),
    ("KAŞAR PEYNİRİ 400 G", "kg", 0.4, (120, 190)), ("TEREYAĞI 250 G", "kg", 0.25, (95, 150)),
    ("ZEYTİNYAĞI 1 L", "l", 1.0, (280, 420)), ("TÜRK KAHVESİ 100 G", "kg", 0.1, (45, 75)),
    ("BULGUR PİLAVLIK 1 KG", "kg", 1.0, (30, 50)), ("NOHUT 1 KG", "kg", 1.0, (55, 85)),
    ("KETÇAP 600 G", "kg", 0.6, (35, 60)), ("DETERJAN 3 KG", "kg", 3.0, (150, 260)),
]
TARTILAN = [  # (ad, kg fiyatı aralığı)
    ("DOMATES KG", (25, 60)), ("SALATALIK KG", (20, 50)), ("SOĞAN KG", (10, 25)),
    ("PATATES KG", (12, 30)), ("MUZ KG", (50, 90)), ("ELMA KG", (25, 50)),
    ("LİMON KG", (20, 45)), ("TAVUK BUT KG", (110, 170)), ("PORTAKAL KG", (20, 45)),
]
MAGAZALAR = ["ÖRNEK MARKET A.Ş.", "DENEME GIDA LTD.ŞTİ.", "MAHALLE MARKET", "UYDURMA SÜPERMARKET"]


@dataclass
class DogruSatir:
    urun: str
    birim: str
    adet: float
    paket_miktari: float
    tutar: float


@dataclass
class DogruFis:
    tarih: str
    satirlar: list[DogruSatir]
    toplam: float


def _tl(x: float) -> str:
    tam, kurus = f"{x:.2f}".split(".")
    tam = f"{int(tam):,}".replace(",", ".")
    return f"{tam},{kurus}"


def fis_metni(rng: random.Random, genislik: int = 40) -> tuple[list[str], DogruFis]:
    """Bir fişin satırlarını ve doğru cevabını üretir."""
    t = date(2026, 1, 1) + timedelta(days=rng.randrange(330))
    miktar_once = rng.random() < 0.8  # çoğu kasa miktar satırını üründen önce basar
    satirlar = [
        rng.choice(MAGAZALAR).center(genislik), "MERKEZ MAH. ÖRNEK CAD. NO:1".center(genislik),
        "BALIKESİR".center(genislik), f"V.D.: ÖRNEK  V.NO: {rng.randrange(10**9, 10**10)}".center(genislik),
        f"TARİH : {t:%d.%m.%Y}".ljust(genislik - 13) + f"SAAT : {rng.randrange(8, 22):02d}:{rng.randrange(60):02d}",
        f"FİŞ NO : {rng.randrange(1, 9999):04d}", "-" * genislik,
    ]
    dogru: list[DogruSatir] = []

    def urun_satiri(ad: str, tutar: float, kdv: str) -> str:
        sag = f"%{kdv}  *{_tl(tutar)}"
        return ad[: genislik - len(sag) - 1].ljust(genislik - len(sag)) + sag

    for ad, birim, paket, (a, b) in rng.sample(URUNLER, rng.randint(4, 12)):
        birim_fiyat = round(rng.uniform(a, b), 2)
        adet = rng.choice([1, 1, 1, 1, 2, 2, 3])
        tutar = round(adet * birim_fiyat, 2)
        miktar = f"{adet} AD X {_tl(birim_fiyat)}"
        kdv = rng.choice(["01", "01", "10", "20"])
        bloke = [urun_satiri(ad, tutar, kdv)]
        if adet > 1:
            bloke = [miktar] + bloke if miktar_once else bloke + [miktar]
        if rng.random() < 0.12:
            indirim = round(tutar * rng.choice([0.1, 0.15, 0.2]), 2)
            bloke.append("İNDİRİM".ljust(genislik - 10) + f"-{_tl(indirim)}".rjust(10))
            tutar = round(tutar - indirim, 2)
        satirlar += bloke
        dogru.append(DogruSatir(ad, birim, float(adet), paket, tutar))
    for ad, (a, b) in rng.sample(TARTILAN, rng.randint(0, 3)):
        kg = round(rng.uniform(0.3, 2.5), 3)
        kg_fiyat = round(rng.uniform(a, b), 2)
        tutar = round(kg * kg_fiyat, 2)
        miktar = f"{kg:.3f}".replace(".", ",") + f" KG X {_tl(kg_fiyat)}"
        bloke = [urun_satiri(ad, tutar, "01")]
        bloke = [miktar] + bloke if miktar_once else bloke + [miktar]
        satirlar += bloke
        dogru.append(DogruSatir(ad, "kg", 1.0, kg, tutar))
    toplam = round(sum(d.tutar for d in dogru), 2)
    kdv_top = round(toplam * 0.05, 2)
    odeme = math.ceil(toplam / 50) * 50
    satirlar += [
        "-" * genislik, "TOPKDV".ljust(genislik - 12) + f"*{_tl(kdv_top)}".rjust(12),
        "TOPLAM".ljust(genislik - 12) + f"*{_tl(toplam)}".rjust(12),
        "NAKİT".ljust(genislik - 12) + f"*{_tl(odeme)}".rjust(12),
        "PARA ÜSTÜ".ljust(genislik - 12) + f"*{_tl(odeme - toplam)}".rjust(12),
        "", f"Z NO:{rng.randrange(1, 999):04d}   EKÜ NO:0001", "MF ÖRN 12345678".center(genislik),
    ]
    return satirlar, DogruFis(f"{t:%Y-%m-%d}", dogru, toplam)


def fis_ciz(satirlar: list[str], font_yolu: str, punto: int = 26) -> Image.Image:
    font = ImageFont.truetype(font_yolu, punto)
    satir_y = int(punto * 1.35)
    genislik = int(font.getlength("M" * max(len(s) for s in satirlar))) + 60
    img = Image.new("L", (genislik, satir_y * len(satirlar) + 80), 250)
    d = ImageDraw.Draw(img)
    for i, s in enumerate(satirlar):
        d.text((30, 40 + i * satir_y), s, font=font, fill=25)
    return img


ZORLUK = {
    # eğim derecesi, perspektif oranı, bulanıklık yarıçapı, gürültü std, gölge gücü, JPEG kalitesi, son genişlik px
    "kolay": dict(egim=1.0, perspektif=0.0, bulanik=0.4, gurultu=4, golge=0.0, jpeg=90, genislik=1100),
    "orta": dict(egim=3.0, perspektif=0.03, bulanik=0.9, gurultu=8, golge=0.25, jpeg=75, genislik=900),
    "zor": dict(egim=6.0, perspektif=0.06, bulanik=1.4, gurultu=14, golge=0.45, jpeg=60, genislik=750),
}


def fotografla(img: Image.Image, rng: random.Random, zorluk: str) -> bytes:
    """Fişi masaya konmuş ve telefonla çekilmiş gibi gösterir."""
    import numpy as np
    import cv2

    z = ZORLUK[zorluk]
    fis = np.array(img.convert("RGB"))
    # termal kâğıt rengi
    fis = (fis.astype(np.float32) * np.array([1.0, 0.99, 0.95])).clip(0, 255).astype(np.uint8)
    h, w = fis.shape[:2]
    kenar = int(0.15 * max(h, w))
    masa = np.full((h + 2 * kenar, w + 2 * kenar, 3), (rng.randrange(60, 120),) * 3, np.uint8)
    masa[kenar : kenar + h, kenar : kenar + w] = fis
    H, W = masa.shape[:2]
    p = z["perspektif"]
    kose = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
    oynat = np.float32([[rng.uniform(-p, p) * W, rng.uniform(-p, p) * H] for _ in range(4)])
    M = cv2.getPerspectiveTransform(kose, kose + oynat)
    masa = cv2.warpPerspective(masa, M, (W, H), borderValue=(80, 80, 80))
    R = cv2.getRotationMatrix2D((W / 2, H / 2), rng.uniform(-z["egim"], z["egim"]), 1.0)
    masa = cv2.warpAffine(masa, R, (W, H), borderValue=(80, 80, 80))
    if z["golge"]:
        x = np.linspace(0, 1, W)[None, :, None]
        y = np.linspace(0, 1, H)[:, None, None]
        aci = rng.uniform(0, 2 * math.pi)
        egim = (math.cos(aci) * x + math.sin(aci) * y)
        egim = (egim - egim.min()) / (egim.max() - egim.min())
        masa = (masa * (1 - z["golge"] * egim)).clip(0, 255).astype(np.uint8)
    pil = Image.fromarray(masa).filter(ImageFilter.GaussianBlur(z["bulanik"]))
    olcek = z["genislik"] / pil.width
    pil = pil.resize((z["genislik"], int(pil.height * olcek)), Image.LANCZOS)
    arr = np.array(pil).astype(np.float32)
    arr += np.random.default_rng(rng.randrange(2**31)).normal(0, z["gurultu"], arr.shape)
    pil = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    cikti = io.BytesIO()
    pil.save(cikti, "JPEG", quality=z["jpeg"])
    return cikti.getvalue()


def uret(klasor: Path, adet: int, zorluk: str, tohum: int = 0) -> list[tuple[Path, DogruFis]]:
    klasor.mkdir(parents=True, exist_ok=True)
    rng = random.Random(f"{tohum}-{zorluk}")
    sonuc = []
    for i in range(adet):
        satirlar, dogru = fis_metni(rng)
        img = fis_ciz(satirlar, rng.choice(FONTLAR), punto=rng.choice([24, 26, 28]))
        yol = klasor / f"{zorluk}_{i:03d}.jpg"
        yol.write_bytes(fotografla(img, rng, zorluk))
        (klasor / f"{zorluk}_{i:03d}.json").write_text(json.dumps(asdict(dogru), ensure_ascii=False, indent=1))
        sonuc.append((yol, dogru))
    return sonuc
