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

export async function endeksGetir(): Promise<{ resmi_seri: string | null; aylar: EndeksAy[] }> {
  const yanit = await fetch(`${API_URL}/endeks`, { cache: "no-store" });
  if (!yanit.ok) throw new Error(`API hatası: ${yanit.status}`);
  return yanit.json();
}
