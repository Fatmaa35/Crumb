"use client";

// Sunucudan gelen kişisel veriyi telefonda saklayarak gösterir: önce son kopya, sonra tazesi.
// Bağlantı yokken (markette, evin ağı dışında) sayfa boş kalmaz; ne zamandan kalma olduğu söylenir.
// Kopyalar kişiye göre ayrıdır ve çıkışta silinir (lib/api.ts oturumKapat).

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiHatasi, BaglantiYok, apiJson, oturum } from "./api";
import { useCanli } from "./canli";

type Kayit<T> = { zaman: string; veri: T };

const anahtar = (ad: string, yol: string) => `sepet.kayit.${ad}.${yol}`;

export function kaydet<T>(yol: string, veri: T) {
  const o = oturum();
  if (o) localStorage.setItem(anahtar(o.ad, yol), JSON.stringify({ zaman: new Date().toISOString(), veri }));
}

export function kayitliOku<T>(yol: string): Kayit<T> | null {
  const o = oturum();
  if (!o) return null;
  const ham = localStorage.getItem(anahtar(o.ad, yol));
  try {
    return ham ? (JSON.parse(ham) as Kayit<T>) : null;
  } catch {
    return null;
  }
}

/**
 * `yol` adresindeki veriyi getirir. `eski`: gösterilen kopyanın zamanı (sunucuya ulaşılamadıysa).
 * `guncel`: sunucudan son tazelenme zamanı. Ekran açıkken kendiliğinden tazelenir (lib/canli.ts).
 */
export function useKayitli<T>(yol: string | null) {
  const [veri, setVeri] = useState<T | null>(null);
  const [eski, setEski] = useState<string | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [yukleniyor, setYukleniyor] = useState(true);
  const [sayac, setSayac] = useState(0);
  const [guncel, setGuncel] = useState<Date | null>(null);
  const gosterilen = useRef<string | null>(null);

  useEffect(() => {
    if (!yol || !oturum()) return;
    let iptal = false;
    setYukleniyor(true);
    const kayitli = kayitliOku<T>(yol);
    // Yeni bir adreste telefondaki kopyayı hemen göster; aynı adresi tazelerken ekrandakini koru.
    if (gosterilen.current !== yol) {
      gosterilen.current = yol;
      setVeri(kayitli ? kayitli.veri : null);
    }
    apiJson<T>(yol)
      .then((v) => {
        if (iptal) return;
        setVeri(v);
        setEski(null);
        setHata(null);
        setGuncel(new Date());
        kaydet(yol, v);
      })
      .catch((h) => {
        if (iptal) return;
        if (h instanceof BaglantiYok && kayitli) setEski(kayitli.zaman);
        else if (h instanceof BaglantiYok) setHata("Sunucuya ulaşılamadı ve telefonda kayıtlı bir kopya yok.");
        else setHata(h instanceof ApiHatasi ? h.message : String(h));
      })
      .finally(() => !iptal && setYukleniyor(false));
    return () => {
      iptal = true;
    };
  }, [yol, sayac]);

  const yenile = useCallback(() => setSayac((x) => x + 1), []);
  useCanli(yenile);
  return { veri, setVeri, eski, hata, yukleniyor, yenile, guncel };
}
