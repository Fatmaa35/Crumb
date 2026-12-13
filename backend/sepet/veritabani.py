from collections.abc import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from .ayarlar import ayarlar
from .modeller import KAYNAK_KISITI, Taban

motor = create_engine(ayarlar.database_url)
OturumYap = sessionmaker(motor, expire_on_commit=False)


def tablolari_kur(engine=motor) -> None:
    """Eksik tabloları kurar. Var olan PostgreSQL veritabanında izlenen kaynak listesinin
    kısıtını günceller; böylece yeni bir kaynak eklendiğinde veritabanını silmek gerekmez."""
    Taban.metadata.create_all(engine)
    if engine.dialect.name == "postgresql":
        with engine.begin() as c:
            c.execute(text("ALTER TABLE izlenen_urun DROP CONSTRAINT IF EXISTS izlenen_kaynak"))
            c.execute(text(f"ALTER TABLE izlenen_urun ADD CONSTRAINT izlenen_kaynak CHECK ({KAYNAK_KISITI})"))


def oturum() -> Iterator[Session]:
    """FastAPI bağımlılığı: istek başına bir oturum."""
    with OturumYap() as s:
        yield s
