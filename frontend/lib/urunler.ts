// Kişinin daha önce aldığı ürünler: giriş formlarında öneri ve birimi kendiliğinden doldurmak için.
// Son liste telefonda saklanır; bağlantı yokken de öneri çıkar.

import { apiJson, oturum, type Birim } from "./api";

export type KayitliUrun = { id: number; ad: string; birim: Birim; kategori: string | null };

const anahtar = (ad: string) => `sepet.urunler.${ad}`;

export async function kayitliUrunler(): Promise<KayitliUrun[]> {
  const o = oturum();
  if (!o) return [];
  try {
    const liste = await apiJson<KayitliUrun[]>("/urunler");
    localStorage.setItem(anahtar(o.ad), JSON.stringify(liste));
    return liste;
  } catch {
    const ham = localStorage.getItem(anahtar(o.ad));
    return ham ? JSON.parse(ham) : [];
  }
}
