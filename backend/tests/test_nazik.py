import httpx
import pytest

from sepet.toplayici.nazik import NazikIstemci, RobotsIzinVermiyor, SiteDurdurdu

ROBOTS = "User-agent: *\nDisallow: /arama\n"


def istemci(isleyici, bekleyisler):
    return NazikIstemci(
        bekleme_sn=5, istemci=httpx.Client(transport=httpx.MockTransport(isleyici)), uyu=bekleyisler.append
    )


def test_robots_ve_bekleme_ve_kimlik():
    gorulen = []

    def isleyici(istek):
        gorulen.append((istek.url.path, istek.headers["user-agent"]))
        if istek.url.path == "/robots.txt":
            return httpx.Response(200, text=ROBOTS)
        return httpx.Response(200, text="ok")

    bekle = []
    c = istemci(isleyici, bekle)
    c.get("https://ornek.test/a-p-1")
    c.get("https://ornek.test/b-p-2")
    assert [p for p, _ in gorulen] == ["/robots.txt", "/a-p-1", "/b-p-2"]  # robots bir kez okunur
    assert all("sepet-takip" in ua for _, ua in gorulen)
    assert bekle == [5]  # ilk istekten sonra her istek öncesi bekler

    with pytest.raises(RobotsIzinVermiyor):
        c.get("https://ornek.test/arama?q=sut")


@pytest.mark.parametrize("kod", [403, 429, 503])
def test_site_dur_derse_durur(kod):
    def isleyici(istek):
        if istek.url.path == "/robots.txt":
            return httpx.Response(200, text=ROBOTS)
        return httpx.Response(kod)

    with pytest.raises(SiteDurdurdu):
        istemci(isleyici, []).get("https://ornek.test/a-p-1")


def test_robots_okunamiyorsa_girmez():
    def isleyici(istek):
        return httpx.Response(403)

    with pytest.raises(RobotsIzinVermiyor):
        istemci(isleyici, []).get("https://ornek.test/a-p-1")


def test_cok_kisa_bekleme_reddedilir():
    with pytest.raises(ValueError):
        NazikIstemci(bekleme_sn=0.1)
