"""Ortak ürün eşleştirme ve birim fiyat katmanı.

Gizli zam, nerede daha ucuzdu, akıllı liste ve bütçe aynı soruları sorar: "bu iki satır aynı
ürün mü?" ve "bu satırın kilogram (litre, adet) fiyatı ne?". Cevaplar burada, tek yerde.

Üç kavram:
- **Alım**: tek bir fiş satırı; tarih, mağaza, ürün, adet, paket içeriği ve ödenen tutar.
- **Aile anahtarı**: ürün adından paket boyutu atılmış, harfleri katlanmış hâli.
  'FİLİZ MAKARNA 500 G' ve 'Filiz Makarna 400g' aynı aileye girer ('FILIZ MAKARNA'); böylece
  paket küçüldüğünde ürün yeni bir ürün sanılmaz. Birim farklıysa (kg / l) aile de farklıdır.
- **Benzerlik**: iki adın ne kadar aynı ürünü anlattığı, 0-1. Kendi alımlarını dış kaynaklardaki
  (ŞOK rafı, Open Prices) ürünlerle ya da listeye elle yazılan bir adla eşleştirmek için.

Modül veritabanından bağımsızdır; düz veri alır, düz veri döndürür.
"""

from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import dataclass
from datetime import date

# Paket boyutu: "500 G", "1,5 LT", "250ML", "6X200 ML", "2 x 1 L", "15'Lİ", "10 LU", "4 ADET".
_CARPANLI = re.compile(r"(?<![A-Z0-9])\d+\s*[X*×]\s*\d+(?:[.,]\d+)?\s*(?:KG|GR|GRAM|G|LT|LITRE|L|ML|CL|CC)?(?![A-Z])")
_BOYUT = re.compile(r"(?<![A-Z0-9])\d+(?:[.,]\d+)?\s*(?:KG|KILO|GR|GRAM|G|LT|LITRE|L|ML|CL|CC)(?![A-Z])")
_ADETLI = re.compile(r"(?<![A-Z0-9])\d{1,3}\s*['’`]?\s*(?:LI|LU|ADET|AD)(?![A-Z])")
# Fişlerde ürün adına karışan, ürünü anlatmayan sözcükler.
_GURULTU = {"ADET", "AD", "KG", "GR", "G", "LT", "L", "ML", "PKT", "PAKET", "ADT", "X", "KAMPANYA", "INDIRIM", "YENI"}


def katla(ad: str) -> str:
    """Karşılaştırma için: büyük harf, Türkçe harfler ASCII'ye, noktalama boşluğa."""
    ad = ad.replace("İ", "I").replace("ı", "i").upper()
    ad = "".join(c for c in unicodedata.normalize("NFKD", ad) if not unicodedata.combining(c))
    ad = re.sub(r"[^\w%,.'’`*×]+", " ", ad).replace("_", " ")
    return " ".join(ad.split())


def aile_anahtari(ad: str) -> str:
    """'Süt Tam Yağlı 1 L' -> 'SUT TAM YAGLI'. Paket boyutu ve gürültü sözcükleri atılır.

    Sözcük sırası korunur. Boyutu atınca ad boş kalırsa (yalnız '1 KG' gibi) katlanmış ad döner."""
    katli = katla(ad)
    sade = _CARPANLI.sub(" ", katli)
    sade = _BOYUT.sub(" ", sade)
    sade = _ADETLI.sub(" ", sade)
    sozcukler = [s.strip(",.'’`*") for s in sade.split()]
    sozcukler = [s for s in sozcukler if s and s not in _GURULTU and not re.fullmatch(r"[\d.,]+", s)]
    return " ".join(sozcukler) or katli


def _sozcukler(ad: str) -> list[str]:
    return aile_anahtari(ad).split()


def _sozcuk_benzer(a: str, b: str) -> bool:
    """OCR'ın bir harfi yanlış okuması ya da kısaltma ('YAGLI' / 'YAG') eşleşmeyi bozmasın."""
    if a == b:
        return True
    if min(len(a), len(b)) >= 3 and (a.startswith(b) or b.startswith(a)):
        return True
    return min(len(a), len(b)) >= 4 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.8


def benzerlik(a: str, b: str) -> float:
    """İki ürün adının aynı ürünü anlatma olasılığı, 0-1.

    Sözcük düzeyinde Dice katsayısı: ortak sözcük sayısının iki katı / toplam sözcük. Paket boyutu
    hesaba katılmaz. 'Süt' ile 'Süt Tozu' 0,67 alır; tek başına yetmez, bu yüzden çağıran birimi de
    karşılaştırmalı ve yüksek bir eşik kullanmalıdır."""
    sa, sb = _sozcukler(a), _sozcukler(b)
    if not sa or not sb:
        return 0.0
    kalan = list(sb)
    ortak = 0
    for s in sa:
        for i, t in enumerate(kalan):
            if _sozcuk_benzer(s, t):
                ortak += 1
                del kalan[i]
                break
    return 2 * ortak / (len(sa) + len(sb))


def en_iyi_eslesme(ad: str, adaylar: dict[int, str], esik: float = 0.75) -> tuple[int, float] | None:
    """Adaylar içinde `ad`a en çok benzeyenin kimliği ve puanı. Eşiği geçen yoksa None.
    Eşitlikte daha kısa ad seçilir ('Süt' ararken 'Süt' 'Süt Tozu'nun önüne geçer)."""
    en_iyi: tuple[int, float] | None = None
    for kimlik, aday in adaylar.items():
        puan = benzerlik(ad, aday)
        if puan < esik:
            continue
        if (
            en_iyi is None
            or puan > en_iyi[1] + 1e-9
            or (abs(puan - en_iyi[1]) < 1e-9 and len(aday) < len(adaylar[en_iyi[0]]))
        ):
            en_iyi = (kimlik, puan)
    return en_iyi


@dataclass(frozen=True)
class Alim:
    """Tek bir fiş satırı, eşleştirme ve birim fiyat için gereken her şeyle."""

    tarih: date
    urun_id: int
    urun: str
    birim: str  # kg | l | adet
    adet: float
    paket_miktari: float  # bir paketin içeriği, birim cinsinden
    tutar: float  # satırın ödenen toplamı, TL
    zincir: str | None = None
    fis_id: int | None = None

    @property
    def miktar(self) -> float:
        """Satırdaki toplam içerik: 3 x 0,5 kg = 1,5 kg."""
        return self.adet * self.paket_miktari

    @property
    def birim_fiyat(self) -> float:
        """TL / kg (l, adet)."""
        return self.tutar / self.miktar if self.miktar > 0 else 0.0

    @property
    def paket_fiyati(self) -> float:
        """Bir paketin ödenen fiyatı. Rafta görülen fiyata en yakın sayı budur."""
        return self.tutar / self.adet if self.adet > 0 else 0.0

    @property
    def aile(self) -> tuple[str, str]:
        return aile_anahtari(self.urun), self.birim


def ailelere_ayir(alimlar: list[Alim]) -> dict[tuple[str, str], list[Alim]]:
    """Alımları aileye göre gruplar; her grup tarihe göre sıralı."""
    gruplar: dict[tuple[str, str], list[Alim]] = {}
    for a in alimlar:
        gruplar.setdefault(a.aile, []).append(a)
    for liste in gruplar.values():
        liste.sort(key=lambda a: (a.tarih, a.fis_id or 0))
    return gruplar


def gorunen_ad(alimlar: list[Alim]) -> str:
    """Bir ailenin ekranda gösterilecek adı: en son alınan ürünün adı."""
    return max(alimlar, key=lambda a: (a.tarih, a.fis_id or 0)).urun


def miktar_metni(miktar: float, birim: str) -> str:
    """0.5, 'kg' -> '500 g'; 1.5, 'l' -> '1,5 L'; 10, 'adet' -> '10 adet'."""
    def sayi(x: float) -> str:
        return f"{x:.3f}".rstrip("0").rstrip(".").replace(".", ",")

    if birim == "kg":
        return f"{sayi(miktar * 1000)} g" if miktar < 1 else f"{sayi(miktar)} kg"
    if birim == "l":
        return f"{sayi(miktar * 1000)} ml" if miktar < 1 else f"{sayi(miktar)} L"
    return f"{sayi(miktar)} adet"


def sorgu_kapsama(sorgu: str, ad: str) -> float:
    """Listeye yazılan kısa adın ('süt') bir ürün adında ('Süt Tam Yağlı 1 L') ne kadar geçtiği, 0-1.

    Sorgudaki sözcüklerin kaçının üründe bulunduğu; ürünün fazladan sözcükleri ceza değildir."""
    ss, sa = _sozcukler(sorgu), _sozcukler(ad)
    if not ss or not sa:
        return 0.0
    kalan = list(sa)
    bulunan = 0
    for s in ss:
        for i, t in enumerate(kalan):
            if _sozcuk_benzer(s, t):
                bulunan += 1
                del kalan[i]
                break
    return bulunan / len(ss)
