"""Fotoğraftan fişe: önişleme, OCR, ayrıştırma."""

import time
from dataclasses import dataclass

from . import goruntu, motor
from .ayristir import OkunanFis, ayristir


@dataclass
class OkumaSonucu:
    fis: OkunanFis
    ham_satirlar: list[str]
    sure_sn: float
    motor: str


def fis_oku(veri: bytes, motor_adi: str = "rapidocr") -> OkumaSonucu:
    if motor_adi not in motor.MOTORLAR:
        raise ValueError(f"bilinmeyen OCR motoru: {motor_adi} ({', '.join(motor.MOTORLAR)})")
    basla = time.perf_counter()
    gri = goruntu.hazirla(veri, motor.YON_BULUCULAR.get(motor_adi))
    satirlar = motor.MOTORLAR[motor_adi](gri)
    fis = ayristir([s.metin for s in satirlar], [s.guven for s in satirlar])
    return OkumaSonucu(fis, [s.metin for s in satirlar], round(time.perf_counter() - basla, 2), motor_adi)
