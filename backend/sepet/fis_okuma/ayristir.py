"""OCR'dan gelen fiş metnini satırlara ayırır: ürün, adet, paket içeriği, tutar.

Türkiye'deki yazar kasa fişleri (ÖKC) kabaca şöyledir:

    ÖRNEK MARKET A.Ş.
    TARİH : 05.01.2026   SAAT : 18:42
    2 AD X 39,95
    SÜT TAM YAĞLI 1 L          %01  *79,90
    1,350 KG X 44,90
    DOMATES KG                 %01  *60,62
    İNDİRİM                         -5,00
    TOPKDV                           *1,35
    TOPLAM                         *135,52

Miktar satırı ("2 AD X 39,95", "1,350 KG X 44,90") çoğu kasada üründen önce, bazılarında
sonra basılır; ikisi de desteklenir. İndirim satırı bir önceki ürünün tutarından düşülür,
çünkü endeks ödenen tutarla hesaplanır.

Bu modül yalnız metinle çalışır, görüntü görmez. Böylece kasa biçimleri görüntü
olmadan test edilebilir.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date

# Fiyat: satır sonunda, önünde '*' olabilir. OCR '*' işaretini '+', '#', 'x' ya da '¥' okuyabilir.
# OCR virgülden sonra boşluk bırakabilir ("154, 44") ya da virgülü kesme işareti okuyabilir ("60'68").
_FIYAT = r"(?P<eksi>-)?\s*[*+#xX¥]?\s*(?P<fiyat>\d{1,3}(?:[.\s]\d{3})*[,']\s?\d{2}|\d+[.,']\s?\d{2})"
_FIYAT_SONDA = re.compile(_FIYAT + r"\s*$")
# KDV oranı: %01, %1, %10, %20. OCR '%' işaretini '4', 'X' ya da '°' okuyabilir; bu yüzden yalnız '%' ile kabul edilir.
_KDV = re.compile(
    r"(?:\s[%X°#]\s?(?:0[18]|1[08]?|20|[18])"
    # Gerçek fişlerde '%' sık sık küçük x, z ya da Z okunur ('x08', 'Z08'); bunlar iki haneli
    # oranla birlikte kabul edilir.
    r"|\s[xzZ](?:0[18]|1[08]|20)"
    # OCR '%' işaretini 2, 4, 6, 8, $ ya da & okuyabilir ('401', '620', '208'); bu yalnız ayrı bir sütun
    # olarak (iki boşlukla) duruyorsa KDV sayılır, ürün adındaki sayılarla karışmasın diye.
    r"|\s{2,}[%$&2468°#xXzZ]?(?:0[18]|1[08]|20))[.,。]?\s*$"
)
_KDV_ORTA = re.compile(r"\s%\s?\d{1,2}(?!\d)|\s{2,}[%$&2468°#xXzZ]?(?:0[18]|1[08]|20)(?=\s{2,})")
_MIKTAR = re.compile(
    # Birim OCR'da bozulabilir: KG → K6, KC, KÇ. Bazı kasalar birim fiyatın sonuna TL basar.
    r"^\s*(?P<miktar>\d+(?:[.,]\d{1,3})?)\s*(?P<birim>ADET|AD|KG|K6|KC|KÇ|KİLO|GR|G|LT|L)?\.?\s*[xX*×]\s*"
    r"[*]?\s*(?P<birim_fiyat>\d{1,3}(?:[.\s]\d{3})*[,']\s?\d{2}|\d+[.,']\s?\d{2})\s*(?:TL|T1|TI|₺)?\.?\s*$",
    re.IGNORECASE,
)
_TARIH = re.compile(r"(?<!\d)(\d{2})\s?[./-]\s?(\d{2})\s?[./-]\s?(\d{4})(?!\d)")

# Ürün bölgesini bitiren satırlar. 'TOPLAM' tek başına; 'TOPKDV' ve 'ARA TOPLAM' de bitirir.
# Bu desenler _anahtar() ile katlanmış metne uygulanır (yalnız ASCII büyük harf).
# OCR 'TOPLAM'ı 'TOPLM' ya da 'TOPLAN' okuyabilir.
_BITIS = re.compile(r"^\s*(TOP\s?KDV|ARA\s?TOPL\s?A?[MN]|TOPL\s?A?[MN]\b|KDV\b|NAKIT|KREDI|PARA\s?UST)")
_TOPLAM = re.compile(r"^\s*TOPL\s?A?[MN]\b")
_INDIRIM = re.compile(r"INDIRIM|IND\.|KAMPANYA|ISKONTO")
# Ürün satırı olmayan, fiyat taşıyabilen başlık satırları.
_ATLA = re.compile(r"FIS\s?NO|SAAT|TARIH|V\.?\s?D\b|VERGI|MERSIS|TEL\b|Z\s?NO|EKU")

# Bilinen zincirler: fiş başlığında geçerse zincir adı olarak önerilir.
ZINCIRLER = {
    "SOK": "ŞOK", "BIM": "BİM", "A101": "A101", "MIGROS": "Migros", "CARREFOURSA": "CarrefourSA",
    "METRO": "Metro", "FILE": "File", "HAKMAR": "Hakmar", "TARIM KREDI": "Tarım Kredi",
    "BIZIM TOPTAN": "Bizim Toptan", "ONUR": "Onur", "MACROCENTER": "Macrocenter", "KIM": "Kim",
}

# Ürün adındaki paket bilgisi: "500 G", "1,5 LT", "250ML", "15'Lİ", "10 LU".
_PAKET = re.compile(
    r"(?<![\d,.])(?P<sayi>\d+(?:[.,]\d+)?)\s*(?P<birim>KG|GR|G|GRAM|LT|L|LİTRE|LITRE|ML|CL|CC)(?![A-ZÇĞİÖŞÜ])",
    re.IGNORECASE,
)
_ADETLI = re.compile(r"(?<!\d)(?P<sayi>\d{1,3})\s*['’`]?\s*(?:L[İIUÜO0]|ADET|AD)(?![A-ZÇĞİÖŞÜ])", re.IGNORECASE)
_PAKET_CARPAN = {"kg": ("kg", 1.0), "gr": ("kg", 0.001), "g": ("kg", 0.001), "gram": ("kg", 0.001),
                 "lt": ("l", 1.0), "l": ("l", 1.0), "litre": ("l", 1.0), "ml": ("l", 0.001),
                 "cl": ("l", 0.01), "cc": ("l", 0.001)}


@dataclass
class OkunanSatir:
    urun: str
    tutar: float
    adet: float = 1.0
    paket_miktari: float = 1.0
    birim: str = "adet"
    # Kullanıcının bakması gereken noktalar; boşsa satır kendi içinde tutarlı.
    uyarilar: list[str] = field(default_factory=list)
    # 0-1 arası. OCR güveni ve tutarlılık denetimlerinden.
    guven: float = 1.0
    ham: str = ""
    miktar_okundu: bool = False  # adet/ağırlık ayrı bir miktar satırından okundu


@dataclass
class OkunanFis:
    satirlar: list[OkunanSatir]
    tarih: date | None = None
    zincir: str | None = None
    toplam: float | None = None  # fişte yazan TOPLAM
    uyarilar: list[str] = field(default_factory=list)

    @property
    def hesaplanan_toplam(self) -> float:
        return round(sum(s.tutar for s in self.satirlar), 2)

    @property
    def toplam_tutuyor(self) -> bool | None:
        """Satır tutarlarının toplamı fişteki TOPLAM'a eşitse fiyatlar büyük olasılıkla doğru okunmuştur."""
        if self.toplam is None:
            return None
        return abs(self.hesaplanan_toplam - self.toplam) < 0.005


def sayi(metin: str) -> float:
    """'1.234,50', '1 234,50', '79,90', '79.90' ve OCR'ın bozduğu '79, 90', "79'90" biçimlerini okur."""
    metin = metin.strip().replace(" ", "").replace("'", ",")
    if "," in metin:
        metin = metin.replace(".", "").replace(",", ".")
    return float(metin)


def _sade(metin: str) -> str:
    """Karşılaştırma için: büyük harf, Türkçe harfler ASCII'ye."""
    metin = metin.replace("İ", "I").replace("ı", "i").upper()
    return "".join(c for c in unicodedata.normalize("NFKD", metin) if not unicodedata.combining(c))


def _anahtar(metin: str) -> str:
    """Anahtar kelime eşleştirmek için: harf katlanmış, OCR'ın harf yerine okuduğu rakamlar harfe çevrilmiş.
    'T0PKDV' → 'TOPKDV', 'NAKİT' → 'NAKIT'."""
    return _sade(metin).translate(str.maketrans({"0": "O", "1": "I", "5": "S", "8": "B"}))


def _duzelt_rakamlar(metin: str) -> str:
    """Fiyat ve miktar bölgesindeki tipik OCR karışıklıkları: O→0, l/I→1, S→5 (yalnız rakam bağlamında)."""
    def degistir(m: re.Match) -> str:
        return m.group(0).translate(str.maketrans({"O": "0", "o": "0", "l": "1", "I": "1", "S": "5", "B": "8"}))
    metin = re.sub(r"(?<=[\d*,.])[OolISB](?=[\d,.])|(?<=[*])[OolISB]|[OolISB](?=,\d{2}\s*$)", degistir, metin)
    # Satır sonundaki yıldızlı fiyatta virgül '/' okunabilir: '*1/80' → '*1,80'.
    return re.sub(r"(?<=[*+#])(\d{1,4})/(\d{2})\s*$", r"\1,\2", metin)


# Çok dilli OCR modeli Türkçede olmayan benzer harfler okuyabilir: Ğ yerine Č, Ş yerine Š gibi.
_TURKCE_HARF = str.maketrans({"Č": "Ğ", "č": "ğ", "Ǧ": "Ğ", "ǧ": "ğ", "Ğ": "Ğ", "Š": "Ş", "š": "ş", "Ș": "Ş",
                              "ș": "ş", "Ţ": "Ş", "Ć": "Ç", "ć": "ç", "Ö": "Ö", "Ō": "Ö", "Ū": "Ü", "Ì": "İ", "Í": "İ"})
_BUYUK = str.maketrans({"i": "İ", "ı": "I"})


def ad_duzelt(ad: str) -> str:
    """Ürün adındaki OCR harf hatalarını düzeltir. Fişler büyük harfle basılır; büyük harfli bir
    kelimenin içine karışan küçük harfler Türkçe kurala göre büyütülür ('TEREYAğI' → 'TEREYAĞI')."""
    ad = ad.translate(_TURKCE_HARF)
    # Paket boyutundaki 1 rakamı I ya da l okunabilir: 'SUT ILT' → 'SUT 1LT'.
    ad = re.sub(r"(?<![A-Za-zÇĞİÖŞÜçğıöşü\d])[Il](?=(?:LT|L|KG|GR|G|ML)(?![A-Za-zÇĞİÖŞÜçğıöşü]))", "1", ad)
    # Satır başındaki tek başına dikey çizgi benzeri karakter kenar gürültüsüdür ('I SUT 1LT').
    ad = re.sub(r"^[Il|!¦]\s+(?=\S)", "", ad)
    kelimeler = []
    for k in ad.split(" "):
        harfler = [c for c in k if c.isalpha()]
        if harfler and sum(c.isupper() for c in harfler) > len(harfler) / 2:
            k = k.translate(_BUYUK).upper()
        kelimeler.append(k)
    return re.sub(r"\s{2,}", " ", " ".join(kelimeler)).strip()


def _fiyat_ayir(satir: str) -> tuple[str, float, bool] | None:
    """Satır sonundaki fiyatı ayırır: (kalan metin, fiyat, eksi mi)."""
    m = _FIYAT_SONDA.search(satir)
    if not m:
        return None
    return satir[: m.start()].rstrip(" *.-"), sayi(m.group("fiyat")), bool(m.group("eksi"))


def paket_tahmin(ad: str) -> tuple[str, float] | None:
    """Ürün adından birim ve paket içeriği: 'MAKARNA 500 G' → ('kg', 0.5)."""
    m = None
    for m in _PAKET.finditer(ad):
        pass  # en sondaki eşleşme ürün boyutudur ("1 L SÜT 3 AL" gibi durumlar nadir)
    if m:
        birim, carpan = _PAKET_CARPAN[_sade(m.group("birim")).lower()]
        return birim, round(sayi(m.group("sayi")) * carpan, 4)
    a = _ADETLI.search(ad)
    if a and int(a.group("sayi")) > 1:
        return "adet", float(a.group("sayi"))
    return None


# Şirket unvanları: OCR boşlukları yutsa da ('SOKMARKETLERTIC') unvanın başı tanınır.
_UNVANLAR = {"SOKMARKET": "ŞOK", "BIMBIRLESIK": "BİM", "YENIMAGAZACILIK": "A101", "MIGROSTICARET": "Migros"}


def _zincir_bul(bas_satirlar: list[str]) -> str | None:
    for satir in bas_satirlar:
        sade = _sade(satir)
        bitisik = re.sub(r"[^A-Z0-9]", "", sade)
        for unvan, ad in _UNVANLAR.items():
            if unvan in bitisik:
                return ad
        for anahtar, ad in ZINCIRLER.items():
            if re.search(rf"(?<![A-Z]){anahtar}(?![A-Z])", sade):
                return ad
    return None


# OCR tarih ayracını ('/') sık sık 1, 7, l ya da I okur: '27/07/2024' → '2710712024'.
# Bu biçim barkodla karışmasın diye yalnız TARİH yazan satırda aranır.
_TARIH_BITISIK = re.compile(r"(?<!\d)(\d{2})[17lI|](\d{2})[17lI|](\d{4})(?!\d)")


def _tarih_bul(satirlar: list[str]) -> date | None:
    def gecerli(g: str, a: str, y: str) -> date | None:
        try:
            d = date(int(y), int(a), int(g))
        except ValueError:
            return None
        return d if 2000 <= d.year <= 2100 else None

    for satir in satirlar:
        for g, a, y in _TARIH.findall(satir):
            if d := gecerli(g, a, y):
                return d
    for satir in satirlar:
        if "TARIH" in _anahtar(satir):
            for g, a, y in _TARIH_BITISIK.findall(re.sub(r"\s", "", satir)):
                if d := gecerli(g, a, y):
                    return d
    return None


def _miktar_birimi(m: re.Match) -> str:
    """Miktar satırındaki birim, OCR bozukları düzeltilmiş: 'K6' ve 'KÇ' → 'kg'."""
    birim = _sade(m.group("birim") or "").lower()
    return "kg" if birim in ("k6", "kc") else birim


def _miktar_tutari(m: re.Match) -> float:
    miktar = sayi(m.group("miktar"))
    if _miktar_birimi(m) in ("gr", "g"):
        miktar /= 1000
    return round(miktar * sayi(m.group("birim_fiyat")), 2)


def _uygula_miktar(satir: OkunanSatir, m: re.Match) -> None:
    miktar = sayi(m.group("miktar"))
    birim = _miktar_birimi(m)
    birim_fiyat = sayi(m.group("birim_fiyat"))
    satir.miktar_okundu = True
    if birim in ("kg", "kilo", "gr", "g"):
        if birim in ("gr", "g"):
            miktar = miktar / 1000
        satir.birim, satir.adet, satir.paket_miktari = "kg", 1.0, round(miktar, 3)
    elif birim in ("lt", "l"):
        satir.birim, satir.adet, satir.paket_miktari = "l", 1.0, round(miktar, 3)
    else:
        satir.adet = miktar
    beklenen = round(miktar * birim_fiyat, 2)
    if abs(beklenen - satir.tutar) > 0.011 + 0.005 * miktar:
        satir.uyarilar.append(
            f"miktar × birim fiyat ({m.group('miktar')} × {m.group('birim_fiyat')} = {beklenen:.2f}) tutarla uyuşmuyor"
        )
        satir.guven = min(satir.guven, 0.5)


def _toplam_bul(son: list[str]) -> float | None:
    """Fişin sonundan TOPLAM tutarını bulur. Bazı fişlerde etiketler (TOPKDV, TOPLAM) alt alta, tutarlar
    da ayrı bir sütunda onların altında okunur; o durumda etiket ve tutarlar sırayla eşlenir."""
    for i, s in enumerate(son):
        if not _TOPLAM.match(_anahtar(s)):
            continue
        f = _fiyat_ayir(s)
        if f:
            return f[1]
        # tutarsız etiket: kendisinden önceki tutarsız etiketler ve ardından gelen yalnız tutar satırları
        j = i
        while j > 0 and _BITIS.match(_anahtar(son[j - 1])) and not _fiyat_ayir(son[j - 1]):
            j -= 1
        etiket_sayisi = i - j + 1
        k = i + 1
        while k < len(son) and _BITIS.match(_anahtar(son[k])) and not _fiyat_ayir(son[k]):
            k += 1
        tutarlar = []
        while k < len(son) and (f := _fiyat_ayir(son[k])) and not re.search(r"[A-Za-z]{2}", f[0]):
            tutarlar.append(f[1])
            k += 1
        if len(tutarlar) >= etiket_sayisi:
            return tutarlar[etiket_sayisi - 1]
    return None


def ayristir(satirlar: list[str], guvenler: list[float] | None = None) -> OkunanFis:
    """OCR satırlarından fişi çıkarır. `guvenler` her satır için 0-1 OCR güvenidir (varsa)."""
    guvenler = guvenler or [1.0] * len(satirlar)
    temiz = [(_duzelt_rakamlar(s.strip()), g) for s, g in zip(satirlar, guvenler) if s.strip()]

    fis = OkunanFis(satirlar=[])
    fis.tarih = _tarih_bul([s for s, _ in temiz])
    fis.zincir = _zincir_bul([s for s, _ in temiz[:8]])

    # Ürün bölgesi: tarih ya da fiş no satırından bitiş satırına (TOPKDV, TOPLAM...) kadar.
    # Fişin altına kart slibi eklenmişse orada da tarih geçer; bu yüzden yalnız ilk toplam
    # satırından önceki tarih satırlarına bakılır.
    ilk_toplam = next((i for i, (s, _) in enumerate(temiz)
                       if re.match(r"^\s*(TOP\s?KDV|TOPL\s?A?[MN]\b)", _anahtar(s))), len(temiz))
    bas = 0
    for i, (s, _) in enumerate(temiz[:ilk_toplam]):
        if _TARIH.search(s) or re.search(r"FIS\s?NO", _anahtar(s)):
            bas = i + 1
    bitis = len(temiz)
    for i in range(bas, len(temiz)):
        if _BITIS.match(_anahtar(temiz[i][0])):
            bitis = i
            break
    fis.toplam = _toplam_bul([s for s, _ in temiz[bitis:]])

    # 1. geçiş: satırları türlerine ayır.
    ogeler: list[tuple] = []  # ("M", eşleşme, beklenen tutar) | ("U", satır, fiyatı okundu mu) | ("I", indirim)
    for s, guven in temiz[bas:bitis]:
        if _ATLA.search(_anahtar(s)):
            continue
        m = _MIKTAR.match(s)
        if m:
            ogeler.append(("M", m, _miktar_tutari(m)))
            continue
        f = _fiyat_ayir(s)
        if f is not None:
            ad, fiyat, eksi = f
            ad = _KDV.sub("", " " + ad).strip(" *.-")
        else:
            # Fiyatı bozuk okunan ürün satırı: KDV oranı (%01) varsa ürün satırıdır; adı oranın solundadır.
            kdv = _KDV_ORTA.search(s)
            if kdv is None:
                continue
            ad, fiyat, eksi = s[: kdv.start()].strip(" *.-"), None, False
        if fiyat is not None and (eksi or _INDIRIM.search(_anahtar(ad))):
            ogeler.append(("I", fiyat))
            continue
        if not re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]{2}", ad):
            continue  # ad yoksa ürün satırı değildir (ör. ayraç ya da tek başına fiyat)
        satir = OkunanSatir(urun=ad_duzelt(ad), tutar=fiyat or 0.0, guven=guven, ham=s)
        paket = paket_tahmin(ad)
        if paket:
            satir.birim, satir.paket_miktari = paket
        ogeler.append(("U", satir, fiyat is not None))

    # 2. geçiş: miktar satırlarını ürünlere bağla. Önce kasanın biçimini bul: miktar satırı
    # ürünün önünde mi arkasında mı? Tutarı tutan komşulara bakılır; eşitlikte "önde" (çoğu kasa).
    def komsu(i: int, yon: int) -> int | None:
        j = i + yon
        while 0 <= j < len(ogeler) and ogeler[j][0] == "I":
            j += yon
        return j if 0 <= j < len(ogeler) and ogeler[j][0] == "U" else None

    def tutuyor(i: int, j: int | None) -> bool:
        return j is not None and ogeler[j][2] and abs(ogeler[j][1].tutar - ogeler[i][2]) <= 0.011 + 0.005 * sayi(
            ogeler[i][1].group("miktar"))

    miktarlar = [i for i, o in enumerate(ogeler) if o[0] == "M"]
    onde = sum(tutuyor(i, komsu(i, +1)) for i in miktarlar)
    arkada = sum(tutuyor(i, komsu(i, -1)) for i in miktarlar)
    yon = +1 if onde >= arkada else -1
    for i in miktarlar:
        aday, diger = komsu(i, yon), komsu(i, -yon)
        if not tutuyor(i, aday) and tutuyor(i, diger) and not ogeler[diger][1].miktar_okundu:
            aday = diger
        if aday is None or ogeler[aday][1].miktar_okundu:
            fis.uyarilar.append(f"'{ogeler[i][1].group(0).strip()}' miktar satırı bir ürüne bağlanamadı.")
            continue
        satir = ogeler[aday][1]
        if not ogeler[aday][2]:
            satir.tutar = round(ogeler[i][2], 2)
            satir.uyarilar.append("tutar okunamadı; miktar × birim fiyattan hesaplandı, fişle karşılaştır")
            satir.guven = min(satir.guven, 0.6)
            ogeler[aday] = ("U", satir, True)
        _uygula_miktar(satir, ogeler[i][1])

    # 3. geçiş: indirimleri önceki ürüne uygula, satırları topla.
    for o in ogeler:
        if o[0] == "U":
            satir = o[1]
            if not o[2]:
                satir.uyarilar.append("tutar okunamadı; fişten bakıp yaz")
                satir.guven = 0.0
            elif not satir.miktar_okundu and paket_tahmin(satir.urun) is None:
                satir.uyarilar.append("birim ve paket içeriği adından anlaşılmadı")
                satir.guven = min(satir.guven, 0.7)
            fis.satirlar.append(satir)
        elif o[0] == "I":
            if fis.satirlar:
                hedef = fis.satirlar[-1]
                hedef.tutar = round(hedef.tutar - o[1], 2)
                hedef.uyarilar.append(f"{o[1]:.2f} TL indirim düşüldü")
            else:
                fis.uyarilar.append(f"Fiş başında {o[1]:.2f} TL indirim var; bir ürüne bağlanamadı.")

    # Tek bir satırın tutarı okunamadıysa ve TOPLAM biliniyorsa eksik tutar oradan bulunur.
    okunamayan = [x for x in fis.satirlar if "tutar okunamadı; fişten bakıp yaz" in x.uyarilar]
    if len(okunamayan) == 1 and fis.toplam is not None:
        fark = round(fis.toplam - fis.hesaplanan_toplam, 2)
        if fark > 0:
            x = okunamayan[0]
            x.tutar = fark
            x.uyarilar = [u for u in x.uyarilar if not u.startswith("tutar okunamadı")]
            x.uyarilar.append("tutar okunamadı; fişin TOPLAM'ından hesaplandı, fişle karşılaştır")
            x.guven = 0.5

    for satir in fis.satirlar:
        if satir.tutar < 0:
            satir.uyarilar.append("indirimden sonra tutar eksiye düştü")
            satir.guven = 0.0

    if not fis.satirlar:
        fis.uyarilar.append("Fişte ürün satırı bulunamadı. Fotoğrafı daha yakından ve düz çekmeyi dene.")
    elif fis.toplam is None:
        fis.uyarilar.append("Fişteki TOPLAM okunamadı; fiyatları fişle tek tek karşılaştır.")
    elif not fis.toplam_tutuyor:
        fark = round(fis.toplam - fis.hesaplanan_toplam, 2)
        fis.uyarilar.append(
            f"Satırların toplamı {fis.hesaplanan_toplam:.2f} TL, fişteki TOPLAM {fis.toplam:.2f} TL "
            f"(fark {fark:+.2f}). Eksik ya da yanlış okunan satır olabilir."
        )
    if fis.tarih is None:
        fis.uyarilar.append("Tarih okunamadı.")
    return fis
