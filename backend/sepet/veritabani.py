from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from .ayarlar import ayarlar
from .modeller import Taban

motor = create_engine(ayarlar.database_url)
OturumYap = sessionmaker(motor, expire_on_commit=False)


def tablolari_kur(engine=motor) -> None:
    Taban.metadata.create_all(engine)


def oturum() -> Iterator[Session]:
    """FastAPI bağımlılığı: istek başına bir oturum."""
    with OturumYap() as s:
        yield s
