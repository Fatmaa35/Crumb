from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

BIRIMLER = ("kg", "l", "adet")


class Taban(DeclarativeBase):
    pass


def _simdi() -> datetime:
    return datetime.now(timezone.utc)


class Kullanici(Taban):
    """Paneli kullanan kişi. Her fiş bir kullanıcıya aittir; kişisel endeks, pano ve geçmiş
    yalnız o kişinin fişlerinden hesaplanır. Parola düz metin saklanmaz (hesap.py)."""

    __tablename__ = "kullanici"

    id: Mapped[int] = mapped_column(primary_key=True)
    ad: Mapped[str] = mapped_column(String(40), unique=True)  # giriş adı, küçük harfe çevrilmiş
    parola_ozeti: Mapped[str] = mapped_column(String(200))
    olusturma: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_simdi)


class GirisAnahtari(Taban):
    """Girişte verilen anahtar. Anahtarın kendisi değil SHA-256 özeti saklanır; veritabanı
    ele geçse de anahtarlar kullanılamaz."""

    __tablename__ = "giris_anahtari"

    ozet: Mapped[str] = mapped_column(String(64), primary_key=True)
    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanici.id", ondelete="CASCADE"), index=True)
    son_gecerlilik: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    kullanici: Mapped[Kullanici] = relationship()


class Magaza(Taban):
    __tablename__ = "magaza"
    __table_args__ = (UniqueConstraint("zincir", "sube"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    zincir: Mapped[str] = mapped_column(String(80))
    sube: Mapped[str] = mapped_column(String(120), default="")


class Urun(Taban):
    """Kullanıcının sepetindeki bir ürün. Birim fiyat `birim` başına hesaplanır."""

    __tablename__ = "urun"
    __table_args__ = (CheckConstraint("birim IN ('kg', 'l', 'adet')", name="urun_birim"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    ad: Mapped[str] = mapped_column(String(120), unique=True)
    birim: Mapped[str] = mapped_column(String(8))
    kategori: Mapped[str | None] = mapped_column(String(80))


class Fis(Taban):
    __tablename__ = "fis"

    id: Mapped[int] = mapped_column(primary_key=True)
    tarih: Mapped[date] = mapped_column(Date, index=True)
    magaza_id: Mapped[int | None] = mapped_column(ForeignKey("magaza.id"))
    kaynak: Mapped[str] = mapped_column(String(20), default="manuel")  # manuel | csv | kamera
    # Boşsa fiş kimseye ait değildir (hesaplardan önce yüklenmiş veri); `sepet sahiplen` ile atanır.
    kullanici_id: Mapped[int | None] = mapped_column(ForeignKey("kullanici.id", ondelete="CASCADE"), index=True)
    eklenme: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=_simdi)

    magaza: Mapped[Magaza | None] = relationship()
    satirlar: Mapped[list["FisSatiri"]] = relationship(back_populates="fis", cascade="all, delete-orphan")


class FisSatiri(Taban):
    """3 paket x 0,5 kg makarna için 90 TL: adet=3, paket_miktari=0.5, tutar=90."""

    __tablename__ = "fis_satiri"
    __table_args__ = (
        CheckConstraint("adet > 0", name="satir_adet_pozitif"),
        CheckConstraint("paket_miktari > 0", name="satir_paket_pozitif"),
        CheckConstraint("tutar >= 0", name="satir_tutar_negatif_degil"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    fis_id: Mapped[int] = mapped_column(ForeignKey("fis.id", ondelete="CASCADE"), index=True)
    urun_id: Mapped[int] = mapped_column(ForeignKey("urun.id"), index=True)
    adet: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    paket_miktari: Mapped[Decimal] = mapped_column(Numeric(10, 3))
    tutar: Mapped[Decimal] = mapped_column(Numeric(12, 2))

    fis: Mapped[Fis] = relationship(back_populates="satirlar")
    urun: Mapped[Urun] = relationship()


class ResmiSeri(Taban):
    __tablename__ = "resmi_seri"

    kod: Mapped[str] = mapped_column(String(60), primary_key=True)
    ad: Mapped[str] = mapped_column(String(200))
    kaynak: Mapped[str] = mapped_column(String(80))  # ör. "TÜİK, EVDS üzerinden"


class ResmiGozlem(Taban):
    """Aylık resmî endeks değeri. `ay` her zaman ayın ilk günüdür."""

    __tablename__ = "resmi_gozlem"

    seri_kod: Mapped[str] = mapped_column(ForeignKey("resmi_seri.kod", ondelete="CASCADE"), primary_key=True)
    ay: Mapped[date] = mapped_column(Date, primary_key=True)
    deger: Mapped[Decimal] = mapped_column(Numeric(14, 4))


# --- Dış fiyat kaynakları -------------------------------------------------
# Raf ve hal fiyatları fişlerden AYRI tutulur: kişisel endekse hiçbir zaman
# karışmaz, her biri kendi kaynağı ve kapsamıyla ayrı bir seri olarak gösterilir.

KAYNAK_KODLARI = ("sok", "izmir-hal", "open-prices")
KAYNAK_KISITI = "kaynak IN (" + ", ".join(f"'{k}'" for k in KAYNAK_KODLARI) + ")"


class IzlenenUrun(Taban):
    """Bir dış kaynakta takip edilen ürün. Listeyi kullanıcı elle kurar;
    toplayıcı kategori taramaz, yalnızca bu listedeki ürünleri okur."""

    __tablename__ = "izlenen_urun"
    __table_args__ = (
        UniqueConstraint("kaynak", "dis_kimlik"),
        CheckConstraint(KAYNAK_KISITI, name="izlenen_kaynak"),
        CheckConstraint("birim IN ('kg', 'l', 'adet')", name="izlenen_birim"),
        CheckConstraint("paket_miktari > 0", name="izlenen_paket_pozitif"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    kaynak: Mapped[str] = mapped_column(String(20))
    # ŞOK için ürün sayfasının yolu (/...-p-6044), hal için MAL_ADI (DOMATES), Open Prices için barkod
    dis_kimlik: Mapped[str] = mapped_column(String(300))
    ad: Mapped[str] = mapped_column(String(120))
    birim: Mapped[str] = mapped_column(String(8))
    # Raf fiyatı paket fiyatıdır (1 L süt = 1); hal fiyatı zaten birim başınadır (1).
    paket_miktari: Mapped[Decimal] = mapped_column(Numeric(10, 3), default=1)


class FiyatGozlemi(Taban):
    """Bir dış kaynaktan bir günde okunan fiyat. Aynı gün ikinci kez okunursa üzerine yazılır."""

    __tablename__ = "fiyat_gozlemi"

    izlenen_id: Mapped[int] = mapped_column(ForeignKey("izlenen_urun.id", ondelete="CASCADE"), primary_key=True)
    tarih: Mapped[date] = mapped_column(Date, primary_key=True)
    fiyat: Mapped[Decimal] = mapped_column(Numeric(12, 2))  # kaynağın gösterdiği fiyat, TL
    birim_fiyat: Mapped[Decimal] = mapped_column(Numeric(12, 4))  # TL / birim


# --- Kişisel ayarlar: bütçe ve ürün eşleşmeleri ----------------------------


class Butce(Taban):
    """Kişinin aylık market bütçesi. Satır yoksa bütçe konmamıştır."""

    __tablename__ = "butce"
    __table_args__ = (CheckConstraint("aylik_sinir > 0", name="butce_pozitif"),)

    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanici.id", ondelete="CASCADE"), primary_key=True)
    aylik_sinir: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    guncelleme: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_simdi, onupdate=_simdi)


class UrunBagi(Taban):
    """Kişinin bir ürününü dış kaynaktaki (ŞOK rafı, hal, Open Prices) bir ürüne elle bağlar.
    Ad benzerliğiyle yapılan otomatik eşleşme yanlışsa düzeltmek için. `izlenen_id` boşsa
    "bu ürünü hiçbir dış ürünle karşılaştırma" demektir."""

    __tablename__ = "urun_bagi"

    kullanici_id: Mapped[int] = mapped_column(ForeignKey("kullanici.id", ondelete="CASCADE"), primary_key=True)
    urun_id: Mapped[int] = mapped_column(ForeignKey("urun.id", ondelete="CASCADE"), primary_key=True)
    izlenen_id: Mapped[int | None] = mapped_column(ForeignKey("izlenen_urun.id", ondelete="CASCADE"))
