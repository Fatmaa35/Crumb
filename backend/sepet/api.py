from datetime import date
from typing import Literal

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import iceaktar, servis
from .ayarlar import ayarlar
from .modeller import ResmiSeri, Urun
from .veritabani import oturum

app = FastAPI(title="Sepet Takip", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[k.strip() for k in ayarlar.cors_kaynaklari.split(",") if k.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

EN_BUYUK_FOTOGRAF = 15 * 1024 * 1024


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
    kaynak: Literal["manuel", "kamera"] = "manuel"
    # Aynı gün, mağaza, ürün ve tutarlarla kayıtlı fiş varsa 409 döner; gerçekten iki kez alındıysa True.
    tekrar: bool = False

    def girdiler(self) -> list[servis.SatirGirdi]:
        return [servis.SatirGirdi(**sat.model_dump()) for sat in self.satirlar]


@app.get("/saglik")
def saglik() -> dict:
    return {"durum": "ok"}


@app.get("/urunler")
def urunler(s: Session = Depends(oturum)) -> list[dict]:
    return [{"id": u.id, "ad": u.ad, "birim": u.birim, "kategori": u.kategori} for u in s.scalars(select(Urun).order_by(Urun.ad))]


@app.post("/fisler", status_code=201)
def fis_ekle(istek: FisIstek, s: Session = Depends(oturum)) -> dict:
    satirlar = istek.girdiler()
    if not istek.tekrar and servis.ayni_fis_var_mi(s, istek.tarih, istek.zincir, istek.sube, satirlar):
        raise HTTPException(409, "Bu fiş zaten kayıtlı (aynı gün, mağaza, ürün ve tutar). Gerçekten iki kez aldıysan yine de kaydet.")
    try:
        fis = servis.fis_ekle(s, istek.tarih, istek.zincir, istek.sube, satirlar, kaynak=istek.kaynak)
    except ValueError as e:
        s.rollback()
        raise HTTPException(422, str(e)) from e
    s.commit()
    return {"id": fis.id, "satir_sayisi": len(fis.satirlar)}


@app.post("/fis-oku")
def fis_oku(foto: UploadFile = File(...), s: Session = Depends(oturum)) -> dict:
    """Fiş fotoğrafını okur ve satırları ONAY İÇİN döndürür; hiçbir şey kaydetmez.
    Fotoğraf bu bilgisayarda bellekte işlenir, diske yazılmaz ve başka bir yere gönderilmez."""
    veri = foto.file.read(EN_BUYUK_FOTOGRAF + 1)
    if len(veri) > EN_BUYUK_FOTOGRAF:
        raise HTTPException(413, "Fotoğraf 15 MB'tan büyük.")
    try:
        from .fis_okuma import goruntu, motor, okuyucu
    except ImportError as e:
        raise HTTPException(503, "Fiş okuma kurulu değil: backend klasöründe pip install -e '.[ocr]'") from e
    try:
        sonuc = okuyucu.fis_oku(veri, ayarlar.ocr_motoru)
    except goruntu.GoruntuHatasi as e:
        raise HTTPException(422, str(e)) from e
    except motor.MotorYok as e:
        raise HTTPException(503, str(e)) from e
    fis = sonuc.fis
    satirlar = []
    for sat in fis.satirlar:
        kayitli = servis.urun_eslestir(s, sat.urun, sat.birim)
        satirlar.append({
            "urun": kayitli or sat.urun,
            "okunan_ad": sat.urun,
            "kayitli_urun": kayitli is not None,
            "birim": sat.birim,
            "adet": sat.adet,
            "paket_miktari": sat.paket_miktari,
            "tutar": sat.tutar,
            "guven": round(sat.guven, 2),
            "uyarilar": sat.uyarilar,
        })
    toplam_tutuyor = fis.toplam_tutuyor
    return {
        "tarih": fis.tarih.isoformat() if fis.tarih else None,
        "zincir": fis.zincir,
        "satirlar": satirlar,
        "fis_toplami": fis.toplam,
        "satir_toplami": fis.hesaplanan_toplam,
        "toplam_tutuyor": toplam_tutuyor,
        # Satır toplamı fiş toplamından azsa fark büyük olasılıkla okunamayan bir satırın tutarıdır.
        "eksik_tutar": round(fis.toplam - fis.hesaplanan_toplam, 2) if toplam_tutuyor is False else None,
        "uyarilar": fis.uyarilar,
        "ham_metin": sonuc.ham_satirlar,
        "sure_sn": sonuc.sure_sn,
        "motor": sonuc.motor,
    }


@app.post("/fis-csv")
def fis_csv(istek: FisIstek) -> Response:
    """Onaylanan fişi şablon biçiminde CSV olarak döndürür (Excel ve `sepet fis-yukle` okur)."""
    metin = iceaktar.fis_csv_metni(istek.tarih, istek.zincir, istek.sube, istek.girdiler())
    ad = f"fis_{istek.tarih:%Y-%m-%d}.csv"
    return Response(
        ("\ufeff" + metin).encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{ad}"'},
    )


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
