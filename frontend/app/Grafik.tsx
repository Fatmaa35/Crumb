import type { EndeksAy } from "../lib/api";

// Bağımlılık eklememek için basit bir SVG çizgi grafiği.
export default function Grafik({ aylar }: { aylar: EndeksAy[] }) {
  const G = 860, Y = 280, kenar = 40;
  const degerler = aylar.flatMap((a) => [a.kisisel_endeks, a.resmi_endeks ?? a.kisisel_endeks]);
  const enAz = Math.min(...degerler), enCok = Math.max(...degerler);
  const x = (i: number) => kenar + (i * (G - 2 * kenar)) / Math.max(aylar.length - 1, 1);
  const y = (v: number) => Y - kenar - ((v - enAz) * (Y - 2 * kenar)) / Math.max(enCok - enAz, 1);
  const yol = (s: (number | null)[]) =>
    s.map((v, i) => (v === null ? "" : `${i === 0 || s[i - 1] === null ? "M" : "L"}${x(i)},${y(v)}`)).join(" ");

  return (
    <svg viewBox={`0 0 ${G} ${Y}`} role="img" aria-label="Kişisel ve resmî gıda endeksi">
      <path d={yol(aylar.map((a) => a.kisisel_endeks))} fill="none" stroke="var(--kisisel)" strokeWidth={2.5} />
      <path d={yol(aylar.map((a) => a.resmi_endeks))} fill="none" stroke="var(--resmi)" strokeWidth={2.5} strokeDasharray="6 4" />
      {aylar.map((a, i) => (
        <text key={a.ay} x={x(i)} y={Y - 12} fontSize={11} textAnchor="middle" fill="var(--ikincil)">
          {a.ay.slice(2)}
        </text>
      ))}
      <text x={kenar} y={16} fontSize={13} fill="var(--kisisel)">— Kişisel sepet</text>
      <text x={kenar + 130} y={16} fontSize={13} fill="var(--resmi)">- - Resmî gıda (TÜİK)</text>
    </svg>
  );
}
