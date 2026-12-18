"use client";

// Noktalardan oluşan, yavaşça dönen bir market sepeti. Kütüphane yok: noktalar bir kez üretilir,
// her karede döndürülüp perspektifle tuvale çizilir (lib/sepetNoktalari.ts).
// Açılışta noktalar yukarıdan sepete düşer, ardından fiyat çizgisi sepetten yukarı çizilir
// (uygulama simgesindeki ok). Parmakla ya da fareyle çevrilebilir.
// Hareketi azalt ayarı açıksa açılış ve kendiliğinden dönme olmaz; sepet sabit çizilir.
// Ekranda görünmüyorsa ya da sekme arka plandaysa çizim durur.

import { useEffect, useRef } from "react";
import { kareyiCiz, noktalariUret } from "../lib/sepetNoktalari";

const ETIKET = "Noktalardan oluşan, dönen bir market sepeti. İçinden yukarı doğru bir fiyat çizgisi çıkıyor.";

export default function NoktaSepet({ className }: { className?: string }) {
  const tuval = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const t = tuval.current;
    const ctx = t?.getContext("2d");
    if (!t || !ctx) return;
    const noktalar = noktalariUret();
    const sirali: Parameters<typeof kareyiCiz>[2] = [];
    const azHareket = window.matchMedia("(prefers-reduced-motion: reduce)");
    const stil = getComputedStyle(t);
    const renk = [
      stil.getPropertyValue("--nokta-sepet").trim() || "#f3e6ef",
      stil.getPropertyValue("--nokta-icerik").trim() || "#c99ac0",
      stil.getPropertyValue("--nokta-cizgi").trim() || "#f2a93b",
    ];

    let gen = 0;
    let yuk = 0;
    let olcek = 1;
    const boyutla = () => {
      const oran = Math.min(window.devicePixelRatio || 1, 2);
      gen = t.clientWidth;
      yuk = t.clientHeight;
      t.width = Math.round(gen * oran);
      t.height = Math.round(yuk * oran);
      ctx.setTransform(oran, 0, 0, oran, 0, 0);
      olcek = Math.min(gen, yuk * 1.05) * 0.36;
    };
    boyutla();

    // Dönme: kendiliğinden yavaşça, ayrıca sürüklemeyle. Bırakınca biraz daha döner.
    let aci = -0.6;
    let egim = -0.42;
    let hiz = 0;
    let surukle: { x: number; y: number } | null = null;
    let baslangic = performance.now();
    let onceki = baslangic;
    let gorunur = true;
    let kare = 0;

    function ciz(simdi: number) {
      const sabit = azHareket.matches;
      const dt = Math.min(simdi - onceki, 50);
      onceki = simdi;
      if (!surukle) {
        if (!sabit) aci += dt * 0.00026;
        aci += hiz * dt;
        hiz *= 0.94;
      }
      kareyiCiz(ctx!, noktalar, sirali, {
        gen,
        yuk,
        olcek,
        aci,
        egim,
        gecen: sabit ? 1e7 : simdi - baslangic,
        salinim: sabit ? 0 : Math.sin(simdi / 1800) * 3,
        renk,
      });
      const surer = !sabit || surukle !== null || Math.abs(hiz) > 0.00002;
      kare = gorunur && surer ? requestAnimationFrame(ciz) : 0;
    }

    const baslat = () => {
      if (!kare && gorunur) {
        onceki = performance.now();
        kare = requestAnimationFrame(ciz);
      }
    };
    const durdur = () => {
      cancelAnimationFrame(kare);
      kare = 0;
    };

    const gozcu = new IntersectionObserver(([g]) => {
      gorunur = g.isIntersecting && !document.hidden;
      if (gorunur) baslat();
      else durdur();
    });
    gozcu.observe(t);
    const sekme = () => {
      gorunur = !document.hidden;
      if (gorunur) baslat();
      else durdur();
    };
    document.addEventListener("visibilitychange", sekme);
    const olcu = new ResizeObserver(() => {
      boyutla();
      baslat();
    });
    olcu.observe(t);
    const hareketDegisti = () => {
      baslangic = performance.now() - 1e7;
      baslat();
    };
    azHareket.addEventListener("change", hareketDegisti);

    const bas = (e: PointerEvent) => {
      surukle = { x: e.clientX, y: e.clientY };
      hiz = 0;
      t.setPointerCapture(e.pointerId);
      baslat();
    };
    const tasi = (e: PointerEvent) => {
      if (!surukle) return;
      const dx = e.clientX - surukle.x;
      const dy = e.clientY - surukle.y;
      surukle = { x: e.clientX, y: e.clientY };
      aci += dx * 0.01;
      egim = Math.max(-0.95, Math.min(0.15, egim - dy * 0.006));
      hiz = dx * 0.0006;
    };
    const birak = () => {
      surukle = null;
    };
    t.addEventListener("pointerdown", bas);
    t.addEventListener("pointermove", tasi);
    t.addEventListener("pointerup", birak);
    t.addEventListener("pointercancel", birak);

    baslat();
    return () => {
      durdur();
      gozcu.disconnect();
      olcu.disconnect();
      document.removeEventListener("visibilitychange", sekme);
      azHareket.removeEventListener("change", hareketDegisti);
      t.removeEventListener("pointerdown", bas);
      t.removeEventListener("pointermove", tasi);
      t.removeEventListener("pointerup", birak);
      t.removeEventListener("pointercancel", birak);
    };
  }, []);

  return <canvas ref={tuval} className={className} role="img" aria-label={ETIKET} />;
}
