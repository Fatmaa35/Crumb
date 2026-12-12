from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

BIRIMLER = ("kg", "l", "adet")


class Taban(DeclarativeBase):
    pass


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
    kaynak: Mapped[str] = mapped_column(String(20), default="manuel")  # manuel | csv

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
