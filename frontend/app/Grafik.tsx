"use client";

import { useRef, useState, type PointerEvent } from "react";
import { ayAdi, yuzde } from "../lib/bicim";
import type { EndeksAy } from "../lib/api";

// Kişisel sepet ile resmî gıda endeksi, ikisi de dönemin ilk ayı = 100, tek eksen.
// Bağımlılık eklememek için SVG. Üzerine gelince (ya da dokununca) o ayın değerleri görünür.
export default function Grafik({ aylar, resmiAd }: { aylar: EndeksAy[]; resmiAd: string | null }) {
  const G = 860, Y = 300, sol = 44, sag = 96, ust = 16, alt = 28;
  const kutu = useRef<SVGSVGElement>(null);
  const [secili, setSecili] = useState<number | null>(null);

  const resmiVar = aylar.some((a) => a.resmi_endeks !== null);
  const degerler = aylar.flatMap((a) => (a.resmi_endeks === null ? [a.kisisel_endeks] : [a.kisisel_endeks, a.resmi_endeks]));
  const ham = { az: Math.min(100, ...degerler), cok: Math.max(100, ...degerler) };
  const adim = guzelAdim((ham.cok - ham.az) / 4);
  const enAz = Math.floor(ham.az / adim) * adim;
  const enCok = Math.ceil(ham.cok / adim) * adim;
  const cizgiler: number[] = [];
  for (let v = enAz; v <= enCok + 1e-9; v += adim) cizgiler.push(v);

  const x = (i: number) => sol + (i * (G - sol - sag)) / Math.max(aylar.length - 1, 1);
  const y = (v: number) => ust + ((enCok - v) * (Y - ust - alt)) / Math.max(enCok - enAz, 1);
  const yol = (s: (number | null)[]) =>
    s.map((v, i) => (v === null ? "" : `${i === 0 || s[i - 1] === null ? "M" : "L"}${x(i).toFixed(1)},${y(v).toFixed(1)}`)).join(" ");
  const etiketAraligi = Math.max(1, Math.ceil(aylar.length / 7));

  function hareket(e: PointerEvent<SVGSVGElement>) {
    const r = kutu.current?.getBoundingClientRect();
    if (!r) return;
    const gx = ((e.clientX - r.left) / r.width) * G;
    const i = Math.round(((gx - sol) / (G - sol - sag)) * Math.max(aylar.length - 1, 1));
    setSecili(Math.min(aylar.length - 1, Math.max(0, i)));
  }

  const son = aylar.length - 1;
  const sonK = aylar[son]?.kisisel_endeks ?? 100;
  const sonR = aylar[son]?.resmi_endeks ?? null;
  // Uç etiketleri üst üste binmesin.
  let kY = y(sonK), rY = sonR === null ? 0 : y(sonR);
  if (sonR !== null && Math.abs(kY - rY) < 16) {
    const orta = (kY + rY) / 2;
    kY = orta + (sonK >= sonR ? -8 : 8);
    rY = orta + (sonK >= sonR ? 8 : -8);
  }
  const s = secili === null ? null : aylar[secili];

  return (
    <figure className="grafik">
      <div className="lejant" aria-hidden="true">
        <span><i className="cizgi-ornek kisisel" />Senin sepetin</span>
        {resmiVar && <span><i className="cizgi-ornek resmi" />{resmiAd ?? "Resmî gıda endeksi"}</span>}
      </div>
      <div className="grafik-alani">
        <svg
          ref={kutu}
          viewBox={`0 0 ${G} ${Y}`}
          role="img"
          aria-label="Kişisel sepet ve resmî gıda endeksi, dönemin ilk ayı 100"
          onPointerMove={hareket}
          onPointerDown={hareket}
          onPointerLeave={() => setSecili(null)}
        >
          {cizgiler.map((v) => (
            <g key={v}>
              <line x1={sol} x2={G - sag} y1={y(v)} y2={y(v)} className={v === 100 ? "taban" : "izgara"} />
              <text x={sol - 8} y={y(v) + 4} className="eksen" textAnchor="end">{v.toLocaleString("tr-TR")}</text>
            </g>
          ))}
          {aylar.map((a, i) =>
            i % etiketAraligi === 0 || i === son ? (
              <text key={a.ay} x={x(i)} y={Y - 8} className="eksen" textAnchor="middle">{ayAdi(a.ay, true)}</text>
            ) : null,
          )}
          {resmiVar && <path d={yol(aylar.map((a) => a.resmi_endeks))} className="seri resmi" />}
          <path d={yol(aylar.map((a) => a.kisisel_endeks))} className="seri kisisel" />
          {aylar.length === 1 && <circle cx={x(0)} cy={y(sonK)} r={4} className="nokta kisisel" />}
          {aylar.length > 0 && (
            <>
              <text x={G - sag + 8} y={kY + 4} className="uc-etiket">Sen {sonK.toFixed(0)}</text>
              {sonR !== null && <text x={G - sag + 8} y={rY + 4} className="uc-etiket">Resmî {sonR.toFixed(0)}</text>}
            </>
          )}
          {s && secili !== null && (
            <g className="vurgu">
              <line x1={x(secili)} x2={x(secili)} y1={ust} y2={Y - alt} className="nisan" />
              <circle cx={x(secili)} cy={y(s.kisisel_endeks)} r={5} className="nokta kisisel" />
              {s.resmi_endeks !== null && <circle cx={x(secili)} cy={y(s.resmi_endeks)} r={5} className="nokta resmi" />}
            </g>
          )}
          {/* Dokunma alanı çizgilerden geniş */}
          <rect x={sol} y={ust} width={G - sol - sag} height={Y - ust - alt} fill="transparent" />
        </svg>
        {s && secili !== null && (
          <div
            className="ipucu"
            style={{ left: `${(x(secili) / G) * 100}%`, transform: `translateX(${secili > aylar.length / 2 ? "-105%" : "5%"})` }}
          >
            <strong>{ayAdi(s.ay)}</strong>
            <span><i className="cizgi-ornek kisisel" />Sen: {s.kisisel_endeks.toFixed(1)} {s.kisisel_aylik_yuzde !== null && `(aylık ${yuzde(s.kisisel_aylik_yuzde, true)})`}</span>
            {s.resmi_endeks !== null && (
              <span><i className="cizgi-ornek resmi" />Resmî: {s.resmi_endeks.toFixed(1)} {s.resmi_aylik_yuzde !== null && `(aylık ${yuzde(s.resmi_aylik_yuzde, true)})`}</span>
            )}
            <span className="not">Kapsama %{Math.round(s.kapsama * 100)}</span>
          </div>
        )}
      </div>
      <figcaption className="not">İlk ay = 100. 110, fiyatların ilk aya göre %10 yüksek olduğu demek.</figcaption>
    </figure>
  );
}

function guzelAdim(ham: number): number {
  if (ham <= 0) return 5;
  const us = 10 ** Math.floor(Math.log10(ham));
  for (const k of [1, 2, 2.5, 5, 10]) if (k * us >= ham) return k * us;
  return 10 * us;
}
