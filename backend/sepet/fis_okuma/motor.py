"""OCR motorları. Hepsi bilgisayarda yerel çalışır; görüntü hiçbir yere gönderilmez.

- rapidocr: PaddleOCR'ın PP-OCRv6 modelleri, ONNX Runtime ile (Apache 2.0). Varsayılan.
  Çok dilli model Türkçeyi kapsar (ç, ğ, ı, İ, ö, ş, ü). Modeller paketle gelir; internet gerekmez.
- tesseract: Tesseract 5 ve Türkçe dil verisi (Apache 2.0). Sistem paketi olarak kurulur.

Her motor görüntüden satır listesi döndürür: (metin, güven 0-1). Satırlar yukarıdan aşağıya sıralıdır.
"""

from dataclasses import dataclass
from functools import lru_cache

import cv2
import numpy as np


@dataclass
class Satir:
    metin: str
    guven: float


class MotorYok(RuntimeError):
    pass


def _satirlara_grupla(kutular: list[tuple[np.ndarray, str, float]]) -> list[Satir]:
    """Kelime/öbek kutularını satırlara toplar. Fişlerde ürün adı solda, fiyat sağda ayrı öbeklerdir.
    Fotoğraf eğik ya da perspektifliyse sağdaki fiyat soldaki addan daha yukarıda ya da aşağıda
    görünür; bu yüzden her satırın eğimi kutuların üst kenarından tahmin edilip sağa doğru uzatılır."""
    if not kutular:
        return []
    ogeler = []
    for kutu, metin, guven in kutular:
        k = np.asarray(kutu, dtype=float)  # sol üst, sağ üst, sağ alt, sol alt
        genislik = max(k[1, 0] - k[0, 0], 1.0)
        ogeler.append({
            "x0": k[:, 0].min(), "x1": k[:, 0].max(), "cx": k[:, 0].mean(), "cy": k[:, 1].mean(),
            "h": max(k[:, 1].max() - k[:, 1].min() - abs(k[1, 1] - k[0, 1]), 1.0),
            "egim": (k[1, 1] - k[0, 1]) / genislik, "w": genislik, "metin": metin, "guven": guven,
        })
    yukseklik = float(np.median([o["h"] for o in ogeler]))
    genis = [o for o in ogeler if o["w"] > 4 * yukseklik]
    genel_egim = float(np.median([o["egim"] for o in genis])) if genis else 0.0

    def satir_egimi(satir: list[dict]) -> float:
        w = sum(o["w"] for o in satir)
        yerel = sum(o["egim"] * o["w"] for o in satir) / w
        # kısa öbeklerin eğimi gürültülüdür; genel eğime doğru çekilir
        agirlik = min(w / (12 * yukseklik), 1.0)
        return agirlik * yerel + (1 - agirlik) * genel_egim

    satirlar: list[list[dict]] = []
    for o in sorted(ogeler, key=lambda o: o["x0"]):
        en_iyi, en_iyi_fark = None, 0.55 * yukseklik
        for satir in satirlar:
            son = satir[-1]
            if o["x0"] < son["x1"] - 0.5 * yukseklik:
                continue  # yatayda üst üste biniyor: aynı satırda olamaz
            tahmin = son["cy"] + satir_egimi(satir) * (o["cx"] - son["cx"])
            fark = abs(o["cy"] - tahmin)
            if fark < en_iyi_fark:
                en_iyi, en_iyi_fark = satir, fark
        if en_iyi is None:
            satirlar.append([o])
        else:
            en_iyi.append(o)
    satirlar.sort(key=lambda st: st[0]["cy"] - satir_egimi(st) * st[0]["cx"])
    return [Satir("  ".join(o["metin"] for o in st), float(min(o["guven"] for o in st))) for st in satirlar]


@lru_cache(maxsize=1)
def _rapidocr():
    try:
        from rapidocr import RapidOCR
    except ImportError as e:
        raise MotorYok("rapidocr kurulu değil: pip install -e '.[ocr]'") from e
    from ..ayarlar import ayarlar

    return RapidOCR(params={
        "Global.log_level": "warning",
        "EngineConfig.onnxruntime.intra_op_num_threads": ayarlar.ocr_is_parcacigi,
    })


def _metin_bulma_boyu(motor, img: np.ndarray) -> np.ndarray:
    """Metin bulma (det) adımının fotoğrafı ne kadar büyüteceğini ayarlar; görüntüyü olduğu gibi döndürür.

    RapidOCR'ın varsayılanı fotoğrafı kısa kenarı 736 px olacak kadar büyütür. Dar bir fiş fotoğrafında
    (ör. 1280x650) bu uzun kenarı 1450 px'e çıkarır ve okuma anındaki belleği 40-50 MB artırır.
    Burada büyütme, uzun kenar 1280 px'i (ya da zaten daha büyükse kendi boyunu) geçmeyecek kadarla
    sınırlanır. Küçük fotoğraflar eskisi gibi büyütülür, büyükler eskisi gibi olduğu boyda okunur."""
    kisa, uzun = sorted(img.shape[:2])
    oran = min(max(1.0, 736 / kisa), max(uzun, 1280) / uzun)
    det = motor._load_det_model()
    det.limit_type, det.limit_side_len = "min", max(round(kisa * oran), 32)
    return img


def rapidocr_yon(goruntu: np.ndarray) -> int:
    """Fotoğrafın kaç derece (saat yönünde) döndürülürse yazının düz okunacağını bulur: 0, 90, 180 ya da 270.

    Telefonla yan ya da ters çekilen fişlerde satırlar sütun gibi okunur, fiyatlar adlardan kopar.
    Önce metin kutularının çoğu dik mi yatık mı ona bakılır (yan çekim), sonra OCR'ın yazı yönü
    sınıflandırıcısına kutuların çoğunun ters (180°) olup olmadığı sorulur. Emin olunamazsa 0 döner."""
    try:
        from rapidocr.utils.process_img import get_rotate_crop_image
    except ImportError:
        return 0
    motor = _rapidocr()
    olcek = min(1.0, 1280 / max(goruntu.shape[:2]))
    kucuk = cv2.resize(goruntu, None, fx=olcek, fy=olcek, interpolation=cv2.INTER_AREA) if olcek < 1 else goruntu

    def kutular(img: np.ndarray) -> list[np.ndarray]:
        sonuc = motor(_metin_bulma_boyu(motor, img), use_det=True, use_cls=False, use_rec=False)
        return [] if getattr(sonuc, "boxes", None) is None else [np.asarray(k, dtype=np.float32) for k in sonuc.boxes]

    def boyutlar(k: np.ndarray) -> tuple[float, float]:
        return float(np.linalg.norm(k[1] - k[0])), float(np.linalg.norm(k[3] - k[0]))

    try:
        aci = 0
        k = kutular(kucuk)
        yatay = sum(w > 1.5 * h for w, h in map(boyutlar, k))
        dikey = sum(h > 1.5 * w for w, h in map(boyutlar, k))
        if dikey > max(yatay, 2) * 1.5:
            aci = 90
            kucuk = cv2.rotate(kucuk, cv2.ROTATE_90_CLOCKWISE)
            k = kutular(kucuk)
        genis = [x for x in k if boyutlar(x)[0] > 2 * boyutlar(x)[1]]
        if len(genis) < 3:
            return aci
        genis = sorted(genis, key=lambda x: -boyutlar(x)[0])[:30]
        kirpintilar = [get_rotate_crop_image(kucuk, x.copy()) for x in genis]
        siniflar = motor._load_cls_model()(kirpintilar).cls_res or []
        ters = sum("180" in etiket and guven > 0.8 for etiket, guven in siniflar)
        if ters > 0.6 * len(siniflar):
            aci += 180
        return aci % 360
    except Exception:  # yön bulunamazsa fotoğraf olduğu gibi okunur
        return 0


def rapidocr_oku(gri: np.ndarray) -> list[Satir]:
    # Ayarlar motorda kalıcıdır (yön bulma yalnız algılama ister); bu yüzden üçü de açıkça verilir.
    motor = _rapidocr()
    sonuc = motor(_metin_bulma_boyu(motor, gri), use_det=True, use_cls=True, use_rec=True)
    if sonuc.boxes is None:
        return []
    return _satirlara_grupla(list(zip(sonuc.boxes, sonuc.txts, sonuc.scores)))


def tesseract_oku(gri: np.ndarray) -> list[Satir]:
    try:
        import pytesseract
    except ImportError as e:
        raise MotorYok("pytesseract kurulu değil: pip install pytesseract") from e
    try:
        veri = pytesseract.image_to_data(
            gri, lang="tur", config="--psm 6", output_type=pytesseract.Output.DICT
        )
    except pytesseract.TesseractNotFoundError as e:
        raise MotorYok("Tesseract programı bulunamadı (docs/KULLANIM.md içindeki kurulum adımına bak)") from e
    satirlar: dict[tuple, list[tuple[str, float]]] = {}
    for i, kelime in enumerate(veri["text"]):
        if not kelime.strip():
            continue
        anahtar = (veri["block_num"][i], veri["par_num"][i], veri["line_num"][i])
        satirlar.setdefault(anahtar, []).append((kelime, max(float(veri["conf"][i]), 0) / 100))
    return [Satir(" ".join(k for k, _ in v), min(g for _, g in v)) for _, v in sorted(satirlar.items())]


MOTORLAR = {"rapidocr": rapidocr_oku, "tesseract": tesseract_oku}
# Fotoğrafın yönünü bulabilen motorlar. Tesseract'ta yön bulma yok; fotoğraf olduğu gibi okunur.
YON_BULUCULAR = {"rapidocr": rapidocr_yon}
