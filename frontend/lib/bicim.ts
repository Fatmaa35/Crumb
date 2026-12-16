// Sayı, para ve tarih biçimleri (Türkçe).

const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];

export function yuzde(v: number | null | undefined, isaretli = false): string {
  if (v === null || v === undefined) return "–";
  const metin = Math.abs(v).toLocaleString("tr-TR", { maximumFractionDigits: 1 });
  const isaret = isaretli ? (v > 0 ? "+" : v < 0 ? "−" : "") : v < 0 ? "−" : "";
  return `${isaret}%${metin}`;
}

export function tl(x: number, kurus = true): string {
  return x.toLocaleString("tr-TR", { minimumFractionDigits: kurus ? 2 : 0, maximumFractionDigits: kurus ? 2 : 0 }) + " TL";
}

/** '2026-03' -> 'Mart 2026' */
export function ayAdi(ay: string | null | undefined, kisa = false): string {
  if (!ay) return "–";
  const [yil, a] = ay.split("-").map(Number);
  const ad = AYLAR[a - 1] ?? ay;
  return kisa ? `${ad.slice(0, 3)} ${String(yil).slice(2)}` : `${ad} ${yil}`;
}

/** '2026-03-05' -> '5 Mart 2026' */
export function gunAdi(tarih: string): string {
  const [yil, a, g] = tarih.slice(0, 10).split("-").map(Number);
  return `${g} ${AYLAR[a - 1]} ${yil}`;
}

/** '1.234,50', '79,90' ve '79.90' gibi girişleri sayıya çevirir; anlaşılmazsa NaN. */
export function sayi(metin: string): number {
  let m = metin.trim().replace(/\s/g, "");
  if (m.includes(",")) m = m.replace(/\./g, "").replace(",", ".");
  return m === "" ? NaN : Number(m);
}

export function yazi(x: number): string {
  return String(x).replace(".", ",");
}

export function bugun(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

/** '2026-12-01' -> 'bugün', 'dün', '15 gün önce' (yerel saatle). */
export function gunOnce(tarih: string): string {
  const [yil, a, g] = tarih.slice(0, 10).split("-").map(Number);
  const fark = Math.round((Date.parse(bugun()) - Date.UTC(yil, a - 1, g)) / 86_400_000);
  if (fark <= 0) return "bugün";
  if (fark === 1) return "dün";
  return `${fark} gün önce`;
}

/** Kaydetmeyi engelleyen eksikleri kısa tutar: ilk ikisi ve kalanların sayısı. */
export function eksikMetni(hatalar: string[]): string {
  const ilk = hatalar.slice(0, 2).join("; ");
  const kalan = hatalar.length - 2;
  return `Kaydetmeden önce: ${ilk}${kalan > 0 ? ` ve ${kalan} eksik daha` : ""}.`;
}
