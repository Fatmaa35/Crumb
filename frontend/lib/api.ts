export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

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
