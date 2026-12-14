"use client";

import { useState } from "react";
import { ayAdi, tl } from "../lib/bicim";

// Aylık harcama: tek seri, tek renk, ortak taban. Üzerine gelince tutar görünür.
export default function Cubuklar({ veriler }: { veriler: { ay: string; harcama: number }[] }) {
  const G = 860, Y = 200, sol = 56, sag = 8, ust = 12, alt = 26;
  const [secili, setSecili] = useState<number | null>(null);
  if (veriler.length === 0) return null;
  const enCok = Math.max(...veriler.map((v) => v.harcama), 1);
  const adim = guzelAdim(enCok / 3);
  const tavan = Math.ceil(enCok / adim) * adim;
  const genislik = (G - sol - sag) / veriler.length;
  const cubuk = Math.max(2, genislik - 2); // 2px boşluk
  const y = (v: number) => ust + ((tavan - v) * (Y - ust - alt)) / tavan;
  const etiketAraligi = Math.max(1, Math.ceil(veriler.length / 7));
  const cizgiler = [];
  for (let v = 0; v <= tavan + 1e-9; v += adim) cizgiler.push(v);

  return (
    <figure className="grafik">
      <div className="grafik-alani">
        <svg viewBox={`0 0 ${G} ${Y}`} role="img" aria-label="Aylık harcama" onPointerLeave={() => setSecili(null)}>
          {cizgiler.map((v) => (
            <g key={v}>
              <line x1={sol} x2={G - sag} y1={y(v)} y2={y(v)} className={v === 0 ? "taban" : "izgara"} />
              <text x={sol - 8} y={y(v) + 4} className="eksen" textAnchor="end">{kisaTl(v)}</text>
            </g>
          ))}
          {veriler.map((v, i) => {
            const x0 = sol + i * genislik + 1;
            const h = Y - alt - y(v.harcama);
            const r = Math.min(4, cubuk / 2, h);
            return (
              <g key={v.ay} onPointerEnter={() => setSecili(i)} onPointerDown={() => setSecili(i)}>
                <rect x={x0 - 1} y={ust} width={genislik} height={Y - ust - alt} fill="transparent" />
                {h > 0 && (
                  <path
                    className={`cubuk${secili === i ? " secili" : ""}`}
                    d={`M${x0},${Y - alt} V${Y - alt - h + r} Q${x0},${Y - alt - h} ${x0 + r},${Y - alt - h} H${x0 + cubuk - r} Q${x0 + cubuk},${Y - alt - h} ${x0 + cubuk},${Y - alt - h + r} V${Y - alt} Z`}
                  />
                )}
                {(i % etiketAraligi === 0 || i === veriler.length - 1) && (
                  <text x={x0 + cubuk / 2} y={Y - 8} className="eksen" textAnchor="middle">{ayAdi(v.ay, true)}</text>
                )}
              </g>
            );
          })}
        </svg>
        {secili !== null && (
          <div
            className="ipucu"
            style={{
              left: `${((sol + (secili + 0.5) * genislik) / G) * 100}%`,
              transform: `translateX(${secili > veriler.length / 2 ? "-105%" : "5%"})`,
            }}
          >
            <strong>{ayAdi(veriler[secili].ay)}</strong>
            <span>{veriler[secili].harcama > 0 ? tl(veriler[secili].harcama) : "Bu ay fiş yok"}</span>
          </div>
        )}
      </div>
    </figure>
  );
}

function kisaTl(v: number): string {
  return v >= 1000 ? `${(v / 1000).toLocaleString("tr-TR", { maximumFractionDigits: 1 })} bin` : String(v);
}

function guzelAdim(ham: number): number {
  if (ham <= 0) return 100;
  const us = 10 ** Math.floor(Math.log10(ham));
  for (const k of [1, 2, 2.5, 5, 10]) if (k * us >= ham) return k * us;
  return 10 * us;
}
