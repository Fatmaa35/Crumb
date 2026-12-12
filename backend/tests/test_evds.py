import httpx
import pytest

from sepet import evds

# EVDS 2 kılavuzundaki yanıt biçimi: noktalar alt çizgi, aylık tarih "YYYY-A".
ORNEK_YANIT = {
    "totalCount": 3,
    "items": [
        {"Tarih": "2026-1", "TP_ORNEK_GIDA": "103.5", "UNIXTIME": {"$numberLong": "1767225600"}},
        {"Tarih": "2026-2", "TP_ORNEK_GIDA": "105.2"},
        {"Tarih": "2026-3", "TP_ORNEK_GIDA": None},
    ],
}


def test_seri_url_evds_tarih_bicimini_kullanir():
    url = evds.seri_url("https://ornek.tcmb/igmevdsms-dis/", "TP.ORNEK.GIDA", (2025, 1), (2026, 11))
    assert url == "https://ornek.tcmb/igmevdsms-dis/series=TP.ORNEK.GIDA&startDate=01-01-2025&endDate=01-11-2026&type=json"


def test_yanit_coz_bos_degerleri_atlar():
    assert evds.yanit_coz(ORNEK_YANIT, "TP.ORNEK.GIDA") == {(2026, 1): 103.5, (2026, 2): 105.2}


@pytest.mark.parametrize("metin,beklenen", [("2026-1", (2026, 1)), ("01-2026", (2026, 1)), ("01-12-2025", (2025, 12))])
def test_tarih_bicimleri(metin, beklenen):
    assert evds._ay_coz(metin) == beklenen


def test_seri_cek_anahtari_basliktan_gonderir():
    gorulen = {}

    def isle(istek: httpx.Request) -> httpx.Response:
        gorulen["key"] = istek.headers.get("key")
        return httpx.Response(200, json=ORNEK_YANIT)

    istemci = httpx.Client(transport=httpx.MockTransport(isle))
    veri = evds.seri_cek("https://ornek.tcmb/", "GIZLI", "TP.ORNEK.GIDA", (2026, 1), (2026, 3), istemci)
    assert gorulen["key"] == "GIZLI"
    assert veri[(2026, 2)] == 105.2


def test_seri_cek_bos_yanitta_hata_verir():
    istemci = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"items": []})))
    with pytest.raises(ValueError, match="veri döndürmedi"):
        evds.seri_cek("https://ornek.tcmb/", "k", "TP.YOK", (2026, 1), (2026, 2), istemci)
