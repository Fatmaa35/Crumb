"use client";

// Bir bakışta okunan küçük göstergeler: doluluk çubuğu, yatay çubuklar ve kıvrım çizgisi.
// Bağımlılık eklememek için düz SVG ve CSS. Renk tek başına anlam taşımaz; her çubuğun yanında değer yazar.

import { useState, type ReactNode } from "react";

export type Ton = "normal" | "tamam" | "dikkat" | "tehlike";

/** Bir sınıra göre doluluk çubuğu. `tahmin` (ör. ay sonu) daha açık renkte arkadan gösterilir. */
export function Olcer({ oran, tahmin, ton = "normal", etiket }: {
  oran: number;
  tahmin?: number | null;
  ton?: Ton;
  etiket: string;
}) {
  const sinirla = (v: number) => Math.max(0, Math.min(v, 1)) * 100;
  return (
    <div className={`olcer ton-${ton}`} role="img" aria-label={etiket}>
      {tahmin != null && tahmin > oran && <span className="olcer-tahmin" style={{ width: `${sinirla(tahmin)}%` }} />}
      <span className="olcer-dolu" style={{ width: `${sinirla(oran)}%` }} />
    </div>
  );
}

export type CubukSatiri = {
  anahtar: string;
  ad: ReactNode;
  deger: number;
  /** Çubuğun sağında yazan değer. */
  metin: ReactNode;
  /** Renk sınıfı: kisisel, resmi, artis, dusus, soluk, vurgulu. */
  sinif?: string;
  /** Üzerine gelince ya da dokununca görünen ayrıntı. */
  ipucu?: ReactNode;
  alt?: ReactNode;
};

/**
 * Ortak eksende yatay çubuklar. Değerlerde eksi varsa sıfır çizgisi ortada durur
 * (artış sağa, düşüş sola). Ayrıntı ekranda yazmaz, satıra dokununca açılır.
 */
export function YatayCubuklar({ satirlar, etiket }: { satirlar: CubukSatiri[]; etiket: string }) {
  const [acik, setAcik] = useState<string | null>(null);
  if (satirlar.length === 0) return null;
  const enAz = Math.min(0, ...satirlar.map((s) => s.deger));
  const enCok = Math.max(0, ...satirlar.map((s) => s.deger));
  const aralik = enCok - enAz || 1;
  const sifir = ((0 - enAz) / aralik) * 100;
  return (
    <ul className="yatay-cubuklar" aria-label={etiket}>
      {satirlar.map((s) => {
        const bas = ((Math.min(s.deger, 0) - enAz) / aralik) * 100;
        const gen = (Math.abs(s.deger) / aralik) * 100;
        const ac = acik === s.anahtar;
        return (
          <li
            key={s.anahtar}
            className={s.ipucu ? "acilir" : undefined}
            tabIndex={s.ipucu ? 0 : undefined}
            onClick={() => s.ipucu && setAcik(ac ? null : s.anahtar)}
            onKeyDown={(e) => {
              if (s.ipucu && (e.key === "Enter" || e.key === " ")) {
                e.preventDefault();
                setAcik(ac ? null : s.anahtar);
              }
            }}
            onPointerEnter={(e) => e.pointerType === "mouse" && s.ipucu && setAcik(s.anahtar)}
            onPointerLeave={(e) => e.pointerType === "mouse" && setAcik((a) => (a === s.anahtar ? null : a))}
          >
            <span className="yc-ad">
              {s.ad}
              {s.alt && <small>{s.alt}</small>}
            </span>
            <span className="yc-iz" aria-hidden="true">
              {enAz < 0 && <i className="yc-sifir" style={{ left: `${sifir}%` }} />}
              <i
                className={`yc-cubuk ${s.sinif ?? "kisisel"} ${s.deger < 0 ? "eksi" : ""}`}
                style={{ left: `${bas}%`, width: `${Math.max(gen, s.deger === 0 ? 0 : 1.5)}%` }}
              />
            </span>
            <span className="yc-deger">{s.metin}</span>
            {s.ipucu && ac && <span className="yc-ipucu">{s.ipucu}</span>}
          </li>
        );
      })}
    </ul>
  );
}

/** Küçük eğilim çizgisi; ilk değerden bu yana yukarı mı aşağı mı gittiğini gösterir. */
export function Kivrim({ degerler, sinif = "kisisel", etiket }: { degerler: number[]; sinif?: string; etiket?: string }) {
  if (degerler.length < 2) return null;
  const G = 72, Y = 24, p = 3;
  const az = Math.min(...degerler), cok = Math.max(...degerler);
  const x = (i: number) => p + (i * (G - 2 * p)) / (degerler.length - 1);
  const y = (v: number) => (cok === az ? Y / 2 : p + ((cok - v) * (Y - 2 * p)) / (cok - az));
  const d = degerler.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  const son = degerler.length - 1;
  return (
    <svg className={`kivrim ${sinif}`} viewBox={`0 0 ${G} ${Y}`} width={G} height={Y} role={etiket ? "img" : undefined} aria-label={etiket} aria-hidden={etiket ? undefined : true}>
      <path d={d} />
      <circle cx={x(son)} cy={y(degerler[son])} r={2.5} />
    </svg>
  );
}
