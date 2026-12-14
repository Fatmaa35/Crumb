"""Ürün adından kategori tahmini.

Fiş okutma ve hızlı girişte çoğu ürünün kategorisi boş kalır. Panodaki kategori kırılımı
boş kalmasın diye kategori, ürün adındaki anahtar sözcüklerden tahmin edilir. Tahmin hiçbir
zaman veritabanına yazılmaz; kullanıcının verdiği kategori her zaman önce gelir. Gruplar
TÜİK'in gıda alt gruplarına (COICOP 01.1) yakın tutuldu.
"""

import unicodedata

DIGER = "Diğer"

# Sıra önemli: ilk eşleşen kazanır ("TAVUK SUYU ÇORBA" çorba değil tavuk olmasın diye
# daha özgül sözcükler önce).
KURALLAR: list[tuple[str, tuple[str, ...]]] = [
    ("İçecekler", ("su ", "maden suyu", "soda", "kola", "gazoz", "meyve suyu", "ayran", "cay", "kahve",
                   "nescafe", "limonata", "icecek", "salgam", "enerji")),
    ("Süt, peynir ve yumurta", ("sut", "yogurt", "peynir", "kasar", "lor", "labne", "kefir", "yumurta",
                                "kaymak", "krema", "tereyag")),
    ("Et, tavuk ve şarküteri", ("dana", "kuzu", "kiyma", "et ", "kusbasi", "tavuk", "pilic", "hindi",
                                "sucuk", "salam", "sosis", "pastirma", "kofte", "biftek", "but ", "kanat")),
    ("Balık ve deniz ürünleri", ("balik", "hamsi", "levrek", "cupra", "somon", "ton ", "sardalya",
                                 "karides", "midye", "uskumru")),
    ("Ekmek ve tahıllar", ("ekmek", "makarna", "pirinc", "bulgur", "un ", "irmik", "yulaf", "simit",
                           "lavas", "bazlama", "galeta", "kraker", "misir gevregi", "erişte", "eriste",
                           "noodle", "pide", "corek", "bisküvi", "biskuvi")),
    ("Yağlar", ("zeytinyag", "aycicek", "yag", "margarin")),
    ("Sebzeler ve bakliyat", ("domates", "salatalik", "biber", "patlican", "sogan", "sarimsak", "patates",
                              "havuc", "kabak", "marul", "ispanak", "fasulye", "nohut", "mercimek",
                              "brokoli", "karnabahar", "lahana", "maydanoz", "roka", "turp", "pirasa",
                              "salca", "tursu", "zeytin", "bezelye", "barbunya", "mantar")),
    ("Meyveler ve kuruyemiş", ("elma", "armut", "muz", "portakal", "mandalina", "limon", "uzum", "cilek",
                               "karpuz", "kavun", "seftali", "kayisi", "kiraz", "nar", "ayva", "findik",
                               "ceviz", "badem", "fistik", "kuru uzum", "leblebi", "hurma", "incir", "kivi")),
    ("Şeker, tatlı ve atıştırmalık", ("seker", "cikolata", "lokum", "helva", "bal ", "recel", "pekmez",
                                      "dondurma", "gofret", "kek", "cips", "sakiz", "tatli", "kakao")),
    ("Temizlik ve kişisel bakım", ("deterjan", "sabun", "sampuan", "camasir", "bulasik", "kagit havlu",
                                   "tuvalet kagidi", "pecete", "mendil", "dis macunu", "cop torbasi",
                                   "yumusatici", "temizleyici", "camasir suyu")),
    ("Diğer gıda", ("tuz", "baharat", "pul biber", "karabiber", "kimyon", "sos", "ketcap", "mayonez",
                    "hardal", "sirke", "maya", "corba", "bulyon", "nisasta")),
]


def _katla(metin: str) -> str:
    metin = metin.replace("İ", "i").replace("I", "ı").lower().replace("ı", "i")
    metin = "".join(c for c in unicodedata.normalize("NFKD", metin) if not unicodedata.combining(c))
    return " " + " ".join(metin.replace(".", " ").split()) + " "


def tahmin_et(urun_adi: str) -> str:
    """'Süt Tam Yağlı 1 L' -> 'Süt, peynir ve yumurta'. Tanınmazsa 'Diğer'.

    Anahtar sözcük bir sözcüğün başında aranır ('sut' -> 'SÜTLÜ'); sonunda boşluk olan
    anahtar ('un ', 'et ') yalnız tam sözcük olarak eşleşir, böylece 'un' 'tuzlu'yu yakalamaz."""
    ad = _katla(urun_adi)
    for kategori, sozcukler in KURALLAR:
        for s in sozcukler:
            aranan = " " + _katla(s).strip() + (" " if s.endswith(" ") else "")
            if aranan in ad:
                return kategori
    return DIGER


def kategori(kayitli: str | None, urun_adi: str) -> tuple[str, bool]:
    """(kategori, tahmin_mi). Kullanıcının yazdığı kategori varsa o kullanılır."""
    if kayitli and kayitli.strip():
        return kayitli.strip(), False
    return tahmin_et(urun_adi), True
