"""Veritabanı ile hesap çekirdeği (endeks.py, pano.py) arasındaki ince katman.
API ve komut satırı aynı fonksiyonları kullanır.

`kullanici_id` alan fonksiyonlarda bir sayı verilirse yalnız o kişinin fişleri kullanılır.
None yalnız komut satırı içindir ve bütün fişler demektir; API her zaman giriş yapan kişinin
kimliğini verir."""

import difflib
import unicodedata
from dataclasses import dataclass
from datetime import date

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from . import endeks, kategoriler, pano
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


def _urun_sorgusu(kullanici_id: int | None):
    """Ürünler; kullanıcı verilirse yalnız onun fişlerinde geçenler."""
    q = select(Urun)
    if kullanici_id is not None:
        alinan = select(FisSatiri.urun_id).join(Fis).where(Fis.kullanici_id == kullanici_id)
        q = q.where(Urun.id.in_(alinan))
    return q


def urunler(s: Session, kullanici_id: int | None = None) -> list[Urun]:
    return list(s.scalars(_urun_sorgusu(kullanici_id).order_by(Urun.ad)))


def urun_eslestir(
    s: Session, ad: str, birim: str | None = None, esik: float = 0.85, kullanici_id: int | None = None
) -> str | None:
    """Fişten okunan ada en çok benzeyen kayıtlı ürünün adı. Endeks ürünleri adından tanıdığı için
    'SÜT TAM YAĞLI 1 L' her fişte aynı ada bağlanmalı. Büyük/küçük harf ve Türkçe harf farkı
    (İ/I, Ğ/G) yok sayılır. Kullanıcı verilirse yalnız onun daha önce aldığı ürünlere bakılır.
    Yeterince benzeyen yoksa None."""
    hedef = _katla(ad)
    en_iyi, en_iyi_oran = None, esik
    for urun in s.scalars(_urun_sorgusu(kullanici_id)):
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
    s: Session,
    tarih: date,
    zincir: str | None,
    sube: str,
    satirlar: list[SatirGirdi],
    kaynak: str = "manuel",
    kullanici_id: int | None = None,
) -> Fis:
    if not satirlar:
        raise ValueError("fişte en az bir satır olmalı")
    magaza = magaza_bul_ya_da_yap(s, zincir, sube) if zincir else None
    fis = Fis(tarih=tarih, magaza=magaza, kaynak=kaynak, kullanici_id=kullanici_id)
    for sat in satirlar:
        urun = urun_bul_ya_da_yap(s, sat.urun, sat.birim, sat.kategori)
        fis.satirlar.append(FisSatiri(urun=urun, adet=sat.adet, paket_miktari=sat.paket_miktari, tutar=sat.tutar))
    s.add(fis)
    s.flush()
    return fis


def ayni_fis_var_mi(
    s: Session,
    tarih: date,
    zincir: str | None,
    sube: str,
    satirlar: list[SatirGirdi],
    kullanici_id: int | None = None,
) -> bool:
    """Aynı kişinin aynı gün, aynı mağazada, aynı ürün ve tutarlarla bir fişi zaten kayıtlıysa True.
    Aynı CSV'yi iki kez yüklemek harcama ağırlıklarını ikiye katlardı; bunu önlemek için.
    Başka birinin aynı fişi bu kişinin kaydını engellemez."""
    magaza = s.scalar(select(Magaza).where(Magaza.zincir == zincir, Magaza.sube == sube)) if zincir else None
    if zincir and magaza is None:
        return False
    q = select(Fis).where(Fis.tarih == tarih)
    q = q.where(Fis.kullanici_id.is_(None) if kullanici_id is None else Fis.kullanici_id == kullanici_id)
    q = q.where(Fis.magaza_id == magaza.id) if magaza else q.where(Fis.magaza_id.is_(None))
    aranan = sorted((x.urun, round(float(x.tutar), 2)) for x in satirlar)
    for fis in s.scalars(q):
        if sorted((st.urun.ad, round(float(st.tutar), 2)) for st in fis.satirlar) == aranan:
            return True
    return False


def gozlemleri_yukle(s: Session, kullanici_id: int | None = None) -> list[Gozlem]:
    q = select(FisSatiri.urun_id, Fis.tarih, FisSatiri.tutar, FisSatiri.adet, FisSatiri.paket_miktari).join(Fis)
    if kullanici_id is not None:
        q = q.where(Fis.kullanici_id == kullanici_id)
    rows = s.execute(q)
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


def karsilastirma(
    s: Session,
    seri_kod: str | None,
    en_cok_tasima: int = 3,
    kullanici_id: int | None = None,
    gozlemler: list[Gozlem] | None = None,
) -> list[dict]:
    """Kişisel endeks ve (varsa) resmî seri, ikisi de kişisel serinin ilk ayı = 100.
    `gozlemler` verilirse (ör. yalnız son bir yıl) veritabanından yeniden okunmaz."""
    if gozlemler is None:
        gozlemler = gozlemleri_yukle(s, kullanici_id)
    kisisel = endeks.kisisel_endeks(gozlemler, en_cok_tasima=en_cok_tasima)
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


def dis_seriler(s: Session, en_cok_tasima: int = 3, kullanici_id: int | None = None) -> list[dict]:
    """Veri olan her dış kaynağın serisi; kişisel serinin ilk ayına bazlanır (mümkünse)."""
    kisisel = endeks.kisisel_endeks(gozlemleri_yukle(s, kullanici_id), en_cok_tasima=en_cok_tasima)
    baz = kisisel[0].ay if kisisel else None
    sonuc = []
    for kaynak in KAYNAKLAR:
        seri = dis_seri(s, kaynak, baz, en_cok_tasima)
        if seri["gozlem_sayisi"]:
            sonuc.append(seri)
    return sonuc


# --- Kişisel geçmiş ve pano -----------------------------------------------


def _fis_ozeti(fis: Fis, satirlarla: bool = False) -> dict:
    toplam = sum(float(x.tutar) for x in fis.satirlar)
    d = {
        "id": fis.id,
        "tarih": fis.tarih.isoformat(),
        "zincir": fis.magaza.zincir if fis.magaza else None,
        "sube": fis.magaza.sube if fis.magaza else "",
        "kaynak": fis.kaynak,
        "eklenme": fis.eklenme.isoformat() if fis.eklenme else None,
        "satir_sayisi": len(fis.satirlar),
        "toplam": round(toplam, 2),
    }
    if satirlarla:
        d["satirlar"] = [
            {
                "urun": x.urun.ad,
                "birim": x.urun.birim,
                "kategori": kategoriler.kategori(x.urun.kategori, x.urun.ad)[0],
                "adet": float(x.adet),
                "paket_miktari": float(x.paket_miktari),
                "tutar": float(x.tutar),
                "birim_fiyat": round(endeks.birim_fiyat(float(x.tutar), float(x.adet), float(x.paket_miktari)), 2),
            }
            for x in fis.satirlar
        ]
    return d


def fis_gecmisi(s: Session, kullanici_id: int, ay: str | None = None, sinir: int = 50, atla: int = 0) -> dict:
    """Kişinin fişleri, en yeni alışveriş önce. `ay` 'YYYY-MM' ise yalnız o ay."""
    q = select(Fis).where(Fis.kullanici_id == kullanici_id)
    if ay:
        yil, a = (int(x) for x in ay.split("-"))
        bas = date(yil, a, 1)
        son = date(yil + 1, 1, 1) if a == 12 else date(yil, a + 1, 1)
        q = q.where(Fis.tarih >= bas, Fis.tarih < son)
    toplam = s.scalar(select(func.count()).select_from(q.subquery()))
    fisler = s.scalars(
        q.options(selectinload(Fis.satirlar).selectinload(FisSatiri.urun), selectinload(Fis.magaza))
        .order_by(Fis.tarih.desc(), Fis.id.desc())
        .limit(sinir)
        .offset(atla)
    )
    return {"toplam": toplam, "fisler": [_fis_ozeti(f, satirlarla=True) for f in fisler]}


def kisinin_fisi(s: Session, kullanici_id: int, fis_id: int) -> Fis | None:
    fis = s.get(Fis, fis_id)
    return fis if fis is not None and fis.kullanici_id == kullanici_id else None


def fis_sil(s: Session, kullanici_id: int, fis_id: int) -> bool:
    """Yalnız kişinin kendi fişini siler. Başkasınınkine dokunmaz (False döner)."""
    fis = kisinin_fisi(s, kullanici_id, fis_id)
    if fis is None:
        return False
    s.delete(fis)
    s.flush()
    return True


def kisinin_csv_metni(s: Session, kullanici_id: int) -> str:
    """Kişinin bütün fişleri, şablon biçiminde (Excel ve `sepet fis-yukle` okur)."""
    from . import iceaktar  # iceaktar servis'i içe aktarır; döngü olmasın diye burada

    satirlar = [";".join(iceaktar.FIS_SUTUNLARI)]
    fisler = s.scalars(
        select(Fis)
        .where(Fis.kullanici_id == kullanici_id)
        .options(selectinload(Fis.satirlar).selectinload(FisSatiri.urun), selectinload(Fis.magaza))
        .order_by(Fis.tarih, Fis.id)
    )
    for f in fisler:
        girdiler = [
            SatirGirdi(x.urun.ad, x.urun.birim, float(x.adet), float(x.paket_miktari), float(x.tutar), x.urun.kategori)
            for x in f.satirlar
        ]
        satirlar += iceaktar.fis_csv_satirlari(
            f.tarih, f.magaza.zincir if f.magaza else None, f.magaza.sube if f.magaza else "", girdiler
        )
    return "\n".join(satirlar) + "\n"


def sahipsizleri_ata(s: Session, kullanici_id: int) -> int:
    """Hesaplardan önce yüklenmiş (sahibi olmayan) fişleri kişiye bağlar. Kaç fiş atandığını döner."""
    sonuc = s.execute(update(Fis).where(Fis.kullanici_id.is_(None)).values(kullanici_id=kullanici_id))
    return sonuc.rowcount or 0


def pano_verisi(
    s: Session, kullanici_id: int, seri_kod: str | None, donem: str = "tum", en_cok_tasima: int = 3
) -> dict:
    """Panonun bütün verisi tek istekte. Hepsi yalnız bu kişinin fişlerinden hesaplanır."""
    if donem not in pano.DONEMLER:
        raise ValueError(f"bilinmeyen dönem: {donem} ({', '.join(pano.DONEMLER)})")
    tum = gozlemleri_yukle(s, kullanici_id)
    gozlemler = pano.donem_kes(tum, pano.DONEMLER[donem])
    aylar = karsilastirma(s, seri_kod, en_cok_tasima, gozlemler=gozlemler)
    urun_idleri = {g.urun_id for g in gozlemler}
    bilgiler = {
        u.id: pano.UrunBilgi(u.ad, u.birim, u.kategori)
        for u in (s.scalars(select(Urun).where(Urun.id.in_(urun_idleri))) if urun_idleri else [])
    }
    fis_sorgusu = select(Fis.tarih).where(Fis.kullanici_id == kullanici_id)
    fis_tarihleri = list(s.scalars(fis_sorgusu))
    donem_fisleri = [t for t in fis_tarihleri if aylar and t >= date.fromisoformat(aylar[0]["ay"] + "-01")]
    kayit = s.get(ResmiSeri, seri_kod) if seri_kod else None
    return {
        "donem": donem,
        "resmi_seri": seri_kod,
        "resmi_ad": kayit.ad if kayit else None,
        "resmi_kaynak": kayit.kaynak if kayit else None,
        "ozet": {
            "fis_sayisi": len(donem_fisleri),
            "toplam_fis_sayisi": len(fis_tarihleri),
            "urun_sayisi": len(urun_idleri),
            "harcama": round(sum(g.harcama for g in gozlemler), 2),
            "ilk_tarih": min(fis_tarihleri).isoformat() if fis_tarihleri else None,
            "son_tarih": max(fis_tarihleri).isoformat() if fis_tarihleri else None,
        },
        "donem_degisimi": pano.donem_degisimi(aylar),
        "aylar": aylar,
        "aylik_harcama": pano.aylik_harcama(gozlemler),
        "kategoriler": pano.kategori_kirilimi(gozlemler, bilgiler, en_cok_tasima),
        "urunler": pano.urun_degisimleri(gozlemler, bilgiler),
        "uyarilar": pano.kisisel_uyarilar(len(urun_idleri), aylar, len(donem_fisleri)),
    }


# --- Crumb özellikleri: gizli zam, nerede daha ucuz, liste, bütçe ------------
# Hesaplar saf modüllerde (eslestirme, gizli_zam, ucuz_yer, liste, butce); burada yalnız veri okunur.


def bugun() -> date:
    """Kişinin saat dilimindeki bugün (sunucu UTC'de çalışsa da gece yarısı Türkiye'ye göre döner)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from .ayarlar import ayarlar

    return datetime.now(ZoneInfo(ayarlar.saat_dilimi)).date()


def alimlari_yukle(s: Session, kullanici_id: int | None, bas: date | None = None, son: date | None = None):
    """Kişinin fiş satırları, eşleştirme katmanının anladığı biçimde (eslestirme.Alim)."""
    from .eslestirme import Alim

    q = (
        select(Fis.id, Fis.tarih, Magaza.zincir, Urun.id, Urun.ad, Urun.birim,
               FisSatiri.adet, FisSatiri.paket_miktari, FisSatiri.tutar)
        .select_from(FisSatiri)
        .join(Fis, FisSatiri.fis_id == Fis.id)
        .join(Urun, FisSatiri.urun_id == Urun.id)
        .outerjoin(Magaza, Fis.magaza_id == Magaza.id)
    )
    if kullanici_id is not None:
        q = q.where(Fis.kullanici_id == kullanici_id)
    if bas is not None:
        q = q.where(Fis.tarih >= bas)
    if son is not None:
        q = q.where(Fis.tarih <= son)
    return [
        Alim(tarih=t, urun_id=uid, urun=ad, birim=birim, adet=float(adet), paket_miktari=float(paket),
             tutar=float(tutar), zincir=zincir, fis_id=fid)
        for fid, t, zincir, uid, ad, birim, adet, paket, tutar in s.execute(q)
    ]


def gizli_zam(s: Session, kullanici_id: int | None) -> dict:
    from . import gizli_zam as gz

    return gz.bul(alimlari_yukle(s, kullanici_id))


def elle_eslesmeler(s: Session, kullanici_id: int) -> dict[int, int | None]:
    from .modeller import UrunBagi

    return {b.urun_id: b.izlenen_id for b in s.scalars(select(UrunBagi).where(UrunBagi.kullanici_id == kullanici_id))}


def tasarruf(s: Session, kullanici_id: int | None, gun: int = 90, bugun_: date | None = None) -> dict:
    """Nerede daha ucuzdu: son `gun` gündeki alımlar."""
    from datetime import timedelta

    from . import ucuz_yer

    son = bugun_ or bugun()
    bas = son - timedelta(days=gun)
    alimlar = alimlari_yukle(s, kullanici_id, bas, son)
    dis_urunler = [
        ucuz_yer.DisUrun(u.id, u.kaynak, KAYNAKLAR[u.kaynak]["tur"], KAYNAKLAR[u.kaynak]["ad"], u.ad, u.birim)
        for u in s.scalars(select(IzlenenUrun))
    ]
    gozlemler = [
        ucuz_yer.DisGozlem(i, t, float(b))
        for i, t, b in s.execute(
            select(FiyatGozlemi.izlenen_id, FiyatGozlemi.tarih, FiyatGozlemi.birim_fiyat).where(
                FiyatGozlemi.tarih >= bas - timedelta(days=ucuz_yer.DIS_PENCERE_GUN),
                FiyatGozlemi.tarih <= son + timedelta(days=ucuz_yer.DIS_PENCERE_GUN),
            )
        )
    ]
    elle = elle_eslesmeler(s, kullanici_id) if kullanici_id is not None else {}
    sonuc = ucuz_yer.karsilastir(alimlar, dis_urunler, gozlemler, elle)
    sonuc["donem"] = {"bas": bas.isoformat(), "son": son.isoformat(), "gun": gun}
    return sonuc


def eslesme_yaz(s: Session, kullanici_id: int, urun_id: int, izlenen_id: int | None) -> None:
    """Otomatik eşleşmeyi düzeltir. `izlenen_id` None: bu ürünü hiçbir dış ürünle karşılaştırma."""
    from .modeller import UrunBagi

    aldigi = s.scalar(
        select(func.count()).select_from(FisSatiri).join(Fis)
        .where(Fis.kullanici_id == kullanici_id, FisSatiri.urun_id == urun_id)
    )
    if not aldigi:
        raise LookupError("Bu ürün fişlerinde yok.")
    if izlenen_id is not None and s.get(IzlenenUrun, izlenen_id) is None:
        raise LookupError("Dış ürün bulunamadı.")
    s.merge(UrunBagi(kullanici_id=kullanici_id, urun_id=urun_id, izlenen_id=izlenen_id))
    s.flush()


def eslesme_sil(s: Session, kullanici_id: int, urun_id: int) -> bool:
    """Elle eşleşmeyi kaldırır; ürün yeniden otomatik eşleşir."""
    from .modeller import UrunBagi

    bag = s.get(UrunBagi, (kullanici_id, urun_id))
    if bag is None:
        return False
    s.delete(bag)
    s.flush()
    return True


LISTE_GECMISI_GUN = 400  # öneriler için bakılan geçmiş; yıllık alımlar da görünsün


def liste_onerileri(s: Session, kullanici_id: int | None, bugun_: date | None = None) -> dict:
    from datetime import timedelta

    from . import liste

    gun = bugun_ or bugun()
    return liste.oneriler(alimlari_yukle(s, kullanici_id, gun - timedelta(days=LISTE_GECMISI_GUN), gun), gun)


def liste_tahmini(s: Session, kullanici_id: int | None, kalemler: list[dict], bugun_: date | None = None) -> dict:
    from datetime import timedelta

    from . import liste

    gun = bugun_ or bugun()
    return liste.tahmin(kalemler, alimlari_yukle(s, kullanici_id, gun - timedelta(days=LISTE_GECMISI_GUN), gun), gun)


def butce_sinir(s: Session, kullanici_id: int) -> float | None:
    from .modeller import Butce

    b = s.get(Butce, kullanici_id)
    return float(b.aylik_sinir) if b else None


def butce_yaz(s: Session, kullanici_id: int, sinir: float | None) -> None:
    """Aylık sınırı koyar ya da (None) kaldırır."""
    from .modeller import Butce

    b = s.get(Butce, kullanici_id)
    if sinir is None:
        if b is not None:
            s.delete(b)
    elif b is None:
        s.add(Butce(kullanici_id=kullanici_id, aylik_sinir=round(sinir, 2)))
    else:
        b.aylik_sinir = round(sinir, 2)
    s.flush()


def butce_durumu(s: Session, kullanici_id: int, bugun_: date | None = None) -> dict:
    from . import butce

    gun = bugun_ or bugun()
    bas = date(gun.year - 1 if gun.month <= 4 else gun.year, (gun.month - 5) % 12 + 1, 1)  # 4 ay öncesinin başı
    q = (
        select(Fis.tarih, func.sum(FisSatiri.tutar))
        .join(FisSatiri)
        .where(Fis.kullanici_id == kullanici_id, Fis.tarih >= bas, Fis.tarih <= gun)
        .group_by(Fis.tarih)
    )
    harcamalar = {t: float(toplam) for t, toplam in s.execute(q)}
    return butce.durum(butce_sinir(s, kullanici_id), gun, harcamalar)
