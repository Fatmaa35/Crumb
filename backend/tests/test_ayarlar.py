import pytest

from sepet.ayarlar import Ayarlar


@pytest.mark.parametrize("verilen", [
    "postgres://k:p@dpg-abc-a/crumb",
    "postgresql://k:p@dpg-abc-a/crumb",
    "postgresql+psycopg://k:p@dpg-abc-a/crumb",
])
def test_veritabani_adresine_surucu_eklenir(verilen):
    assert Ayarlar(database_url=verilen).database_url == "postgresql+psycopg://k:p@dpg-abc-a/crumb"


def test_sqlite_adresi_degismez():
    assert Ayarlar(database_url="sqlite://").database_url == "sqlite://"
