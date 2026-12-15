// Ön yüzün arka uçla konuşma katmanı: adres, giriş anahtarı ve türler.
//
// Tarayıcı istekleri varsayılan olarak aynı adresteki /api yoluna gider; Next.js bunları arka uca
// iletir (next.config.ts). Böylece panel telefondan, HTTPS üzerinden ya da başka bir adresle
// açıldığında da istekler doğru bilgisayara gider ve tarayıcı karışık içerik (HTTPS sayfada HTTP
// istek) engeline takılmaz.

export function istemciApiUrl(): string {
  return process.env.NEXT_PUBLIC_API_URL ?? "/api";
}

// --- Giriş -----------------------------------------------------------------

const ANAHTAR = "sepet.anahtar";
const AD = "sepet.ad";

export type Oturum = { ad: string; anahtar: string };

export function oturum(): Oturum | null {
  if (typeof window === "undefined") return null;
  const anahtar = localStorage.getItem(ANAHTAR);
  const ad = localStorage.getItem(AD);
  return anahtar && ad ? { ad, anahtar } : null;
}

export function oturumAc(o: Oturum) {
  localStorage.setItem(ANAHTAR, o.anahtar);
  localStorage.setItem(AD, o.ad);
}

/** Çıkışta telefonda kalan kişisel kopyaları da siler (pano, tasarruf, bütçe ve ürün listesi).
 * Bekleyen fişler ve alışveriş listesi silinmez: biri henüz gönderilmedi, öbürünü kişi kendisi
 * yazdı; ikisi de kişiye göre ayrı tutulur. */
export function oturumKapat() {
  const ad = localStorage.getItem(AD);
  localStorage.removeItem(ANAHTAR);
  localStorage.removeItem(AD);
  if (ad) {
    for (const k of Object.keys(localStorage)) {
      if (k.startsWith(`sepet.pano.${ad}.`) || k.startsWith(`sepet.kayit.${ad}.`) || k === `sepet.urunler.${ad}`) localStorage.removeItem(k);
    }
  }
}

export function giriseGit() {
  const sonra = encodeURIComponent(window.location.pathname + window.location.search);
  window.location.href = `/giris?sonra=${sonra}`;
}

// --- İstek -----------------------------------------------------------------

/** Sunucuya hiç ulaşılamadı (telefon evin ağında değil, bilgisayar kapalı ya da çevrimdışı). */
export class BaglantiYok extends Error {
  constructor() {
    super("Sunucuya ulaşılamadı");
  }
}

/** Sunucu isteği reddetti; `durum` HTTP kodu, mesaj sunucunun açıklaması. */
export class ApiHatasi extends Error {
  constructor(public durum: number, mesaj: string) {
    super(mesaj);
  }
}

function hataMetni(detay: unknown): string {
  if (typeof detay === "string") return detay;
  if (Array.isArray(detay)) return detay.map((d) => (d as { msg?: string }).msg ?? JSON.stringify(d)).join("; ");
  return JSON.stringify(detay);
}

/** Giriş anahtarını ekleyerek istek atar. 401 gelirse oturumu kapatır ve giriş sayfasına yollar. */
export async function api(yol: string, ayar: RequestInit = {}): Promise<Response> {
  const o = oturum();
  const basliklar = new Headers(ayar.headers);
  if (o) basliklar.set("Authorization", `Bearer ${o.anahtar}`);
  let yanit: Response;
  try {
    yanit = await fetch(`${istemciApiUrl()}${yol}`, { ...ayar, headers: basliklar, cache: "no-store" });
  } catch {
    throw new BaglantiYok();
  }
  // Next.js vekili arka uca ulaşamazsa 500/502/504 döner; bunu da bağlantı yok say.
  if ([500, 502, 503, 504].includes(yanit.status) && !(yanit.headers.get("content-type") ?? "").includes("json")) {
    throw new BaglantiYok();
  }
  if (yanit.status === 401 && o) {
    oturumKapat();
    giriseGit();
  }
  if (!yanit.ok) {
    const govde = await yanit.json().catch(() => ({}));
    throw new ApiHatasi(yanit.status, hataMetni((govde as { detail?: unknown }).detail ?? yanit.statusText));
  }
  return yanit;
}

export async function apiJson<T>(yol: string, ayar: RequestInit = {}): Promise<T> {
  return (await api(yol, ayar)).json();
}

export function jsonGonder(yontem: string, govde: unknown): RequestInit {
  return { method: yontem, headers: { "Content-Type": "application/json" }, body: JSON.stringify(govde) };
}

// --- Türler ----------------------------------------------------------------

export type Birim = "kg" | "l" | "adet";

export type SatirGirdi = { urun: string; birim: Birim; adet: number; paket_miktari: number; tutar: number; kategori?: string | null };

export type FisGirdi = {
  tarih: string;
  zincir: string | null;
  sube: string;
  kaynak: "manuel" | "kamera";
  tekrar?: boolean;
  satirlar: SatirGirdi[];
};

export type OkunanSatir = {
  urun: string;
  /** OCR'ın okuduğu ad; `urun` kayıtlı bir ürünle eşleştiyse farklıdır. */
  okunan_ad: string;
  kayitli_urun: boolean;
  birim: Birim;
  adet: number;
  paket_miktari: number;
  tutar: number;
  guven: number;
  uyarilar: string[];
};

export type OkunanFis = {
  tarih: string | null;
  zincir: string | null;
  satirlar: OkunanSatir[];
  fis_toplami: number | null;
  satir_toplami: number;
  toplam_tutuyor: boolean | null;
  eksik_tutar: number | null;
  uyarilar: string[];
  ham_metin: string[];
  sure_sn: number;
  motor: string;
};

export type EndeksAy = {
  ay: string;
  kisisel_endeks: number;
  kisisel_aylik_yuzde: number | null;
  kisisel_yillik_yuzde: number | null;
  kapsama: number;
  resmi_endeks: number | null;
  resmi_aylik_yuzde: number | null;
  resmi_yillik_yuzde: number | null;
};

export type KategoriSatiri = {
  kategori: string;
  harcama: number;
  pay: number;
  urun_sayisi: number;
  tahmini_urun_sayisi: number;
  degisim_yuzde: number | null;
  son_aylik_yuzde: number | null;
  seri: { ay: string; endeks: number }[];
  uyari: string | null;
};

export type UrunDegisimi = {
  urun: string;
  birim: string;
  ilk_ay: string;
  son_ay: string;
  ilk_birim_fiyat: number;
  son_birim_fiyat: number;
  degisim_yuzde: number;
  ay_sayisi: number;
  harcama: number;
};

export type Donem = "tum" | "yil";

export type Pano = {
  donem: Donem;
  resmi_seri: string | null;
  resmi_ad: string | null;
  resmi_kaynak: string | null;
  ozet: {
    fis_sayisi: number;
    toplam_fis_sayisi: number;
    urun_sayisi: number;
    harcama: number;
    ilk_tarih: string | null;
    son_tarih: string | null;
  };
  donem_degisimi: { bas_ay: string | null; son_ay: string | null; kisisel_yuzde: number | null; resmi_yuzde: number | null };
  aylar: EndeksAy[];
  aylik_harcama: { ay: string; harcama: number }[];
  kategoriler: KategoriSatiri[];
  urunler: { karsilastirilabilir_urun: number; toplam_urun: number; artanlar: UrunDegisimi[]; dusenler: UrunDegisimi[] };
  uyarilar: string[];
};

export type DisSeri = {
  kaynak: string;
  ad: string;
  tur: "raf" | "hal" | "gonullu";
  not: string;
  agirlik: string;
  urun_sayisi: number;
  gozlem_sayisi: number;
  baz: string;
  /** Verinin neden yetersiz olabileceği; boşsa uyarı yok. */
  uyarilar: string[];
  aylar: { ay: string; endeks: number; aylik_yuzde: number | null; yillik_yuzde: number | null; kapsama: number }[];
};

export type GecmisSatir = {
  urun: string;
  birim: Birim;
  kategori: string;
  adet: number;
  paket_miktari: number;
  tutar: number;
  birim_fiyat: number;
};

export type GecmisFis = {
  id: number;
  tarih: string;
  zincir: string | null;
  sube: string;
  kaynak: "manuel" | "csv" | "kamera";
  eklenme: string | null;
  satir_sayisi: number;
  toplam: number;
  satirlar: GecmisSatir[];
};

export type YuklemeOzeti = {
  fis_sayisi: number;
  satir_sayisi: number;
  urun_sayisi: number;
  ilk_tarih: string;
  son_tarih: string;
  uyarilar: string[];
  kuru: boolean;
  yuklenen: number;
  atlanan: number;
};

// --- Crumb özellikleri -------------------------------------------------------

export type GizliZamOlayi = {
  urun: string;
  eski_ad: string;
  yeni_ad: string;
  birim: string;
  tur: "gizli" | "kismen";
  eski_miktar_metni: string;
  yeni_miktar_metni: string;
  kuculme_yuzde: number;
  eski_paket_fiyati: number;
  yeni_paket_fiyati: number;
  paket_fiyat_degisim_yuzde: number;
  eski_birim_fiyat: number;
  yeni_birim_fiyat: number;
  birim_fiyat_degisim_yuzde: number;
  gizli_pay_yuzde: number;
  son_eski_tarih: string;
  ilk_yeni_tarih: string;
  zincirler: string[];
  fazladan_odenen: number;
  guven: "yuksek" | "dusuk";
  aciklama: string;
};

export type GizliZam = { olaylar: GizliZamOlayi[]; incelenen_urun: number; toplam_fazladan: number; not: string };

export type KendiMagazaUrunu = {
  urun: string;
  birim: string;
  en_ucuz_zincir: string;
  olasi_tasarruf: number;
  pahali_alim_sayisi: number;
  alim_sayisi: number;
  son_fiyatlar: { zincir: string; birim_fiyat: number; tarih: string }[];
};

export type RafKarsilastirma = {
  urun: string;
  birim: string;
  dis_ad: string;
  kaynak: string;
  kaynak_kodu: string;
  puan: number;
  elle: boolean;
  karsilastirilan: number;
  pahali: number;
  tasarruf: number;
  son_alim: { tarih: string; zincir: string | null; birim_fiyat: number };
  son_dis: { tarih: string; birim_fiyat: number };
};

export type HalReferansi = {
  urun: string;
  birim: string;
  dis_ad: string;
  kaynak: string;
  kat: number;
  son_alim: { tarih: string; birim_fiyat: number };
  son_hal: { tarih: string; birim_fiyat: number };
};

export type Eslesme = {
  urun_id: number;
  urun: string;
  izlenen_id: number | null;
  dis_ad: string | null;
  kaynak: string | null;
  puan: number | null;
  elle: boolean;
};

export type Tasarruf = {
  donem: { bas: string; son: string; gun: number };
  kendi_magazalar: {
    urunler: KendiMagazaUrunu[];
    zincirler: { zincir: string; alim: number; pahali_alim: number; tasarruf: number }[];
    toplam_tasarruf: number;
  };
  dis_kaynaklar: { raf: RafKarsilastirma[]; hal: HalReferansi[]; eslesmeler: Eslesme[]; toplam_tasarruf: number };
  toplam_tasarruf: number;
  uyarilar: string[];
  not: string;
};

export type ListeOnerisi = {
  urun: string;
  birim: string;
  alim_gunu: number;
  son_alim: string;
  aralik_gun: number;
  sonraki: string;
  gecikme_gun: number;
  durum: "zamani_geldi" | "yakinda" | "sonra";
  her_zamanki_miktar_metni: string;
  her_zamanki_adet: number;
  tahmini_tutar: number;
  fiyat_eski: boolean;
  son_zincir: string | null;
  en_ucuz: { zincir: string; birim_fiyat: number; tahmini_tutar: number; tarih: string } | null;
};

export type ListeOnerileri = {
  bugun: string;
  zamani_gelen: ListeOnerisi[];
  yakinda: ListeOnerisi[];
  sik_alinan: ListeOnerisi[];
  tahmini_toplam: number;
  not: string;
};

export type ListeTahminKalemi = {
  ad: string;
  adet: number | null;
  eslesen: string | null;
  miktar_metni?: string;
  tahmini_tutar: number | null;
  fiyat_tarihi?: string;
  fiyat_eski?: boolean;
  son_zincir?: string | null;
  en_ucuz_zincir?: string | null;
  en_ucuz_tutar?: number | null;
};

export type ListeTahmini = {
  kalemler: ListeTahminKalemi[];
  toplam: number;
  bilinmeyen: number;
  eski_fiyatli: number;
  en_ucuzla_toplam: number;
};

export type Butce = {
  ay: string;
  bugun: string;
  sinir: number | null;
  harcanan: number;
  gecen_gun: number;
  kalan_gun: number;
  ay_sonu_tahmini: number | null;
  tahmin_yontemi: string | null;
  gecmis_aylar: { ay: string; harcama: number }[];
  kalan: number | null;
  gunluk_kalan: number | null;
  asim_tahmini: number | null;
  seviye: "sinir_yok" | "iyi" | "dikkat" | "asacak" | "asildi";
  mesaj: string | null;
};
