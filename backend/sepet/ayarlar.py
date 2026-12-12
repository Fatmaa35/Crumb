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


ayarlar = Ayarlar()
