"""Komut satırı: veritabanı kurulumu, veri içe aktarma ve rapor.

Örnek: sepet fis-yukle ../data/ornek/fisler.csv
"""

import argparse
import getpass
import sys

import httpx
from sqlalchemy import func, select
from datetime import date
from pathlib import Path

from . import evds, hesap, iceaktar, servis
from .toplayici import KAYNAKLAR, izmir_hal, open_prices, sok
from .toplayici.nazik import NazikIstemci, RobotsIzinVermiyor, SiteDurdurdu
from .ayarlar import ayarlar
from .modeller import Fis, IzlenenUrun, Kullanici
from .veritabani import OturumYap, tablolari_kur


def _ay(metin: str) -> tuple[int, int]:
    yil, ay = metin.split("-")
    return int(yil), int(ay)


def veritabani_kur(_args) -> None:
    tablolari_kur()
    print("Tablolar hazır.")
    with OturumYap() as s:
        sahipsiz = s.scalar(select(func.count()).select_from(Fis).where(Fis.kullanici_id.is_(None)))
    if sahipsiz:
        print(f"{sahipsiz} fiş henüz kimseye ait değil; panelde görünmeleri için: sepet sahiplen <kullanici-adi>")


def _kullanici_id(s, ad: str | None) -> int | None:
    """--kullanici verildiyse o kişinin kimliği. Hesap varken verilmediyse hata: fişler
    kimseye ait olmazsa panelde görünmez."""
    if ad is None:
        if s.scalar(select(func.count()).select_from(Kullanici)):
            raise ValueError("Fişlerin kime ait olduğunu --kullanici <ad> ile belirt.")
        return None
    k = hesap.kullanici_bul(s, ad)
    if k is None:
        raise ValueError(f"'{ad}' adında hesap yok. Açmak için: sepet kullanici-ekle {ad}")
    return k.id


def kullanici_ekle(args) -> None:
    parola = args.parola or getpass.getpass("Parola (en az 8 karakter): ")
    if not args.parola and getpass.getpass("Parola (tekrar): ") != parola:
        sys.exit("Parolalar aynı değil.")
    with OturumYap.begin() as s:
        k = hesap.kullanici_olustur(s, args.ad, parola)
        ad = k.ad
    print(f"'{ad}' hesabı açıldı. Panelde bu ad ve parolayla giriş yap.")


def kullanicilar(_args) -> None:
    with OturumYap() as s:
        satirlar = s.execute(
            select(Kullanici.ad, func.count(Fis.id)).outerjoin(Fis, Fis.kullanici_id == Kullanici.id)
            .group_by(Kullanici.ad).order_by(Kullanici.ad)
        ).all()
        sahipsiz = s.scalar(select(func.count()).select_from(Fis).where(Fis.kullanici_id.is_(None)))
    for ad, n in satirlar:
        print(f"{ad:24} {n} fiş")
    if not satirlar:
        print("Henüz hesap yok. Açmak için: sepet kullanici-ekle <ad>")
    if sahipsiz:
        print(f"{'(sahipsiz)':24} {sahipsiz} fiş  -> sepet sahiplen <ad>")


def sahiplen(args) -> None:
    with OturumYap.begin() as s:
        kid = _kullanici_id(s, args.ad)
        n = servis.sahipsizleri_ata(s, kid)
    print(f"{n} fiş '{hesap.ad_duzelt(args.ad)}' hesabına bağlandı." if n else "Sahipsiz fiş yok.")


def fis_yukle(args) -> None:
    fisler = iceaktar.fis_csv_oku(Path(args.dosya))
    tarihler = [t for t, _, _ in fisler]
    print(f"{args.dosya}: {len(fisler)} fiş, {sum(len(v) for v in fisler.values())} satır, "
          f"{len({x.urun for v in fisler.values() for x in v})} farklı ürün, {min(tarihler)} - {max(tarihler)}")
    for uyari in iceaktar.fis_denetle(fisler):
        print(f"  UYARI: {uyari}")
    if args.kuru:
        print("Kuru çalıştırma: veritabanına hiçbir şey yazılmadı.")
        return
    yuklenen, atlanan = 0, 0
    with OturumYap.begin() as s:  # hepsi ya yüklenir ya hiçbiri
        kid = _kullanici_id(s, args.kullanici)
        for (tarih, zincir, sube), satirlar in sorted(fisler.items()):
            if not args.tekrar and servis.ayni_fis_var_mi(s, tarih, zincir or None, sube, satirlar, kid):
                atlanan += 1
                continue
            servis.fis_ekle(s, tarih, zincir or None, sube, satirlar, kaynak="csv", kullanici_id=kid)
            yuklenen += 1
    print(f"{yuklenen} fiş yüklendi.")
    if atlanan:
        print(f"{atlanan} fiş zaten kayıtlı olduğu için atlandı (aynı gün, mağaza, ürün ve tutar). "
              "Gerçekten iki kez aldıysan --tekrar ile yükle.")


def sablon(args) -> None:
    iceaktar.sablon_yaz(Path(args.dosya))
    print(f"{args.dosya} yazıldı. Excel ya da Google E-Tablolar'da aç, her fiş satırını bir satıra yaz.")
    print("Sütunların anlamı: data/sablon/OKUBENI.md. Yüklemeden önce: sepet fis-yukle --kuru " + args.dosya)


def fis_oku(args) -> None:
    """Fotoğrafları okur ve şablon CSV'sine ekler. Veritabanına yazmaz: önce dosyayı kontrol et."""
    try:
        from .fis_okuma import goruntu, motor, okuyucu
    except ImportError:
        sys.exit("Fiş okuma kurulu değil. backend klasöründe: pip install -e \".[ocr]\"")
    cikti = Path(args.cikti)
    for foto in args.fotolar:
        try:
            sonuc = okuyucu.fis_oku(Path(foto).read_bytes(), args.motor or ayarlar.ocr_motoru)
        except (goruntu.GoruntuHatasi, motor.MotorYok, OSError) as e:
            print(f"{foto}: {e}")
            continue
        fis = sonuc.fis
        print(f"\n{foto}: {len(fis.satirlar)} satır, tarih {fis.tarih or '?'}, {sonuc.sure_sn} sn")
        for sat in fis.satirlar:
            not_ = f"  <- {'; '.join(sat.uyarilar)}" if sat.uyarilar else ""
            print(f"  {sat.urun[:34]:34} {sat.adet:g} x {sat.paket_miktari:g} {sat.birim:4} {sat.tutar:9.2f}{not_}")
        if fis.toplam_tutuyor:
            print(f"  Satırların toplamı fişteki TOPLAM ile tutuyor: {fis.toplam:.2f} TL")
        for uyari in fis.uyarilar:
            print(f"  UYARI: {uyari}")
        if args.yazdir or not fis.satirlar:
            continue
        if fis.tarih is None and not args.tarih:
            print("  Tarih okunamadığı için dosyaya eklenmedi; --tarih 2026-01-05 ile yeniden çalıştır.")
            continue
        tarih = fis.tarih or date.fromisoformat(args.tarih)
        girdiler = [servis.SatirGirdi(s.urun, s.birim, s.adet, s.paket_miktari, s.tutar) for s in fis.satirlar]
        iceaktar.fis_csv_ekle(cikti, tarih, args.zincir or fis.zincir, args.sube or "", girdiler)
        print(f"  {cikti} dosyasına eklendi.")
    if not args.yazdir and cikti.exists():
        print(f"\nDosyayı Excel'de kontrol et (özellikle uyarılı satırları), sonra: sepet fis-yukle --kuru {cikti}")


def resmi_yukle(args) -> None:
    degerler = iceaktar.resmi_csv_oku(Path(args.dosya))
    with OturumYap.begin() as s:
        n = servis.resmi_seri_yaz(s, args.kod, args.ad, args.kaynak, degerler)
    print(f"{args.kod}: {n} ay yazıldı.")


def evds_cek(args) -> None:
    if not ayarlar.evds_api_key:
        sys.exit("EVDS_API_KEY tanımlı değil. backend/.env dosyasına ekle (README).")
    kod = args.kod or ayarlar.gida_seri_kodu
    if not kod:
        sys.exit("Seri kodu yok: --kod ver ya da GIDA_SERI_KODU tanımla.")
    bugun = date.today()
    degerler = evds.seri_cek(ayarlar.evds_base_url, ayarlar.evds_api_key, kod, _ay(args.baslangic), (bugun.year, bugun.month))
    with OturumYap.begin() as s:
        n = servis.resmi_seri_yaz(s, kod, args.ad, "TÜİK, TCMB EVDS üzerinden", degerler)
    print(f"{kod}: {n} ay EVDS'den çekildi ve yazıldı.")


def rapor(args) -> None:
    with OturumYap() as s:
        kid = _kullanici_id(s, args.kullanici) if args.kullanici else None
        satirlar = servis.karsilastirma(s, args.seri or ayarlar.gida_seri_kodu, ayarlar.en_cok_tasima_ay, kullanici_id=kid)
    if not args.kullanici:
        print("Bütün fişlerle hesaplandı; tek kişi için --kullanici <ad>.")
    if not satirlar:
        print("Henüz fiş yok.")
        return
    sutunlar = [
        ("Ay", "ay"), ("Kişisel", "kisisel_endeks"), ("Aylık %", "kisisel_aylik_yuzde"),
        ("Yıllık %", "kisisel_yillik_yuzde"), ("Resmî", "resmi_endeks"), ("Aylık %", "resmi_aylik_yuzde"),
        ("Yıllık %", "resmi_yillik_yuzde"),
    ]
    print(" ".join(f"{b:>9}" for b, _ in sutunlar) + "   Kapsama")
    for r in satirlar:
        hucreler = ["-" if r[k] is None else r[k] for _, k in sutunlar]
        print(" ".join(f"{h:>9}" for h in hucreler) + f"   {r['kapsama']:.0%}")


def _istemci() -> NazikIstemci:
    return NazikIstemci(kimlik=ayarlar.toplayici_kimligi, bekleme_sn=ayarlar.toplayici_bekleme_sn)


def izle_ekle(args) -> None:
    if args.kaynak == "sok":
        kimlik = sok.urun_yolu(args.adres or "")
    elif args.kaynak == "open-prices":
        kimlik = open_prices.barkod_normalle(args.adres or "")
    else:
        kimlik = izmir_hal.ad_normalle(args.adres or args.ad)
    with OturumYap.begin() as s:
        u = servis.izlenen_ekle(s, args.kaynak, kimlik, args.ad, args.birim, args.miktar)
    print(f"Eklendi: [{u.kaynak}] {u.ad} ({u.dis_kimlik})")


def izlenenleri_yaz(args) -> None:
    with OturumYap() as s:
        liste = servis.izlenenler(s, args.kaynak)
        if not liste:
            print("İzlenen ürün yok. Eklemek için: sepet izle-ekle --help")
        for u in liste:
            print(f"{u.id:>4}  {u.kaynak:<10} {u.ad:<35} {float(u.paket_miktari):g} {u.birim:<5} {u.dis_kimlik}")


def sok_cek(args) -> None:
    """İzleme listesindeki ŞOK ürünlerini okur. Günde bir kez yeterlidir."""
    bugun = date.today()
    with OturumYap() as s:
        liste = servis.izlenenler(s, "sok")
        if args.zorla:
            yapilacak = liste
        else:
            yapilacak = [u for u in liste if not servis.bugun_okundu_mu(s, u.id, bugun)]
        hedefler = [(u.id, u.ad, u.dis_kimlik) for u in yapilacak]
    if len(hedefler) > ayarlar.sok_en_cok_urun:
        sys.exit(f"{len(hedefler)} ürün var; tek seferde en çok {ayarlar.sok_en_cok_urun} okunur (SOK_EN_COK_URUN).")
    if not hedefler:
        print("Okunacak ürün yok (bugün okunmuş ya da liste boş).")
        return
    istemci = _istemci()
    okunan = 0
    for izlenen_id, ad, yol in hedefler:
        try:
            html = istemci.get(sok.tam_adres(yol)).text
        except (SiteDurdurdu, RobotsIzinVermiyor, httpx.TransportError) as e:
            print(f"DURDU: {e}")  # bağlantı yoksa ya da site 'dur' dediyse diğer ürünler de denenmez
            break
        except Exception as e:  # tek ürünün hatası diğerlerini durdurmaz
            print(f"  atlandı  {ad}: {e}")
            continue
        okuma = sok.fiyat_oku(html)
        if okuma.fiyat is None:
            print(f"  fiyat yok {ad}: {okuma.yontem} (kaydedilmedi)")
            continue
        print(f"  {okuma.fiyat:>9} TL  {ad}  [{okuma.yontem}]")
        if not args.kuru:
            with OturumYap.begin() as s:
                servis.fiyat_yaz(s, s.get(IzlenenUrun, izlenen_id), bugun, float(okuma.fiyat))
            okunan += 1
    print("Kuru çalıştırma: hiçbir şey yazılmadı." if args.kuru else f"{okunan} fiyat yazıldı.")


def hal_cek(args) -> None:
    """İzlenen hal ürünlerinin günlük ortalama fiyatlarını İzmir açık veri portalından çeker."""
    with OturumYap() as s:
        liste = {u.dis_kimlik: (u.id, u.birim, u.ad) for u in servis.izlenenler(s, "izmir-hal")}
    if not liste:
        sys.exit("İzlenen hal ürünü yok. Örnek: sepet izle-ekle --kaynak izmir-hal --ad DOMATES --birim kg")
    baslangic = date.fromisoformat(args.baslangic)
    try:
        kayitlar = izmir_hal.kayitlari_cek(_istemci(), set(liste), baslangic, args.kaynak_kimligi or izmir_hal.GUNCEL_KAYNAK)
    except (SiteDurdurdu, RobotsIzinVermiyor, httpx.HTTPError, RuntimeError) as e:
        sys.exit(f"DURDU: {e}")
    # Aynı gün aynı ürün için birden çok satır olabilir: ortalaması alınır.
    gunluk: dict[tuple[str, date], list[float]] = {}
    for k in kayitlar:
        izlenen_id, birim, ad = liste[k.mal_adi]
        if k.birim != birim:
            print(f"  atlandı {ad} {k.tarih}: portal birimi {k.birim}, izlenen birim {birim}")
            continue
        gunluk.setdefault((k.mal_adi, k.tarih), []).append(float(k.ortalama))
    if args.kuru:
        for (ad, t), v in sorted(gunluk.items()):
            print(f"  {t}  {ad:<25} {sum(v) / len(v):>9.2f}")
        print(f"Kuru çalıştırma: {len(gunluk)} günlük kayıt bulundu, hiçbir şey yazılmadı.")
        return
    with OturumYap.begin() as s:
        for (ad, t), v in gunluk.items():
            servis.fiyat_yaz(s, s.get(IzlenenUrun, liste[ad][0]), t, sum(v) / len(v))
    print(f"{len(gunluk)} günlük hal fiyatı yazıldı. Kaynak: {izmir_hal.ATIF}")


def op_ozet(args) -> None:
    """Open Prices'ta Türk lirası ile ne kadar fiyat olduğunu gösterir; izlenecek barkodu seçmek için."""
    try:
        fiyatlar = open_prices.tum_tl_fiyatlari(_istemci(), en_cok_sayfa=args.en_cok_sayfa)
    except (SiteDurdurdu, RobotsIzinVermiyor, httpx.HTTPError) as e:
        sys.exit(f"DURDU: {e}")
    ozet = open_prices.ozetle(fiyatlar)
    if not fiyatlar:
        print("Open Prices'ta Türk lirası ile girilmiş fiyat bulunamadı.")
        return
    tarihler = [f.tarih for f in fiyatlar]
    seri_olur = [o for o in ozet if o.ay_sayisi >= 2]
    print(f"Open Prices, TL: {len(fiyatlar)} fiyat, {len(ozet)} barkod, {min(tarihler)} - {max(tarihler)}")
    print(f"İki ya da daha çok ayda fiyatı olan barkod: {len(seri_olur)} (seri yalnız bunlardan çıkabilir)")
    for o in ozet[: args.ilk]:
        print(f"  {o.barkod:<14} {o.fiyat_sayisi:>3} fiyat {o.ay_sayisi:>2} ay  {o.ilk} - {o.son}  {o.ad or '(adsız)'}")
    print(f"Kaynak: {open_prices.ATIF}")


def op_cek(args) -> None:
    """İzlenen barkodların Open Prices fiyatlarını çeker. Aynı gün birden çok fiyat varsa ortalaması alınır.
    İndirimli olarak işaretlenen fiyatlar alınmaz (raf fiyatıyla karışmasın)."""
    with OturumYap() as s:
        liste = [(u.id, u.dis_kimlik, u.ad) for u in servis.izlenenler(s, "open-prices")]
    if not liste:
        sys.exit("İzlenen barkod yok. Örnek: sepet izle-ekle --kaynak open-prices --adres BARKOD "
                 "--ad \"Süt 1 L\" --birim l --miktar 1")
    istemci = _istemci()
    toplam, indirimli = 0, 0
    for izlenen_id, barkod, ad in liste:
        try:
            fiyatlar = open_prices.fiyatlari_cek(istemci, barkod)
        except (SiteDurdurdu, RobotsIzinVermiyor, httpx.TransportError) as e:
            print(f"DURDU: {e}")
            break
        except httpx.HTTPError as e:
            print(f"  atlandı  {ad}: {e}")
            continue
        indirimli += sum(f.indirimli for f in fiyatlar)
        gunluk: dict[date, list[float]] = {}
        for f in fiyatlar:
            if not f.indirimli:
                gunluk.setdefault(f.tarih, []).append(float(f.fiyat))
        print(f"  {ad} ({barkod}): {len(gunluk)} gün")
        for t, v in sorted(gunluk.items()):
            if args.kuru:
                print(f"    {t}  {sum(v) / len(v):>9.2f} TL  ({len(v)} fiyat)")
        if not args.kuru:
            with OturumYap.begin() as s:
                u = s.get(IzlenenUrun, izlenen_id)
                for t, v in gunluk.items():
                    servis.fiyat_yaz(s, u, t, sum(v) / len(v))
        toplam += len(gunluk)
    if indirimli:
        print(f"{indirimli} indirimli fiyat alınmadı.")
    print("Kuru çalıştırma: hiçbir şey yazılmadı." if args.kuru else f"{toplam} günlük fiyat yazıldı.")
    print(f"Kaynak: {open_prices.ATIF}")


def seriler(_args) -> None:
    with OturumYap() as s:
        hepsi = servis.dis_seriler(s, ayarlar.en_cok_tasima_ay)
    if not hepsi:
        print("Henüz dış fiyat verisi yok.")
    for seri in hepsi:
        print(f"\n{seri['ad']}  ({seri['urun_sayisi']} ürün, {seri['agirlik']}, {seri['baz']})")
        print(f"  Not: {seri['not']}")
        for uyari in seri["uyarilar"]:
            print(f"  DİKKAT: {uyari}")
        for a in seri["aylar"]:
            aylik = "-" if a["aylik_yuzde"] is None else a["aylik_yuzde"]
            print(f"  {a['ay']}  {a['endeks']:>8}  aylık % {aylik:>6}  kapsama {a['kapsama']:.0%}")


def demo_donustur(args) -> None:
    from . import demo

    satirlar = demo.viaene_satirlari(Path(args.girdi), args.hane)
    demo.fis_csv_yaz(satirlar, Path(args.cikti))
    print(f"{args.hane}. hane: {len(satirlar)} satır {args.cikti} dosyasına yazıldı.")
    print(f"Kaynak: {demo.KAYNAK_ATIF}")


def gizli_zam_yaz(args) -> None:
    with OturumYap() as s:
        kid = _kullanici_id(s, args.kullanici) if args.kullanici else None
        sonuc = servis.gizli_zam(s, kid)
    if not sonuc["olaylar"]:
        print(f"{sonuc['incelenen_urun']} üründe paket küçülmesi bulunmadı.")
        return
    for o in sonuc["olaylar"]:
        guven = "" if o["guven"] == "yuksek" else " (tek fişe dayanıyor)"
        print(f"{o['ilk_yeni_tarih']}  {o['urun']}: {o['aciklama']}{guven}")
    print(f"Yeni paketlerde eski birim fiyata göre fazladan ödenen: {sonuc['toplam_fazladan']:.2f} TL")


def butce_yaz(args) -> None:
    with OturumYap() as s:
        kid = _kullanici_id(s, args.kullanici)
        if kid is None:
            raise ValueError("Bütçe kişiye özeldir; --kullanici <ad> ver.")
        if args.kaldir:
            servis.butce_yaz(s, kid, None)
        elif args.sinir is not None:
            if args.sinir <= 0:
                raise ValueError("Sınır sıfırdan büyük olmalı.")
            servis.butce_yaz(s, kid, args.sinir)
        s.commit()
        d = servis.butce_durumu(s, kid)
    print(f"{d['ay']}: {d['harcanan']:.2f} TL harcandı" + (f", sınır {d['sinir']:.2f} TL" if d["sinir"] else ", sınır yok"))
    if d["mesaj"]:
        print(d["mesaj"])


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="sepet", description="Crumb: kişisel sepet enflasyonu takipçisi")
    alt = p.add_subparsers(required=True)

    alt.add_parser("veritabani-kur", help="Tabloları oluşturur").set_defaults(f=veritabani_kur)

    k = alt.add_parser("kullanici-ekle", help="Panel için hesap açar (parolayı sorar)")
    k.add_argument("ad")
    k.add_argument("--parola", help=argparse.SUPPRESS)  # testler ve betikler için; elle kullanma
    k.set_defaults(f=kullanici_ekle)

    alt.add_parser("kullanicilar", help="Hesapları ve fiş sayılarını listeler").set_defaults(f=kullanicilar)

    k = alt.add_parser("sahiplen", help="Hesaplardan önce yüklenmiş fişleri bir hesaba bağlar")
    k.add_argument("ad")
    k.set_defaults(f=sahiplen)

    k = alt.add_parser("fis-yukle", help="Fiş satırlarını CSV'den yükler")
    k.add_argument("dosya")
    k.add_argument("--kullanici", help="Fişlerin sahibi (hesap varsa zorunlu)")
    k.add_argument("--kuru", action="store_true", help="Dosyayı denetler ve özetler, veritabanına yazmaz")
    k.add_argument("--tekrar", action="store_true", help="Kayıtlı fişin aynısı olsa da yükle")
    k.set_defaults(f=fis_yukle)

    k = alt.add_parser("sablon", help="Boş fiş şablonu (CSV) yazar")
    k.add_argument("dosya", nargs="?", default="fislerim.csv")
    k.set_defaults(f=sablon)

    k = alt.add_parser("fis-oku", help="Fiş fotoğraflarını okur, satırları şablon CSV'sine ekler (veritabanına yazmaz)")
    k.add_argument("fotolar", nargs="+", help="JPEG ya da PNG fiş fotoğrafları")
    k.add_argument("--cikti", default="fislerim.csv", help="eklenecek CSV dosyası (yoksa oluşturulur)")
    k.add_argument("--zincir", help="okunan market adının yerine bunu yaz")
    k.add_argument("--sube", help="şube adı")
    k.add_argument("--tarih", help="tarih okunamazsa kullanılacak tarih (2026-01-05)")
    k.add_argument("--motor", choices=["rapidocr", "tesseract"], help="OCR motoru (varsayılan: OCR_MOTORU ayarı)")
    k.add_argument("--yazdir", action="store_true", help="yalnız ekrana yazdır, dosyaya ekleme")
    k.set_defaults(f=fis_oku)

    k = alt.add_parser("resmi-yukle", help="Resmî aylık seriyi CSV'den yükler (ay,deger)")
    k.add_argument("dosya")
    k.add_argument("--kod", required=True)
    k.add_argument("--ad", required=True)
    k.add_argument("--kaynak", default="elle yüklendi")
    k.set_defaults(f=resmi_yukle)

    k = alt.add_parser("evds-cek", help="Resmî seriyi EVDS'den çeker (API anahtarı gerekir)")
    k.add_argument("--kod", help="EVDS seri kodu; verilmezse GIDA_SERI_KODU")
    k.add_argument("--ad", default="TÜFE gıda ve alkolsüz içecekler")
    k.add_argument("--baslangic", default="2025-01", help="YYYY-MM")
    k.set_defaults(f=evds_cek)

    k = alt.add_parser("rapor", help="Kişisel ve resmî endeksi yan yana yazdırır")
    k.add_argument("--seri", help="Resmî seri kodu; verilmezse GIDA_SERI_KODU")
    k.add_argument("--kullanici", help="Yalnız bu kişinin fişleri (verilmezse hepsi)")
    k.set_defaults(f=rapor)

    k = alt.add_parser("izle-ekle", help="Dış kaynakta izlenecek ürün ekler (ŞOK ürün sayfası ya da hal ürün adı)")
    k.add_argument("--kaynak", choices=list(KAYNAKLAR), required=True)
    k.add_argument("--adres", help="ŞOK için ürün sayfası adresi; hal için portaldaki MAL_ADI (verilmezse --ad); "
                   "Open Prices için barkod")
    k.add_argument("--ad", required=True, help="Senin için okunur ad")
    k.add_argument("--birim", choices=["kg", "l", "adet"], required=True)
    k.add_argument("--miktar", type=float, default=1.0, help="Paket içeriği, birim cinsinden (500 g için 0.5)")
    k.set_defaults(f=izle_ekle)

    k = alt.add_parser("izlenenler", help="İzlenen dış ürünleri listeler")
    k.add_argument("--kaynak", choices=list(KAYNAKLAR))
    k.set_defaults(f=izlenenleri_yaz)

    k = alt.add_parser("sok-cek", help="İzlenen ŞOK ürünlerinin bugünkü fiyatını okur")
    k.add_argument("--kuru", action="store_true", help="Okur ve yazdırır, veritabanına yazmaz")
    k.add_argument("--zorla", action="store_true", help="Bugün okunmuş olsa da yeniden oku")
    k.set_defaults(f=sok_cek)

    k = alt.add_parser("hal-cek", help="İzlenen ürünlerin İzmir hal fiyatlarını çeker")
    k.add_argument("--baslangic", default=(date.today().replace(day=1)).isoformat(), help="YYYY-AA-GG")
    k.add_argument("--kaynak-kimligi", help="Portal kaynak kimliği (varsayılan: güncel fiyatlar)")
    k.add_argument("--kuru", action="store_true", help="Çeker ve yazdırır, veritabanına yazmaz")
    k.set_defaults(f=hal_cek)

    k = alt.add_parser("op-ozet", help="Open Prices'ta kaç Türk lirası fiyatı olduğunu ve barkodları gösterir")
    k.add_argument("--ilk", type=int, default=20, help="Kaç barkod listelensin")
    k.add_argument("--en-cok-sayfa", type=int, default=20, help="En çok kaç sayfa (100'er fiyat) okunsun")
    k.set_defaults(f=op_ozet)

    k = alt.add_parser("op-cek", help="İzlenen barkodların Open Prices fiyatlarını çeker")
    k.add_argument("--kuru", action="store_true", help="Çeker ve yazdırır, veritabanına yazmaz")
    k.set_defaults(f=op_cek)

    alt.add_parser("seriler", help="Ek fiyat serilerini ayrı ayrı yazdırır").set_defaults(f=seriler)

    k = alt.add_parser("demo-donustur", help="Açık fiş veri setini (Viaene, Zenodo) fiş CSV biçimine çevirir")
    k.add_argument("--girdi", required=True, help="Kaynak CSV (noktalı virgülle ayrılmış)")
    k.add_argument("--hane", type=int, default=2, help="Hane numarası, 1-5")
    k.add_argument("--cikti", required=True, help="Yazılacak fiş CSV dosyası")
    k.set_defaults(f=demo_donustur)

    k = alt.add_parser("gizli-zam", help="Paketi küçülüp fiyatı aynı kalan ürünleri yazdırır")
    k.add_argument("--kullanici", help="Yalnız bu kişinin fişleri (verilmezse hepsi)")
    k.set_defaults(f=gizli_zam_yaz)

    k = alt.add_parser("butce", help="Aylık bütçeyi gösterir, koyar ya da kaldırır")
    k.add_argument("--kullanici", required=True, help="Bütçenin sahibi")
    k.add_argument("--sinir", type=float, help="Aylık sınır, TL")
    k.add_argument("--kaldir", action="store_true", help="Bütçeyi kaldır")
    k.set_defaults(f=butce_yaz)

    args = p.parse_args(argv)
    try:
        args.f(args)
    except ValueError as e:
        sys.exit(f"Hata: {e}")


if __name__ == "__main__":
    main()
