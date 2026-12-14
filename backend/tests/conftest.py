"""Testlerin ortak fikstürleri."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from sepet.api import app
from sepet.modeller import Taban
from sepet.veritabani import oturum


@pytest.fixture
def istemci_ve_oturum():
    motor = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Taban.metadata.create_all(motor)
    Oturum = sessionmaker(motor, expire_on_commit=False)

    def test_oturumu():
        with Oturum() as s:
            yield s

    app.dependency_overrides[oturum] = test_oturumu
    yield giris_yapmis_istemci("deneme"), Oturum
    app.dependency_overrides.clear()


def giris_yapmis_istemci(ad: str, parola: str = "parola-123") -> TestClient:
    """Hesap açar ve her isteğe anahtarı ekleyen bir istemci döner."""
    c = TestClient(app)
    yanit = c.post("/hesap/kayit", json={"ad": ad, "parola": parola})
    assert yanit.status_code == 201, yanit.text
    c.headers["Authorization"] = f"Bearer {yanit.json()['anahtar']}"
    return c
