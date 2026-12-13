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
    yield TestClient(app), Oturum
    app.dependency_overrides.clear()
