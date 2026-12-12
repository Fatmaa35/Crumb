"""Kibar HTTP istemcisi: robots.txt'ye uyar, istekler arasında bekler,
kendini tanıtır ve site 'dur' dediğinde (403, 429, 503) hemen durur.
Giriş yapmaz, çerez saklamaz, engel aşmaya çalışmaz."""

import time
import urllib.robotparser
from collections.abc import Callable
from urllib.parse import urlsplit

import httpx

VARSAYILAN_KIMLIK = "sepet-takip/0.2 (kisisel fiyat takibi, ticari degil)"


class SiteDurdurdu(RuntimeError):
    """Site erişimi reddetti ya da yavaşlamamızı istedi. Toplama o gün biter."""


class RobotsIzinVermiyor(RuntimeError):
    pass


class NazikIstemci:
    def __init__(
        self,
        kimlik: str = VARSAYILAN_KIMLIK,
        bekleme_sn: float = 5.0,
        istemci: httpx.Client | None = None,
        uyu: Callable[[float], None] = time.sleep,
    ):
        if bekleme_sn < 1:
            raise ValueError("istekler arasında en az 1 saniye beklenmeli")
        self.kimlik = kimlik
        self.bekleme_sn = bekleme_sn
        self._istemci = istemci or httpx.Client(timeout=20, follow_redirects=False)
        self._uyu = uyu
        self._robots: dict[str, urllib.robotparser.RobotFileParser] = {}
        self._ilk_istek = True

    def _robots_icin(self, url: str) -> urllib.robotparser.RobotFileParser:
        p = urlsplit(url)
        kok = f"{p.scheme}://{p.netloc}"
        if kok not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            yanit = self._istemci.get(kok + "/robots.txt", headers={"User-Agent": self.kimlik})
            if yanit.status_code in (401, 403):
                rp.disallow_all = True  # robots.txt bile okunamıyorsa hiç girme
            elif yanit.status_code >= 400:
                rp.allow_all = True  # robots.txt yok: standart davranış
            else:
                rp.parse(yanit.text.splitlines())
            self._robots[kok] = rp
        return self._robots[kok]

    def izinli_mi(self, url: str) -> bool:
        return self._robots_icin(url).can_fetch(self.kimlik, url)

    def get(self, url: str, **kw) -> httpx.Response:
        if not self.izinli_mi(url):
            raise RobotsIzinVermiyor(f"robots.txt bu adrese izin vermiyor: {url}")
        if not self._ilk_istek:
            self._uyu(self.bekleme_sn)
        self._ilk_istek = False
        basliklar = {"User-Agent": self.kimlik, **kw.pop("headers", {})}
        yanit = self._istemci.get(url, headers=basliklar, **kw)
        if yanit.status_code in (403, 429, 503):
            raise SiteDurdurdu(f"{urlsplit(url).netloc} {yanit.status_code} döndü; bugünlük toplama durduruldu")
        yanit.raise_for_status()
        return yanit
