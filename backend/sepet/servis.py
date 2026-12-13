"""Veritabanı ile hesap çekirdeği (endeks.py) arasındaki ince katman.
API ve komut satırı aynı fonksiyonları kullanır."""

import difflib
import unicodedata
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import endeks
from .endeks import Ay, Gozlem
from .modeller import FiyatGozlemi, Fis, FisSatiri, IzlenenUrun, Magaza, ResmiGozlem, ResmiSeri, Urun
from .toplayici import KAYNAKLAR


@dataclass(frozen=True)
class SatirGirdi:
    urun: str
    birim: str
    adet: float
    paket_miktari: float
    tutar: float
    kategori: str | None = None


def urun_bul_ya_da_yap(s: Session, ad: str, birim: str, kategori: str | None = None) -> Urun:
    urun = s.scalar(select(Urun).where(Urun.ad == ad))
    if urun is None:
        urun = Urun(ad=ad, birim=birim, kategori=kategori)
        s.add(urun)
        s.flush()
    elif urun.birim != birim:
        # Aynı ürün farklı birimle girilirse birim fiyatlar karşılaştırılamaz.
        raise ValueError(f"'{ad}' daha önce '{urun.birim}' birimiyle kaydedildi, '{birim}' verildi")
    return urun


def _katla(ad: str) -> str:
    ad = ad.replace("İ", "I").replace("ı", "i").upper()
    ad = "".join(c for c in unicodedata.normalize("NFKD", ad) if not unicodedata.combining(c))
    return " ".join(ad.replace(".", " ").split())


def urun_eslestir(s: Session, ad: str, birim: str | None = None, esik: float = 0.85) -> str | None:
    """Fişten okunan ada en çok benzeyen kayıtlı ürünün adı. Endeks ürünleri adından tanıdığı için
    'SÜT TAM YAĞLI 1 L' her fişte aynı ada bağlanmalı. Büyük/küçük harf ve Türkçe harf farkı
    (İ/I, Ğ/G) yok sayılır. Yeterince benzeyen yoksa None."""
    hedef = _katla(ad)
    en_iyi, en_iyi_oran = None, esik
    for urun in s.scalars(select(Urun)):
        if birim and urun.birim != birim:
            continue
        oran = difflib.SequenceMatcher(None, hedef, _katla(urun.ad)).ratio()
        if oran > en_iyi_oran or (oran == en_iyi_oran and en_iyi is None):
            en_iyi, en_iyi_oran = urun.ad, oran
    return en_iyi


def magaza_bul_ya_da_yap(s: Session, zincir: str, sube: str = "") -> Magaza:
    magaza = s.scalar(select(Magaza).where(Magaza.zincir == zincir, Magaza.sube == sube))
    if magaza is None:
        magaza = Magaza(zincir=zincir, sube=sube)
        s.add(magaza)
        s.flush()
    return magaza


def fis_ekle(
    s: Session, tarih: date, zincir: str | None, sube: str, satirlar: list[SatirGirdi], kaynak: str = "manuel"
) -> Fis:
    if not satirlar:
        raise ValueError("fişte en az bir satır olmalı")
    magaza = magaza_bul_ya_da_yap(s, zincir, sube) if zincir else None
    fis = Fis(tarih=tarih, magaza=magaza, kaynak=kaynak)
    for sat in satirlar:
        urun = urun_bul_ya_da_yap(s, sat.urun, sat.birim, sat.kategori)
        fis.satirlar.append(FisSatiri(urun=urun, adet=sat.adet, paket_miktari=sat.paket_miktari, tutar=sat.tutar))
    s.add(fis)
    s.flush()
    return fis


def ayni_fis_var_mi(s: Session, tarih: date, zincir: str | None, sube: str, satirlar: list[SatirGirdi]) -> bool:
    """Aynı gün, aynı mağazada, aynı ürün ve tutarlarla bir fiş zaten kayıtlıysa True.
    Aynı CSV'yi iki kez yüklemek harcama ağırlıklarını ikiye katlardı; bunu önlemek için."""
    magaza = s.scalar(select(Magaza).where(Magaza.zincir == zincir, Magaza.sube == sube)) if zincir else None
    if zincir and magaza is None:
        return False
    q = select(Fis).where(Fis.tarih == tarih)
    q = q.where(Fis.magaza_id == magaza.id) if magaza else q.where(Fis.magaza_id.is_(None))
    aranan = sorted((x.urun, round(float(x.tutar), 2)) for x in satirlar)
    for fis in s.scalars(q):
        if sorted((st.urun.ad, round(float(st.tutar), 2)) for st in fis.satirlar) == aranan:
            return True
    return False


def gozlemleri_yukle(s: Session) -> list[Gozlem]:
    rows = s.execute(
        select(FisSatiri.urun_id, Fis.tarih, FisSatiri.tutar, FisSatiri.adet, FisSatiri.paket_miktari).join(Fis)
    )
    return [
        Gozlem(u, t, endeks.birim_fiyat(float(tutar), float(adet), float(paket)), float(tutar))
        for u, t, tutar, adet, paket in rows
    ]


def resmi_seri_yaz(s: Session, kod: str, ad: str, kaynak: str, degerler: dict[Ay, float]) -> int:
    """Seriyi ekler ya da günceller. Yeniden çalıştırmak güvenlidir (aynı ay üzerine yazar)."""
    s.merge(ResmiSeri(kod=kod, ad=ad, kaynak=kaynak))
    for (yil, ay), deger in degerler.items():
        s.merge(ResmiGozlem(seri_kod=kod, ay=date(yil, ay, 1), deger=deger))
    s.flush()
    return len(degerler)


def resmi_seri_oku(s: Session, kod: str) -> dict[Ay, float]:
    rows = s.execute(select(ResmiGozlem.ay, ResmiGozlem.deger).where(ResmiGozlem.seri_kod == kod))
    return {(a.year, a.month): float(d) for a, d in rows}


def _yuvarla(x: float | None) -> float | None:
    return None if x is None else round(x, 2)


def karsilastirma(s: Session, seri_kod: str | None, en_cok_tasima: int = 3) -> list[dict]:
    """Kişisel endeks ve (varsa) resmî seri, ikisi de kişisel serinin ilk ayı = 100."""
    kisisel = endeks.kisisel_endeks(gozlemleri_yukle(s), en_cok_tasima=en_cok_tasima)
    resmi: dict[Ay, float] = {}
    if seri_kod and kisisel:
        ham = resmi_seri_oku(s, seri_kod)
        baz = kisisel[0].ay
        if baz in ham:
            resmi = endeks.yeniden_bazla(ham, baz)

    kisisel_yillik = endeks.yillik_degisim({n.ay: n.endeks for n in kisisel})
    resmi_yillik = endeks.yillik_degisim(resmi)

    satirlar = []
    for n in kisisel:
        r = resmi.get(n.ay)
        r_onceki = resmi.get(satirlar[-1]["ay_tuple"]) if satirlar else None
        satirlar.append(
            {
                "ay_tuple": n.ay,
                "ay": f"{n.ay[0]}-{n.ay[1]:02d}",
                "kisisel_endeks": round(n.endeks, 2),
                "kisisel_aylik_yuzde": None if n.aylik_degisim is None else round(n.aylik_degisim, 2),
                "kapsama": round(n.kapsama, 3),
                "resmi_endeks": None if r is None else round(r, 2),
                "resmi_aylik_yuzde": None if (r is None or not r_onceki) else round((r / r_onceki - 1) * 100, 2),
                "kisisel_yillik_yuzde": _yuvarla(kisisel_yillik.get(n.ay)),
                "resmi_yillik_yuzde": _yuvarla(resmi_yillik.get(n.ay)),
            }
        )
    for sat in satirlar:
        del sat["ay_tuple"]
    return satirlar


# --- Dış fiyat serileri (raf, hal) ---------------------------------------


def izlenen_ekle(s: Session, kaynak: str, dis_kimlik: str, ad: str, birim: str, paket_miktari: float = 1) -> IzlenenUrun:
    if kaynak not in KAYNAKLAR:
        raise ValueError(f"bilinmeyen kaynak: {kaynak}")
    var = s.scalar(select(IzlenenUrun).where(IzlenenUrun.kaynak == kaynak, IzlenenUrun.dis_kimlik == dis_kimlik))
    if var is not None:
        raise ValueError(f"zaten izleniyor: {var.ad}")
    u = IzlenenUrun(kaynak=kaynak, dis_kimlik=dis_kimlik, ad=ad, birim=birim, paket_miktari=paket_miktari)
    s.add(u)
    s.flush()
    return u


def izlenenler(s: Session, kaynak: str | None = None) -> list[IzlenenUrun]:
    q = select(IzlenenUrun).order_by(IzlenenUrun.kaynak, IzlenenUrun.ad)
    if kaynak:
        q = q.where(IzlenenUrun.kaynak == kaynak)
    return list(s.scalars(q))


def fiyat_yaz(s: Session, izlenen: IzlenenUrun, tarih: date, fiyat: float) -> None:
    """Aynı gün için yeniden yazmak güvenlidir (üzerine yazar)."""
    birim = fiyat / float(izlenen.paket_miktari)
    s.merge(FiyatGozlemi(izlenen_id=izlenen.id, tarih=tarih, fiyat=round(fiyat, 2), birim_fiyat=round(birim, 4)))


def bugun_okundu_mu(s: Session, izlenen_id: int, tarih: date) -> bool:
    return s.get(FiyatGozlemi, (izlenen_id, tarih)) is not None


AZ_URUN = 5  # bundan az ürünlü seri genel fiyat hareketini temsil etmez


def veri_uyarilari(urun_sayisi: int, aylar: list[dict]) -> list[str]:
    """Bir serinin neden güvenilir olmayabileceğini açıkça söyler. Boş liste: uyarı yok."""
    uyarilar = []
    if urun_sayisi < AZ_URUN:
        uyarilar.append(f"Yalnız {urun_sayisi} ürün var; bu seri genel fiyat hareketini temsil etmez.")
    if len(aylar) < 2:
        uyarilar.append("Henüz iki ay yok; değişim hesaplanamaz.")
    dusuk = [a["ay"] for a in aylar if a["kapsama"] < 0.5]
    if dusuk:
        uyarilar.append(
            f"{len(dusuk)} ayda ürünlerin yarısından azının o ay fiyatı var ({', '.join(dusuk)}); "
            "bu aylardaki değişim büyük ölçüde önceki aylardan taşınan fiyatlara dayanır."
        )
    return uyarilar


def dis_seri(s: Session, kaynak: str, baz: Ay | None = None, en_cok_tasima: int = 3) -> dict:
    """Bir dış kaynağın aylık endeksi. Ürünler EŞİT ağırlıklıdır (kullanıcının
    harcama payları değil); bu yüzden kişisel endeksle aynı şey değildir.
    `baz` verilir ve seride varsa o ay = 100 olacak şekilde yeniden bazlanır."""
    bilgi = KAYNAKLAR[kaynak]
    rows = s.execute(
        select(FiyatGozlemi.izlenen_id, FiyatGozlemi.tarih, FiyatGozlemi.birim_fiyat)
        .join(IzlenenUrun)
        .where(IzlenenUrun.kaynak == kaynak)
    ).all()
    gozlemler = [Gozlem(i, t, float(b), 1.0) for i, t, b in rows]
    urunler = {g.urun_id for g in gozlemler}
    agirlik = {u: 1 / len(urunler) for u in urunler} if urunler else {}
    noktalar = endeks.kisisel_endeks(gozlemler, agirlik, en_cok_tasima) if gozlemler else []
    ham = {n.ay: n.endeks for n in noktalar}
    bazlandi = bool(baz and baz in ham)
    seri = endeks.yeniden_bazla(ham, baz) if bazlandi else ham
    yillik = endeks.yillik_degisim(seri)
    aylar = []
    for n in noktalar:
        aylar.append(
            {
                "ay": f"{n.ay[0]}-{n.ay[1]:02d}",
                "endeks": round(seri[n.ay], 2),
                "aylik_yuzde": None if n.aylik_degisim is None else round(n.aylik_degisim, 2),
                "yillik_yuzde": _yuvarla(yillik.get(n.ay)),
                "kapsama": round(n.kapsama, 3),
            }
        )
    return {
        "kaynak": kaynak,
        "ad": bilgi["ad"],
        "tur": bilgi["tur"],
        "not": bilgi["not"],
        "agirlik": "eşit ağırlıklı",
        "urun_sayisi": len(urunler),
        "gozlem_sayisi": len(gozlemler),
        "baz": f"{baz[0]}-{baz[1]:02d} = 100" if bazlandi else "serinin ilk ayı = 100",
        "uyarilar": veri_uyarilari(len(urunler), aylar),
        "aylar": aylar,
    }


def dis_seriler(s: Session, en_cok_tasima: int = 3) -> list[dict]:
    """Veri olan her dış kaynağın serisi; kişisel serinin ilk ayına bazlanır (mümkünse)."""
    kisisel = endeks.kisisel_endeks(gozlemleri_yukle(s), en_cok_tasima=en_cok_tasima)
    baz = kisisel[0].ay if kisisel else None
    sonuc = []
    for kaynak in KAYNAKLAR:
        seri = dis_seri(s, kaynak, baz, en_cok_tasima)
        if seri["gozlem_sayisi"]:
            sonuc.append(seri)
    return sonuc
