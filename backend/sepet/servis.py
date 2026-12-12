"""Veritabanı ile hesap çekirdeği (endeks.py) arasındaki ince katman.
API ve komut satırı aynı fonksiyonları kullanır."""

from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import endeks
from .endeks import Ay, Gozlem
from .modeller import Fis, FisSatiri, Magaza, ResmiGozlem, ResmiSeri, Urun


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
