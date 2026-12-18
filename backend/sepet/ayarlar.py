from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Ayarlar(BaseSettings):
    """Ortam değişkenlerinden ya da backend/.env dosyasından okunur."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://sepet:sepet@localhost:5432/sepet"
    evds_api_key: str | None = None
    # EVDS 3 adresi. Eski EVDS 2 adresi: https://evds2.tcmb.gov.tr/service/evds/
    evds_base_url: str = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
    # TÜİK gıda endeksinin EVDS seri kodu. Kodu EVDS'de aratıp buraya yaz (README).
    gida_seri_kodu: str | None = None
    en_cok_tasima_ay: int = 3
    # Dış kaynak toplayıcıları. Kimliğe istersen iletişim bilgisi ekle (docs/KULLANIM.md).
    toplayici_kimligi: str = "sepet-takip/0.2 (kisisel fiyat takibi, ticari degil)"
    toplayici_bekleme_sn: float = 5.0
    sok_en_cok_urun: int = 40
    # Panele telefondan erişmek için bilgisayarın yerel ağ adresini ekle (virgülle ayır), ör.
    # CORS_KAYNAKLARI=http://localhost:3000,http://192.168.1.20:3000
    cors_kaynaklari: str = "http://localhost:3000"
    # Fiş fotoğrafı okuma: rapidocr (varsayılan) ya da tesseract. İkisi de bilgisayarda yerel çalışır.
    ocr_motoru: str = "rapidocr"
    # Okumadan önce fotoğrafın uzun kenarı en çok bu kadar piksele küçültülür. 512 MB bellekli bir
    # sunucuda 1280 kullan: bellek 760 MB'tan 450 MB'a iner, okuma doğruluğu değişmez (docs/RENDER.md).
    ocr_en_buyuk_kenar: int = 2000
    # OCR'ın kullanacağı iş parçacığı sayısı. -1: makinedeki bütün çekirdekler.
    ocr_is_parcacigi: int = -1
    # Panelden yeni hesap açılabilsin mi. Ev halkının hesapları açıldıktan sonra false yap;
    # o zaman yeni hesap yalnız komut satırından açılır: sepet kullanici-ekle <ad>
    kayit_acik: bool = True
    # "Bugün" bu saat diliminde hesaplanır (bütçe ve alışveriş listesi).
    saat_dilimi: str = "Europe/Istanbul"

    @field_validator("database_url")
    @classmethod
    def _surucu_ekle(cls, url: str) -> str:
        """Render ve benzerleri adresi postgres:// ya da postgresql:// diye verir; SQLAlchemy'nin
        psycopg 3 sürücüsünü kullanması için postgresql+psycopg:// yapılır."""
        for onek in ("postgres://", "postgresql://"):
            if url.startswith(onek):
                return "postgresql+psycopg://" + url[len(onek):]
        return url


ayarlar = Ayarlar()
