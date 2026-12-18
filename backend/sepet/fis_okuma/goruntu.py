"""Fiş fotoğrafını OCR'a hazırlar: döndürme bilgisi, fişi arka plandan kesme, perspektif ve eğim düzeltme.

Görüntü yalnız bellekte işlenir, diske yazılmaz.
"""

import io
from collections.abc import Callable

import cv2
import numpy as np
from PIL import Image, ImageOps

from ..ayarlar import ayarlar

# Daha büyük fotoğraflar küçültülür; hız ve bellek için (OCR_EN_BUYUK_KENAR).
EN_BUYUK_KENAR = ayarlar.ocr_en_buyuk_kenar


class GoruntuHatasi(ValueError):
    pass


def yukle(veri: bytes) -> np.ndarray:
    """Fotoğraf baytlarını açar, telefonun EXIF yönünü uygular, BGR döndürür. Açılamayan dosyada GoruntuHatasi verir.

    Büyük fotoğraf açılırken küçültülür: 12-20 MP bir telefon fotoğrafı tam boy açılınca tek başına
    yüz MB'larca bellek ister. JPEG'de `draft` fotoğrafı 1/2, 1/4 ya da 1/8 boyda açar (yine de
    hedeften büyük kalır); son küçültme her zaman LANCZOS ile yapılır, okuma doğruluğu değişmez."""
    try:
        img = Image.open(io.BytesIO(veri))
        if min(img.size) < 200:
            raise GoruntuHatasi("Görüntü çok küçük; fişi daha yakından çek.")
        olcek = EN_BUYUK_KENAR / max(img.size)
        if olcek < 1:
            hedef = (round(img.width * olcek), round(img.height * olcek))
            if img.format == "JPEG":
                img.draft("RGB", hedef)
            img = img.convert("RGB")
            img = img.resize(hedef, Image.LANCZOS)
        img = ImageOps.exif_transpose(img).convert("RGB")
    except GoruntuHatasi:
        raise
    except Exception as e:  # PIL bozuk dosyada farklı hata türleri atar
        raise GoruntuHatasi("Görüntü açılamadı. JPEG ya da PNG fotoğraf gönder.") from e
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def _kose_sirala(p: np.ndarray) -> np.ndarray:
    s, d = p.sum(1), np.diff(p, axis=1).ravel()
    return np.float32([p[np.argmin(s)], p[np.argmin(d)], p[np.argmax(s)], p[np.argmax(d)]])


def fisi_kes(bgr: np.ndarray) -> np.ndarray:
    """Fiş, arka plandan açık renkli bir dörtgen olarak ayrılıyorsa onu düz bir dikdörtgene çevirir.
    Bulunamazsa (fiş kareyi dolduruyorsa ya da arka plan da açıksa) görüntüyü olduğu gibi döndürür."""
    gri = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    kucuk_olcek = 600 / max(gri.shape)
    kucuk = cv2.resize(gri, None, fx=kucuk_olcek, fy=kucuk_olcek, interpolation=cv2.INTER_AREA)
    kucuk = cv2.GaussianBlur(kucuk, (5, 5), 0)
    _, esik = cv2.threshold(kucuk, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    esik = cv2.morphologyEx(esik, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    konturlar, _ = cv2.findContours(esik, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not konturlar:
        return bgr
    k = max(konturlar, key=cv2.contourArea)
    alan_orani = cv2.contourArea(k) / (kucuk.shape[0] * kucuk.shape[1])
    if not 0.12 < alan_orani < 0.97:
        return bgr
    yaklasik = cv2.approxPolyDP(k, 0.02 * cv2.arcLength(k, True), True)
    if len(yaklasik) == 4:
        koseler = yaklasik.reshape(4, 2).astype(np.float32)
    else:
        koseler = cv2.boxPoints(cv2.minAreaRect(k)).astype(np.float32)
    koseler = _kose_sirala(koseler / kucuk_olcek)
    ust, sag, alt, sol = koseler[0], koseler[1], koseler[2], koseler[3]
    w = int(max(np.linalg.norm(sag - ust), np.linalg.norm(alt - sol)))
    h = int(max(np.linalg.norm(sol - ust), np.linalg.norm(alt - sag)))
    if w < 100 or h < 100:
        return bgr
    hedef = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    M = cv2.getPerspectiveTransform(koseler, hedef)
    return cv2.warpPerspective(bgr, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def egim_bul(gri: np.ndarray, aralik: float = 6.0, adim: float = 0.25) -> float:
    """Satırların yatay olduğu açıyı bulur (yatay izdüşüm keskinliği en büyük olan açı)."""
    olcek = 800 / max(gri.shape)
    k = cv2.resize(gri, None, fx=olcek, fy=olcek, interpolation=cv2.INTER_AREA)
    ikili = cv2.adaptiveThreshold(k, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 25, 15)
    merkez = (k.shape[1] / 2, k.shape[0] / 2)
    en_iyi, en_iyi_skor = 0.0, -1.0
    for aci in np.arange(-aralik, aralik + adim / 2, adim):
        M = cv2.getRotationMatrix2D(merkez, float(aci), 1.0)
        d = cv2.warpAffine(ikili, M, (k.shape[1], k.shape[0]), flags=cv2.INTER_NEAREST)
        profil = d.sum(axis=1, dtype=np.float64)
        skor = float(np.sum(np.diff(profil) ** 2))
        if skor > en_iyi_skor:
            en_iyi, en_iyi_skor = float(aci), skor
    return en_iyi


_DONDUR = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}


def hazirla(veri: bytes, yon_bul: Callable[[np.ndarray], int] | None = None) -> np.ndarray:
    """OCR'a verilecek gri görüntü. `yon_bul` verilirse yan ya da ters çekilmiş fotoğraf önce düzeltilir."""
    bgr = yukle(veri)
    if yon_bul is not None:
        aci = yon_bul(bgr)
        if aci in _DONDUR:
            bgr = cv2.rotate(bgr, _DONDUR[aci])
    bgr = fisi_kes(bgr)
    gri = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    aci = egim_bul(gri)
    if abs(aci) >= 0.25:
        M = cv2.getRotationMatrix2D((gri.shape[1] / 2, gri.shape[0] / 2), aci, 1.0)
        gri = cv2.warpAffine(gri, M, (gri.shape[1], gri.shape[0]), flags=cv2.INTER_CUBIC,
                             borderMode=cv2.BORDER_REPLICATE)
    # Gölgeyi düzle: arka plan aydınlığını büyük bir bulanıklıkla tahmin edip böl.
    arka = cv2.medianBlur(cv2.resize(gri, None, fx=0.25, fy=0.25), 21)
    arka = cv2.resize(arka, (gri.shape[1], gri.shape[0]), interpolation=cv2.INTER_LINEAR)
    duz = cv2.divide(gri, arka, scale=255)
    return duz
