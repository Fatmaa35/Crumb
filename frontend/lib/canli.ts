"use client";

// Ekranı kendiliğinden tazeler: sayfa açıkken belli aralıkla, sekmeye dönülünce, bağlantı gelince
// ve yeni bir fiş ya da bütçe değişikliği olunca. Sayfa arka plandayken istek atmaz.

import { useEffect, useRef } from "react";

export const CANLI_ARALIK = 60_000;

export function useCanli(yenile: () => void, aralik = CANLI_ARALIK) {
  const son = useRef(Date.now());
  const fn = useRef(yenile);
  fn.current = yenile;

  useEffect(() => {
    const tazele = () => {
      if (document.visibilityState !== "visible") return;
      // Arka arkaya gelen olaylarda (odak + görünürlük) iki kez sorma.
      if (Date.now() - son.current < 3_000) return;
      son.current = Date.now();
      fn.current();
    };
    const zaman = window.setInterval(tazele, aralik);
    const olaylar = ["focus", "online", "sepet-bekleyen", "sepet-butce"];
    for (const o of olaylar) window.addEventListener(o, tazele);
    document.addEventListener("visibilitychange", tazele);
    return () => {
      window.clearInterval(zaman);
      for (const o of olaylar) window.removeEventListener(o, tazele);
      document.removeEventListener("visibilitychange", tazele);
    };
  }, [aralik]);
}
