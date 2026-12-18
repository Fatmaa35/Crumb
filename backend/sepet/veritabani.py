from collections.abc import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from .ayarlar import ayarlar
from .modeller import KAYNAK_KISITI, Taban

# Neon gibi boşta uyuyan veritabanları bağlantıyı kapatır; kullanmadan önce yoklanır.
motor = create_engine(ayarlar.database_url, pool_pre_ping=True)
OturumYap = sessionmaker(motor, expire_on_commit=False)


def tablolari_kur(engine=motor) -> None:
    """Eksik tabloları kurar. Var olan PostgreSQL veritabanını yeni sürüme getirir: hesaplardan önce
    kurulmuş `fis` tablosuna sahip ve eklenme sütunlarını ekler, izlenen kaynak listesinin kısıtını
    günceller. Böylece güncellemede veritabanını silmek gerekmez; eski fişler silinmez."""
    Taban.metadata.create_all(engine)
    if engine.dialect.name == "postgresql":
        with engine.begin() as c:
            c.execute(text(
                "ALTER TABLE fis ADD COLUMN IF NOT EXISTS kullanici_id INTEGER REFERENCES kullanici(id) ON DELETE CASCADE"
            ))
            c.execute(text("ALTER TABLE fis ADD COLUMN IF NOT EXISTS eklenme TIMESTAMPTZ"))
            c.execute(text("CREATE INDEX IF NOT EXISTS ix_fis_kullanici_id ON fis (kullanici_id)"))
            c.execute(text("ALTER TABLE izlenen_urun DROP CONSTRAINT IF EXISTS izlenen_kaynak"))
            c.execute(text(f"ALTER TABLE izlenen_urun ADD CONSTRAINT izlenen_kaynak CHECK ({KAYNAK_KISITI})"))


def oturum() -> Iterator[Session]:
    """FastAPI bağımlılığı: istek başına bir oturum."""
    with OturumYap() as s:
        yield s
