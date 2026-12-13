"""Fiş fotoğrafından okuma: metin ayrıştırma, CSV aktarımı ve API uçları.

Ayrıştırma testleri OCR'ın döndürdüğü satır metinleriyle çalışır, OCR kurulu olmasa da koşar.
Uçtan uca okuma testi yalnız `pip install -e ".[ocr]"` ve bir eşaralıklı yazı tipi varsa koşar.
"""

import io
import random
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import func, select

from sepet.fis_okuma.ayristir import ad_duzelt, ayristir, paket_tahmin, sayi
from sepet.iceaktar import fis_csv_ekle, fis_csv_metni, fis_csv_oku
from sepet.modeller import Fis
from sepet.servis import SatirGirdi

BAS = ["ÖRNEK MARKET A.Ş.", "MERKEZ MAH. ÖRNEK CAD. NO:1", "TARİH : 14.03.2026  SAAT : 18:42", "FİŞ NO : 0042", "-" * 30]


def fis(*govde, toplam=None):
    son = ["-" * 30, "TOPKDV  *1,20"]
    if toplam is not None:
        son.append(f"TOPLAM  *{toplam}")
    return BAS + list(govde) + son + ["NAKİT  *200,00"]


def test_sayi_turkce_ve_bozuk_ondalik():
    assert sayi("1.234,50") == 1234.5
    assert sayi("79,90") == 79.9
    assert sayi("79, 90") == 79.9
    assert sayi("79'90") == 79.9


def test_basit_fis_tarih_ve_toplam_tutuyor():
    f = ayristir(fis("SÜT 1 L  %01  *39,95", "EKMEK 250 G  %01  *15,00", toplam="54,95"))
    assert f.tarih == date(2026, 3, 14)
    assert [(s.urun, s.tutar) for s in f.satirlar] == [("SÜT 1 L", 39.95), ("EKMEK 250 G", 15.0)]
    assert f.toplam == 54.95 and f.toplam_tutuyor
    sut, ekmek = f.satirlar
    assert (sut.birim, sut.paket_miktari) == ("l", 1.0)
    assert (ekmek.birim, ekmek.paket_miktari) == ("kg", 0.25)
    assert not f.uyarilar


@pytest.mark.parametrize("once", [True, False])
def test_miktar_satiri_once_ya_da_sonra(once):
    miktar, urun = "2 AD X 39,95", "SÜT 1 L  %01  *79,90"
    yogurt = "YOĞURT 1 KG  %01  *60,00"
    govde = [miktar, urun, yogurt] if once else [urun, miktar, yogurt]
    f = ayristir(fis(*govde, toplam="139,90"))
    assert [(s.urun, s.adet, s.tutar) for s in f.satirlar] == [("SÜT 1 L", 2, 79.9), ("YOĞURT 1 KG", 1, 60.0)]
    assert f.toplam_tutuyor


def test_tartilan_urun_kilosu_paket_miktari_olur():
    f = ayristir(fis("1,350 KG X 44,90", "DOMATES  %01  *60,62", toplam="60,62"))
    s = f.satirlar[0]
    assert (s.birim, s.adet, s.paket_miktari, s.tutar) == ("kg", 1, 1.35, 60.62)


def test_indirim_onceki_satirdan_dusulur():
    f = ayristir(fis("PEYNİR 500 G  %01  *200,00", "İNDİRİM  -20,00", toplam="180,00"))
    assert [(s.urun, s.tutar) for s in f.satirlar] == [("PEYNİR 500 G", 180.0)]
    assert f.toplam_tutuyor


@pytest.mark.parametrize("kdv", ["%01", "% 10", "401", "620", "$01", "%20"])
def test_kdv_isareti_ocr_bozulsa_da_ad_kismina_girmez(kdv):
    f = ayristir(fis(f"ÇAY 1 KG  {kdv}  *250,00", toplam="250,00"))
    assert f.satirlar[0].urun == "ÇAY 1 KG"


def test_okunamayan_tutar_miktar_x_birim_fiyattan_bulunur():
    f = ayristir(fis("3 AD X 12,50", "SODA 200 ML  %01  *", "SU 5 L  %01  *30,00", toplam="67,50"))
    soda = f.satirlar[0]
    assert soda.tutar == 37.5 and soda.adet == 3
    assert any("miktar × birim fiyat" in u for u in soda.uyarilar)


def test_tek_okunamayan_tutar_toplamdan_bulunur():
    f = ayristir(fis("MAKARNA 500 G  %01  *", "SU 5 L  %01  *30,00", toplam="52,50"))
    makarna = f.satirlar[0]
    assert makarna.tutar == 22.5
    assert any("TOPLAM" in u for u in makarna.uyarilar)


def test_toplam_tutmazsa_fark_uyarisi():
    f = ayristir(fis("SÜT 1 L  %01  *39,95", toplam="99,95"))
    assert f.toplam_tutuyor is False
    assert any("60,00" in u or "60.00" in u for u in f.uyarilar)


def test_anahtar_kelimeler_ocr_hatasina_toleransli():
    satirlar = BAS + ["SÜT 1 L  %01  *39,95", "T0PKDV  *0,40", "T0PLAM  *39,95", "NAKİT  *50,00"]
    f = ayristir(satirlar)
    assert [s.urun for s in f.satirlar] == ["SÜT 1 L"]
    assert f.toplam == 39.95


def test_ad_duzeltme_ve_paket_tahmini():
    assert ad_duzelt("YOČURT") == "YOĞURT"
    assert paket_tahmin("AYÇİÇEK YAĞI 1 L") == ("l", 1.0)
    assert paket_tahmin("KOLA 330 ML") == ("l", 0.33)
    assert paket_tahmin("YUMURTA 15'Lİ") == ("adet", 15.0)
    assert paket_tahmin("MARUL") is None


def test_onaylanan_satirlar_sablon_csvsine_yazilir_ve_geri_okunur(tmp_path: Path):
    satirlar = [
        SatirGirdi("Süt 1 L", "l", 2, 1, 79.9),
        SatirGirdi('Peynir; "tam yağlı"', "kg", 1, 0.5, 180),
    ]
    yol = tmp_path / "fislerim.csv"
    fis_csv_ekle(yol, date(2026, 3, 14), "Örnek Market", "Merkez", satirlar)
    fis_csv_ekle(yol, date(2026, 3, 20), "Örnek Market", "", satirlar[:1])
    metin = yol.read_bytes()
    assert metin.startswith(b"\xef\xbb\xbf")  # Excel Türkçe harfleri doğru açsın
    assert "79,9" in metin.decode("utf-8-sig") and ";" in metin.decode("utf-8-sig")
    fisler = fis_csv_oku(yol)
    assert len(fisler) == 2
    ilk = fisler[(date(2026, 3, 14), "Örnek Market", "Merkez")]
    assert [(s.urun, s.adet, s.paket_miktari, s.tutar) for s in ilk] == [
        ("Süt 1 L", 2, 1, 79.9), ('Peynir; "tam yağlı"', 1, 0.5, 180),
    ]


def test_virgullu_dosyaya_eklemek_hata_verir(tmp_path: Path):
    yol = tmp_path / "eski.csv"
    yol.write_text("tarih,zincir,sube,urun,birim,adet,paket_miktari,tutar\n", encoding="utf-8")
    with pytest.raises(ValueError):
        fis_csv_ekle(yol, date(2026, 3, 14), None, "", [SatirGirdi("Süt", "l", 1, 1, 40)])


def test_okunan_ad_kayitli_urune_eslesir(istemci_ve_oturum):
    from sepet import servis

    _, Oturum = istemci_ve_oturum
    with Oturum.begin() as s:
        servis.urun_bul_ya_da_yap(s, "AYÇİÇEK YAĞI 1 L", "l")
    with Oturum() as s:
        assert servis.urun_eslestir(s, "AYCICEK YAGI 1 L") == "AYÇİÇEK YAĞI 1 L"
        assert servis.urun_eslestir(s, "AYÇİÇEK YAĞI 1 L", birim="kg") is None
        assert servis.urun_eslestir(s, "ZEYTİNYAĞI 1 L") is None


def _kamera_fisi(c, **ek):
    govde = {
        "tarih": "2026-03-14", "zincir": "Örnek Market", "kaynak": "kamera",
        "satirlar": [{"urun": "Süt 1 L", "birim": "l", "adet": 2, "paket_miktari": 1, "tutar": 79.9}],
    }
    return c.post("/fisler", json=govde | ek)


def test_ayni_fis_ikinci_kez_kaydedilmez_istenirse_kaydedilir(istemci_ve_oturum):
    c, _ = istemci_ve_oturum
    assert _kamera_fisi(c).status_code == 201
    ikinci = _kamera_fisi(c)
    assert ikinci.status_code == 409
    assert "zaten" in ikinci.json()["detail"]
    assert _kamera_fisi(c, tekrar=True).status_code == 201


def test_fis_csv_ucu_sablon_dosyasi_doner(istemci_ve_oturum, tmp_path: Path):
    c, _ = istemci_ve_oturum
    yanit = c.post("/fis-csv", json={
        "tarih": "2026-03-14", "zincir": "Örnek Market",
        "satirlar": [{"urun": "Süt 1 L", "birim": "l", "adet": 2, "paket_miktari": 1, "tutar": 79.9}],
    })
    assert yanit.status_code == 200
    assert "fis_2026-03-14.csv" in yanit.headers["content-disposition"]
    yol = tmp_path / "indirilen.csv"
    yol.write_bytes(yanit.content)
    assert list(fis_csv_oku(yol)) == [(date(2026, 3, 14), "Örnek Market", "")]
    assert fis_csv_metni(date(2026, 3, 14), "Örnek Market", "", [SatirGirdi("Süt 1 L", "l", 2, 1, 79.9)]) \
        == yanit.content.decode("utf-8-sig")


def test_fis_oku_bozuk_dosyayi_reddeder(istemci_ve_oturum):
    pytest.importorskip("cv2")
    c, _ = istemci_ve_oturum
    yanit = c.post("/fis-oku", files={"foto": ("fis.jpg", b"bu bir resim degil", "image/jpeg")})
    assert yanit.status_code == 422
    assert "açılamadı" in yanit.json()["detail"]


def _sentetik_fis(tohum: int):
    pytest.importorskip("rapidocr")
    from olcum import sentetik_fis

    fontlar = [f for f in sentetik_fis.FONTLAR if Path(f).exists()]
    if not fontlar:
        pytest.skip("eşaralıklı yazı tipi yok")
    rng = random.Random(tohum)
    satirlar, dogru = sentetik_fis.fis_metni(rng)
    img = sentetik_fis.fis_ciz(satirlar, fontlar[0])
    return sentetik_fis.fotografla(img, rng, "kolay"), dogru


def test_fis_oku_ucu_fotograftan_satirlari_doner_ve_kaydetmez(istemci_ve_oturum):
    foto, dogru = _sentetik_fis(7)
    c, Oturum = istemci_ve_oturum
    yanit = c.post("/fis-oku", files={"foto": ("fis.jpg", io.BytesIO(foto), "image/jpeg")})
    assert yanit.status_code == 200, yanit.text
    v = yanit.json()
    assert v["tarih"] == dogru.tarih
    assert v["fis_toplami"] == dogru.toplam
    assert sorted(s["tutar"] for s in v["satirlar"]) == sorted(d.tutar for d in dogru.satirlar)
    assert v["toplam_tutuyor"] is True
    with Oturum() as s:  # onaylanmadan hiçbir şey kaydedilmez
        assert s.scalar(select(func.count()).select_from(Fis)) == 0


def test_cli_fis_oku_csvye_ekler(tmp_path: Path, monkeypatch):
    foto, dogru = _sentetik_fis(11)
    from sepet import cli

    yol = tmp_path / "fis.jpg"
    yol.write_bytes(foto)
    cikti = tmp_path / "fislerim.csv"
    monkeypatch.setattr("sys.argv", ["sepet", "fis-oku", str(yol), "--cikti", str(cikti), "--zincir", "Örnek Market"])
    cli.main()
    fisler = fis_csv_oku(cikti)
    (anahtar, satirlar), = fisler.items()
    assert anahtar[0] == date.fromisoformat(dogru.tarih) and anahtar[1] == "Örnek Market"
    assert round(sum(s.tutar for s in satirlar), 2) == dogru.toplam
