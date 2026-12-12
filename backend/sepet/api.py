from datetime import date
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import servis
from .ayarlar import ayarlar
from .modeller import ResmiSeri, Urun
from .veritabani import oturum

app = FastAPI(title="Sepet Takip", version="0.2.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["*"], allow_headers=["*"])


class SatirIstek(BaseModel):
    urun: str = Field(min_length=1, max_length=120)
    birim: Literal["kg", "l", "adet"]
    kategori: str | None = None
    adet: float = Field(gt=0)
    paket_miktari: float = Field(gt=0, description="Bir paketin içeriği, birim cinsinden (0,5 kg için 0.5)")
    tutar: float = Field(ge=0, description="Satırın toplam tutarı, TL")


class FisIstek(BaseModel):
    tarih: date
    zincir: str | None = None
    sube: str = ""
    satirlar: list[SatirIstek] = Field(min_length=1)


@app.get("/saglik")
def saglik() -> dict:
    return {"durum": "ok"}


@app.get("/urunler")
def urunler(s: Session = Depends(oturum)) -> list[dict]:
    return [{"id": u.id, "ad": u.ad, "birim": u.birim, "kategori": u.kategori} for u in s.scalars(select(Urun).order_by(Urun.ad))]


@app.post("/fisler", status_code=201)
def fis_ekle(istek: FisIstek, s: Session = Depends(oturum)) -> dict:
    try:
        fis = servis.fis_ekle(
            s, istek.tarih, istek.zincir, istek.sube, [servis.SatirGirdi(**sat.model_dump()) for sat in istek.satirlar]
        )
    except ValueError as e:
        s.rollback()
        raise HTTPException(422, str(e)) from e
    s.commit()
    return {"id": fis.id, "satir_sayisi": len(fis.satirlar)}


@app.get("/endeks")
def endeks(seri: str | None = None, s: Session = Depends(oturum)) -> dict:
    """Kişisel endeks ve resmî gıda endeksi, ikisi de ilk ay = 100."""
    kod = seri or ayarlar.gida_seri_kodu
    kayit = s.get(ResmiSeri, kod) if kod else None
    return {
        "resmi_seri": kod,
        "resmi_ad": kayit.ad if kayit else None,
        "resmi_kaynak": kayit.kaynak if kayit else None,
        "aylar": servis.karsilastirma(s, kod, ayarlar.en_cok_tasima_ay),
    }


@app.get("/seriler")
def seriler(s: Session = Depends(oturum)) -> list[dict]:
    """Raf ve hal fiyatı serileri. Kişisel endeksten ayrıdır; her biri kaynağı,
    ağırlık yöntemi ve kapsamıyla gelir. Mümkünse kişisel serinin ilk ayı = 100."""
    return servis.dis_seriler(s, ayarlar.en_cok_tasima_ay)
