// Crumb logosu: noktalardan bir C. Noktalar uca doğru büyüyüp buğday sarısına döner, uçtan bir kırıntı kopar.
// Ölçüler scripts/ikon_uret.py ile aynı (64x64 ızgara); orada değişirse burayı da güncelle.
// Renkler temadan gelir: --logo-ana ve --logo-vurgu (globals.css).

const N = 9;
const NOKTALAR = Array.from({ length: N }, (_, i) => {
  const t = i / (N - 1);
  const aci = ((48 + t * 258) * Math.PI) / 180;
  return {
    x: +(32 + 19.5 * Math.cos(aci)).toFixed(2),
    y: +(33 + 19.5 * Math.sin(aci)).toFixed(2),
    r: +(2.5 + 2.7 * t).toFixed(2),
    vurgu: i >= N - 2,
  };
});

const KIRINTI = Array.from({ length: 6 }, (_, i) => {
  const tohum = 0.9;
  const a = (2 * Math.PI * i) / 6 + tohum;
  const rr = 3.0 * 0.82 * (0.78 + 0.22 * Math.sin(tohum * 3.1 + i * 2.3));
  return `${(53.5 + rr * Math.cos(a)).toFixed(2)},${(13.2 + rr * Math.sin(a)).toFixed(2)}`;
}).join(" ");

export default function Logo({ boyut = 28 }: { boyut?: number }) {
  return (
    <svg className="logo" viewBox="0 0 64 64" width={boyut} height={boyut} aria-hidden="true" focusable="false">
      {NOKTALAR.map((n, i) => (
        <circle key={i} cx={n.x} cy={n.y} r={n.r} fill={n.vurgu ? "var(--logo-vurgu)" : "var(--logo-ana)"} />
      ))}
      <polygon
        points={KIRINTI}
        fill="var(--logo-vurgu)"
        stroke="var(--logo-vurgu)"
        strokeWidth={1.08}
        strokeLinejoin="round"
      />
    </svg>
  );
}
