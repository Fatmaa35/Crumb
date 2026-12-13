export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** Tarayıcıda çalışan sayfalar için API adresi. NEXT_PUBLIC_API_URL verilmemişse sayfanın açıldığı
 * bilgisayarın 8000 portu kullanılır; böylece panel telefondan http://192.168.x.x:3000 ile
 * açıldığında istekler de aynı bilgisayara gider ("localhost" telefonun kendisi olurdu). */
export function istemciApiUrl(): string {
  if (process.env.NEXT_PUBLIC_API_URL) return process.env.NEXT_PUBLIC_API_URL;
  if (typeof window === "undefined") return API_URL;
  return `${window.location.protocol}//${window.location.hostname}:8000`;
}

export type OkunanSatir = {
  urun: string;
  /** OCR'ın okuduğu ad; `urun` kayıtlı bir ürünle eşleştiyse farklıdır. */
  okunan_ad: string;
  kayitli_urun: boolean;
  birim: "kg" | "l" | "adet";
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

export type Endeks = {
  resmi_seri: string | null;
  resmi_ad: string | null;
  resmi_kaynak: string | null;
  aylar: EndeksAy[];
};

export async function endeksGetir(): Promise<Endeks> {
  const yanit = await fetch(`${API_URL}/endeks`, { cache: "no-store" });
  if (!yanit.ok) throw new Error(`API hatası: ${yanit.status}`);
  return yanit.json();
}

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

export async function serilerGetir(): Promise<DisSeri[]> {
  const yanit = await fetch(`${API_URL}/seriler`, { cache: "no-store" });
  if (!yanit.ok) return []; // ek seriler isteğe bağlı; yoksa sayfa yine çalışır
  return yanit.json();
}
