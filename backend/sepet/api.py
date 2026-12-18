import threading
import time
from collections import defaultdict, deque
from datetime import date
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import bellek, hesap, iceaktar, servis
from .ayarlar import ayarlar
from .modeller import Fis, Kullanici, ResmiSeri
from .veritabani import oturum

bellek.havuzlari_sinirla()

app = FastAPI(title="Crumb", version="0.4.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[k.strip() for k in ayarlar.cors_kaynaklari.split(",") if k.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.exception_handler(Exception)
async def beklenmeyen_hata(istek: Request, hata: Exception) -> JSONResponse:
    """Beklenmeyen bir hata düz metin yerine JSON döner. Böylece panel bunu "sunucuya ulaşılamadı"
    sanmaz, hatanın adını gösterir. Ayrıntısı (traceback) yine arka ucun penceresine yazılır."""
    return JSONResponse(
        status_code=500,
        content={"detail": f"Sunucuda beklenmeyen hata ({type(hata).__name__}). Ayrıntı arka uç penceresinde."},
    )


EN_BUYUK_FOTOGRAF = 15 * 1024 * 1024
EN_BUYUK_CSV = 5 * 1024 * 1024


# --- Hesap ----------------------------------------------------------------

def _anahtar(authorization: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip() or None
    return None


def giris_yapan(
    authorization: Annotated[str | None, Header()] = None, s: Session = Depends(oturum)
) -> Kullanici:
    """Her kişisel uçta kullanılır: `Authorization: Bearer <anahtar>` yoksa ya da geçersizse 401."""
    anahtar = _anahtar(authorization)
    k = hesap.anahtar_dogrula(s, anahtar) if anahtar else None
    if k is None:
        raise HTTPException(401, "Giriş gerekli.", headers={"WWW-Authenticate": "Bearer"})
    return k


Kisi = Annotated[Kullanici, Depends(giris_yapan)]

# Parola denemesi sınırı: aynı kullanıcı adıyla 15 dakikada 5 yanlış denemeden sonra bekletilir.
# Bellekte tutulur; sunucu yeniden başlayınca sıfırlanır. Ev ağında çalışan bir uygulama için yeterli.
DENEME_SINIRI, DENEME_PENCERESI_SN = 5, 15 * 60
_yanlis_denemeler: dict[str, deque[float]] = defaultdict(deque)


def _deneme_kontrol(ad: str) -> None:
    simdi = time.monotonic()
    q = _yanlis_denemeler[hesap.ad_duzelt(ad)]
    while q and simdi - q[0] > DENEME_PENCERESI_SN:
        q.popleft()
    if len(q) >= DENEME_SINIRI:
        raise HTTPException(429, "Çok fazla yanlış deneme. 15 dakika sonra yeniden dene.")


class HesapIstek(BaseModel):
    ad: str = Field(min_length=1, max_length=60)
    parola: str = Field(min_length=1, max_length=200)


class ParolaIstek(BaseModel):
    eski: str = Field(max_length=200)
    yeni: str = Field(max_length=200)


@app.post("/hesap/kayit", status_code=201)
def kayit(istek: HesapIstek, s: Session = Depends(oturum)) -> dict:
    if not ayarlar.kayit_acik:
        raise HTTPException(403, "Yeni hesap açma kapalı. Hesabı bilgisayarda açtır: sepet kullanici-ekle <ad>")
    try:
        hesap.kullanici_olustur(s, istek.ad, istek.parola)
        k, anahtar = hesap.giris(s, istek.ad, istek.parola)
    except hesap.HesapHatasi as e:
        s.rollback()
        raise HTTPException(422, str(e)) from e
    s.commit()
    return {"ad": k.ad, "anahtar": anahtar}


@app.post("/hesap/giris")
def giris(istek: HesapIstek, s: Session = Depends(oturum)) -> dict:
    _deneme_kontrol(istek.ad)
    try:
        k, anahtar = hesap.giris(s, istek.ad, istek.parola)
    except hesap.HesapHatasi as e:
        _yanlis_denemeler[hesap.ad_duzelt(istek.ad)].append(time.monotonic())
        raise HTTPException(401, str(e)) from e
    _yanlis_denemeler.pop(k.ad, None)
    s.commit()
    return {"ad": k.ad, "anahtar": anahtar}


@app.post("/hesap/cikis", status_code=204)
def cikis(authorization: Annotated[str | None, Header()] = None, s: Session = Depends(oturum)) -> Response:
    anahtar = _anahtar(authorization)
    if anahtar:
        hesap.cikis(s, anahtar)
        s.commit()
    return Response(status_code=204)


@app.get("/hesap/ben")
def ben(kisi: Kisi, s: Session = Depends(oturum)) -> dict:
    fis_sayisi = s.scalar(select(func.count()).select_from(Fis).where(Fis.kullanici_id == kisi.id))
    return {"ad": kisi.ad, "olusturma": kisi.olusturma.isoformat() if kisi.olusturma else None, "fis_sayisi": fis_sayisi}


@app.post("/hesap/parola", status_code=204)
def parola(istek: ParolaIstek, kisi: Kisi, s: Session = Depends(oturum)) -> Response:
    try:
        hesap.parola_degistir(s, kisi, istek.eski, istek.yeni)
    except hesap.HesapHatasi as e:
        raise HTTPException(422, str(e)) from e
    s.commit()
    return Response(status_code=204)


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
def urunler(kisi: Kisi, s: Session = Depends(oturum)) -> list[dict]:
    """Kişinin daha önce aldığı ürünler (giriş formunda öneri için)."""
    return [{"id": u.id, "ad": u.ad, "birim": u.birim, "kategori": u.kategori} for u in servis.urunler(s, kisi.id)]


@app.post("/fisler", status_code=201)
def fis_ekle(istek: FisIstek, kisi: Kisi, s: Session = Depends(oturum)) -> dict:
    satirlar = istek.girdiler()
    if not istek.tekrar and servis.ayni_fis_var_mi(s, istek.tarih, istek.zincir, istek.sube, satirlar, kisi.id):
        raise HTTPException(409, "Bu fiş zaten kayıtlı (aynı gün, mağaza, ürün ve tutar). Gerçekten iki kez aldıysan yine de kaydet.")
    try:
        fis = servis.fis_ekle(s, istek.tarih, istek.zincir, istek.sube, satirlar, kaynak=istek.kaynak, kullanici_id=kisi.id)
    except ValueError as e:
        s.rollback()
        raise HTTPException(422, str(e)) from e
    s.commit()
    return {"id": fis.id, "satir_sayisi": len(fis.satirlar)}


@app.get("/fisler")
def fis_gecmisi(
    kisi: Kisi,
    ay: Annotated[str | None, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")] = None,
    sinir: Annotated[int, Query(ge=1, le=200)] = 50,
    atla: Annotated[int, Query(ge=0)] = 0,
    s: Session = Depends(oturum),
) -> dict:
    """Kişinin girdiği fişler, en yeni alışveriş önce; satırlarıyla birlikte."""
    return servis.fis_gecmisi(s, kisi.id, ay, sinir, atla)


@app.delete("/fisler/{fis_id}", status_code=204)
def fis_sil(fis_id: int, kisi: Kisi, s: Session = Depends(oturum)) -> Response:
    # Başkasının fişi de "bulunamadı" döner; fişin var olup olmadığı belli edilmez.
    if not servis.fis_sil(s, kisi.id, fis_id):
        raise HTTPException(404, "Fiş bulunamadı.")
    s.commit()
    return Response(status_code=204)


@app.get("/fisler/disa-aktar")
def disa_aktar(kisi: Kisi, s: Session = Depends(oturum)) -> Response:
    """Kişinin bütün fişleri tek CSV'de (şablon biçimi): yedek almak ya da Excel'de incelemek için."""
    metin = servis.kisinin_csv_metni(s, kisi.id)
    return Response(
        ("\ufeff" + metin).encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="sepet_{kisi.ad}_{date.today():%Y-%m-%d}.csv"'},
    )


@app.post("/fis-yukle")
def fis_yukle(
    kisi: Kisi,
    dosya: UploadFile = File(...),
    kuru: Annotated[bool, Form()] = False,
    tekrar: Annotated[bool, Form()] = False,
    s: Session = Depends(oturum),
) -> dict:
    """Şablon CSV'sini yükler. `kuru` ise yalnız denetler ve özetler, hiçbir şey yazmaz.
    Komut satırındaki `sepet fis-yukle` ile aynı kurallar: hepsi ya yüklenir ya hiçbiri."""
    ham = dosya.file.read(EN_BUYUK_CSV + 1)
    if len(ham) > EN_BUYUK_CSV:
        raise HTTPException(413, "Dosya 5 MB'tan büyük.")
    try:
        fisler = iceaktar.fis_csv_metinden(iceaktar.metni_coz(ham), dosya.filename or "dosya")
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    tarihler = [t for t, _, _ in fisler]
    ozet = {
        "fis_sayisi": len(fisler),
        "satir_sayisi": sum(len(v) for v in fisler.values()),
        "urun_sayisi": len({x.urun for v in fisler.values() for x in v}),
        "ilk_tarih": min(tarihler).isoformat(),
        "son_tarih": max(tarihler).isoformat(),
        "uyarilar": iceaktar.fis_denetle(fisler),
        "kuru": kuru,
        "yuklenen": 0,
        "atlanan": 0,
    }
    for (tarih, zincir, sube), satirlar in sorted(fisler.items()):
        if not tekrar and servis.ayni_fis_var_mi(s, tarih, zincir or None, sube, satirlar, kisi.id):
            ozet["atlanan"] += 1
            continue
        if kuru:
            ozet["yuklenen"] += 1
            continue
        try:
            servis.fis_ekle(s, tarih, zincir or None, sube, satirlar, kaynak="csv", kullanici_id=kisi.id)
        except ValueError as e:
            s.rollback()
            raise HTTPException(422, f"{tarih} tarihli fiş: {e}. Hiçbir fiş yüklenmedi.") from e
        ozet["yuklenen"] += 1
    if kuru:
        s.rollback()
    else:
        s.commit()
    return ozet


# Aynı anda tek fiş okunur. Okuma birkaç yüz MB bellek ister; iki okuma üst üste binerse küçük
# bir sunucunun belleği yetmez.
_okuma_kilidi = threading.Lock()


@app.post("/fis-oku")
def fis_oku(kisi: Kisi, foto: UploadFile = File(...), s: Session = Depends(oturum)) -> dict:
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
        with _okuma_kilidi:
            try:
                sonuc = okuyucu.fis_oku(veri, ayarlar.ocr_motoru)
            finally:
                del veri
                bellek.geri_ver()
    except goruntu.GoruntuHatasi as e:
        raise HTTPException(422, str(e)) from e
    except motor.MotorYok as e:
        raise HTTPException(503, str(e)) from e
    fis = sonuc.fis
    satirlar = []
    for sat in fis.satirlar:
        kayitli = servis.urun_eslestir(s, sat.urun, sat.birim, kullanici_id=kisi.id)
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
def fis_csv(istek: FisIstek, kisi: Kisi) -> Response:
    """Onaylanan fişi şablon biçiminde CSV olarak döndürür (Excel ve `sepet fis-yukle` okur)."""
    metin = iceaktar.fis_csv_metni(istek.tarih, istek.zincir, istek.sube, istek.girdiler())
    ad = f"fis_{istek.tarih:%Y-%m-%d}.csv"
    return Response(
        ("\ufeff" + metin).encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{ad}"'},
    )


@app.get("/endeks")
def endeks(kisi: Kisi, seri: str | None = None, s: Session = Depends(oturum)) -> dict:
    """Kişisel endeks ve resmî gıda endeksi, ikisi de ilk ay = 100."""
    kod = seri or ayarlar.gida_seri_kodu
    kayit = s.get(ResmiSeri, kod) if kod else None
    return {
        "resmi_seri": kod,
        "resmi_ad": kayit.ad if kayit else None,
        "resmi_kaynak": kayit.kaynak if kayit else None,
        "aylar": servis.karsilastirma(s, kod, ayarlar.en_cok_tasima_ay, kullanici_id=kisi.id),
    }


@app.get("/pano")
def pano(
    kisi: Kisi,
    donem: Literal["tum", "yil"] = "tum",
    seri: str | None = None,
    s: Session = Depends(oturum),
) -> dict:
    """Panonun bütün verisi: özet, kişisel ve resmî seri, aylık harcama, kategori kırılımı,
    en çok artan ve düşen ürünler, az veri uyarıları. `donem=yil` son 13 ayı (aynı aydan aynı aya) alır."""
    return servis.pano_verisi(s, kisi.id, seri or ayarlar.gida_seri_kodu, donem, ayarlar.en_cok_tasima_ay)


@app.get("/seriler")
def seriler(kisi: Kisi, s: Session = Depends(oturum)) -> list[dict]:
    """Raf ve hal fiyatı serileri. Kişisel endeksten ayrıdır; her biri kaynağı,
    ağırlık yöntemi ve kapsamıyla gelir. Mümkünse kişinin serisinin ilk ayı = 100."""
    return servis.dis_seriler(s, ayarlar.en_cok_tasima_ay, kullanici_id=kisi.id)


# --- Crumb özellikleri ------------------------------------------------------


@app.get("/gizli-zam")
def gizli_zam(kisi: Kisi, s: Session = Depends(oturum)) -> dict:
    """Paketi küçülüp fiyatı aynı kalan (ya da daha az düşen) ürünler, fişlerindeki paket içeriğinden."""
    return servis.gizli_zam(s, kisi.id)


@app.get("/tasarruf")
def tasarruf(kisi: Kisi, gun: Annotated[int, Query(ge=7, le=400)] = 90, s: Session = Depends(oturum)) -> dict:
    """Nerede daha ucuzdu: son `gun` gündeki alımların, kendi diğer marketlerindeki ve
    ŞOK / Open Prices raf fiyatlarındaki karşılığı. Hal fiyatı yalnız toptan referans olarak gelir."""
    return servis.tasarruf(s, kisi.id, gun)


class EslesmeIstek(BaseModel):
    urun_id: int
    # Boş: bu ürünü hiçbir dış ürünle karşılaştırma.
    izlenen_id: int | None = None


@app.put("/eslesmeler", status_code=204)
def eslesme_yaz(istek: EslesmeIstek, kisi: Kisi, s: Session = Depends(oturum)) -> Response:
    """Bir ürünün dış ürün eşleşmesini elle düzeltir."""
    try:
        servis.eslesme_yaz(s, kisi.id, istek.urun_id, istek.izlenen_id)
    except LookupError as e:
        raise HTTPException(404, str(e)) from e
    s.commit()
    return Response(status_code=204)


@app.delete("/eslesmeler/{urun_id}", status_code=204)
def eslesme_sil(urun_id: int, kisi: Kisi, s: Session = Depends(oturum)) -> Response:
    """Elle eşleşmeyi kaldırır; ürün yeniden adından otomatik eşleşir."""
    if not servis.eslesme_sil(s, kisi.id, urun_id):
        raise HTTPException(404, "Elle eşleşme yok.")
    s.commit()
    return Response(status_code=204)


@app.get("/liste/oneriler")
def liste_onerileri(kisi: Kisi, s: Session = Depends(oturum)) -> dict:
    """Alma zamanı gelen ve sık alınan ürünler, her zamanki miktar ve tahmini tutarla."""
    return servis.liste_onerileri(s, kisi.id)


class ListeKalemi(BaseModel):
    ad: str = Field(min_length=1, max_length=120)
    adet: float | None = Field(default=None, gt=0, le=1000, description="Paket sayısı; boşsa her zamanki miktar")


class ListeIstek(BaseModel):
    kalemler: list[ListeKalemi] = Field(max_length=200)


@app.post("/liste/tahmin")
def liste_tahmini(istek: ListeIstek, kisi: Kisi, s: Session = Depends(oturum)) -> dict:
    """Listenin tahmini tutarı. Liste telefonda tutulur; burada saklanmaz."""
    return servis.liste_tahmini(s, kisi.id, [k.model_dump() for k in istek.kalemler])


class ButceIstek(BaseModel):
    # Boş: bütçeyi kaldır.
    aylik_sinir: float | None = Field(default=None, gt=0, le=10_000_000)


@app.get("/butce")
def butce(kisi: Kisi, s: Session = Depends(oturum)) -> dict:
    """Bu ayın harcaması, ay sonu tahmini ve (sınır konduysa) aşım uyarısı."""
    return servis.butce_durumu(s, kisi.id)


@app.put("/butce")
def butce_yaz(istek: ButceIstek, kisi: Kisi, s: Session = Depends(oturum)) -> dict:
    servis.butce_yaz(s, kisi.id, istek.aylik_sinir)
    s.commit()
    return servis.butce_durumu(s, kisi.id)
