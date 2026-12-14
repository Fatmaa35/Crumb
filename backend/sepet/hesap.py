"""Basit hesaplar: kullanıcı adı ve parola, girişte verilen anahtar.

Bu uygulama çoğunlukla bir evin bilgisayarında çalışır ve aynı ağdaki telefonlardan açılır.
Amaç her kişinin fişlerini ayrı tutmak; dış kimlik servisine ya da ek pakete gerek yok:
- Parola scrypt ile özetlenir (Python'un kendi hashlib'i), düz metin hiçbir yerde tutulmaz.
- Girişte rastgele bir anahtar verilir; veritabanında yalnız SHA-256 özeti durur.
- Anahtar `ANAHTAR_GUN` gün geçerlidir; çıkışta silinir.
"""

import base64
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .modeller import GirisAnahtari, Kullanici

ANAHTAR_GUN = 30
EN_KISA_PAROLA = 8
_AD_DESENI = re.compile(r"^[a-z0-9._-]{3,40}$")
_SCRYPT = {"n": 2**14, "r": 8, "p": 1}


class HesapHatasi(ValueError):
    pass


def ad_duzelt(ad: str) -> str:
    """Giriş adını tek biçime getirir: 'Fatma' ile 'fatma' aynı hesaptır."""
    return ad.strip().replace("İ", "i").lower()


def parola_ozeti(parola: str) -> str:
    tuz = secrets.token_bytes(16)
    ozet = hashlib.scrypt(parola.encode(), salt=tuz, dklen=32, **_SCRYPT)
    b64 = lambda b: base64.b64encode(b).decode()  # noqa: E731
    return f"scrypt${_SCRYPT['n']}${_SCRYPT['r']}${_SCRYPT['p']}${b64(tuz)}${b64(ozet)}"


def parola_dogru(parola: str, kayitli: str) -> bool:
    try:
        tur, n, r, p, tuz, ozet = kayitli.split("$")
        if tur != "scrypt":
            return False
        hesaplanan = hashlib.scrypt(
            parola.encode(), salt=base64.b64decode(tuz), dklen=32, n=int(n), r=int(r), p=int(p)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(hesaplanan, base64.b64decode(ozet))


def kullanici_olustur(s: Session, ad: str, parola: str) -> Kullanici:
    ad = ad_duzelt(ad)
    if not _AD_DESENI.match(ad):
        raise HesapHatasi("Kullanıcı adı 3-40 karakter olmalı: harf (Türkçe harfsiz), rakam, nokta, tire ya da alt çizgi.")
    if len(parola) < EN_KISA_PAROLA:
        raise HesapHatasi(f"Parola en az {EN_KISA_PAROLA} karakter olmalı.")
    if s.scalar(select(Kullanici).where(Kullanici.ad == ad)) is not None:
        raise HesapHatasi("Bu kullanıcı adı alınmış.")
    k = Kullanici(ad=ad, parola_ozeti=parola_ozeti(parola))
    s.add(k)
    s.flush()
    return k


def kullanici_bul(s: Session, ad: str) -> Kullanici | None:
    return s.scalar(select(Kullanici).where(Kullanici.ad == ad_duzelt(ad)))


def _anahtar_ozeti(anahtar: str) -> str:
    return hashlib.sha256(anahtar.encode()).hexdigest()


def _simdi() -> datetime:
    return datetime.now(timezone.utc)


def _utc(an: datetime) -> datetime:
    # SQLite saat dilimini saklamaz; okunan değeri UTC kabul et.
    return an if an.tzinfo else an.replace(tzinfo=timezone.utc)


def giris(s: Session, ad: str, parola: str) -> tuple[Kullanici, str]:
    """Doğruysa (kullanıcı, anahtar) döner. Ad mı parola mı yanlış, söylenmez."""
    k = kullanici_bul(s, ad)
    if k is None or not parola_dogru(parola, k.parola_ozeti):
        raise HesapHatasi("Kullanıcı adı ya da parola yanlış.")
    anahtar = secrets.token_urlsafe(32)
    s.add(GirisAnahtari(ozet=_anahtar_ozeti(anahtar), kullanici_id=k.id, son_gecerlilik=_simdi() + timedelta(days=ANAHTAR_GUN)))
    # Süresi geçmiş anahtarları temizle
    s.execute(delete(GirisAnahtari).where(GirisAnahtari.kullanici_id == k.id, GirisAnahtari.son_gecerlilik < _simdi()))
    s.flush()
    return k, anahtar


def anahtar_dogrula(s: Session, anahtar: str) -> Kullanici | None:
    kayit = s.get(GirisAnahtari, _anahtar_ozeti(anahtar))
    if kayit is None or _utc(kayit.son_gecerlilik) < _simdi():
        return None
    return kayit.kullanici


def cikis(s: Session, anahtar: str) -> None:
    s.execute(delete(GirisAnahtari).where(GirisAnahtari.ozet == _anahtar_ozeti(anahtar)))


def parola_degistir(s: Session, k: Kullanici, eski: str, yeni: str) -> None:
    if not parola_dogru(eski, k.parola_ozeti):
        raise HesapHatasi("Şu anki parola yanlış.")
    if len(yeni) < EN_KISA_PAROLA:
        raise HesapHatasi(f"Parola en az {EN_KISA_PAROLA} karakter olmalı.")
    k.parola_ozeti = parola_ozeti(yeni)
    # Başka cihazlardaki açık girişler kapanır
    s.execute(delete(GirisAnahtari).where(GirisAnahtari.kullanici_id == k.id))
