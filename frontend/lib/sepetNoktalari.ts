// Noktalardan oluşan market sepetinin geometrisi ve tek bir karenin çizimi.
// Tarayıcı dışında da çalışır (DOM kullanmaz), böylece kareler ayrıca denetlenebilir.

export type Tur = 0 | 1 | 2; // 0: sepet, 1: içindekiler, 2: fiyat çizgisi
export type Nokta = { x: number; y: number; z: number; tur: Tur; gecikme: number; sx: number; sy: number; sz: number };

/** Tekrarlanabilir rastgele sayı: her açılışta aynı sepet. */
function tohumlu(tohum: number) {
  let s = tohum >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Köşeleri yuvarlatılmış dikdörtgen (süperelips) üzerinde t açısındaki nokta. */
function kenar(t: number, a: number, b: number): [number, number] {
  const c = Math.cos(t);
  const s = Math.sin(t);
  const u = 2 / 7;
  return [a * Math.sign(c) * Math.abs(c) ** u, b * Math.sign(s) * Math.abs(s) ** u];
}

export function noktalariUret(): Nokta[] {
  const r = tohumlu(7);
  const n: Omit<Nokta, "gecikme" | "sx" | "sy" | "sz">[] = [];
  const ekle = (x: number, y: number, z: number, tur: Tur) => n.push({ x, y, z, tur });

  // Sepetin gövdesi: üstte geniş, altta dar.
  const ust = 0.34;
  const alt = -0.36;
  const boyut = (y: number) => {
    const k = (y - alt) / (ust - alt);
    return [0.8 + 0.17 * k, 0.5 + 0.13 * k] as const;
  };
  // Yatay teller
  for (let i = 0; i <= 6; i++) {
    const y = alt + ((ust - alt) * i) / 6;
    const [a, b] = boyut(y);
    const adet = 64;
    for (let j = 0; j < adet; j++) {
      const [x, z] = kenar((j / adet) * Math.PI * 2, a, b);
      ekle(x, y, z, 0);
    }
  }
  // Dikey çubuklar
  for (let j = 0; j < 30; j++) {
    const t = (j / 30) * Math.PI * 2 + 0.05;
    for (let i = 1; i < 12; i++) {
      const y = alt + ((ust - alt) * i) / 12;
      const [a, b] = boyut(y);
      const [x, z] = kenar(t, a, b);
      ekle(x, y, z, 0);
    }
  }
  // Ağız: sık ve biraz dışarı taşan çift kenar
  for (let k = 0; k < 2; k++) {
    const y = ust + 0.03 + k * 0.025;
    for (let j = 0; j < 150; j++) {
      const [x, z] = kenar((j / 150) * Math.PI * 2, 0.99 + k * 0.015, 0.65 + k * 0.015);
      ekle(x, y, z, 0);
    }
  }
  // Taban ızgarası
  for (let x = -0.7; x <= 0.71; x += 0.14) {
    for (let z = -0.42; z <= 0.43; z += 0.14) ekle(x, alt, z, 0);
  }
  // Saplar: uzun kenarların ikisinde birer kemer, tepede içe doğru eğik
  for (const yon of [-1, 1]) {
    for (let k = 0; k < 2; k++) {
      for (let j = 0; j <= 46; j++) {
        const u = j / 46;
        const yay = Math.sin(Math.PI * u);
        ekle(-0.46 + 0.92 * u, ust + 0.05 + 0.44 * yay + k * 0.03, yon * (0.66 - 0.4 * yay), 0);
      }
    }
  }

  // İçindekiler: ekmek, iki elma, bir şişe. Yüzeylerine eşit dağılmış noktalar.
  const kure = (cx: number, cy: number, cz: number, rx: number, ry: number, rz: number, adet: number, egim = 0) => {
    const altin = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < adet; i++) {
      const y = 1 - (i / (adet - 1)) * 2;
      const yaricap = Math.sqrt(1 - y * y);
      const t = altin * i;
      let x = Math.cos(t) * yaricap * rx;
      let yy = y * ry;
      const z = Math.sin(t) * yaricap * rz;
      const c = Math.cos(egim);
      const s = Math.sin(egim);
      [x, yy] = [x * c - yy * s, x * s + yy * c];
      if (cy + yy < alt + 0.02) continue;
      ekle(cx + x, cy + yy, cz + z, 1);
    }
  };
  kure(-0.1, 0.3, 0.1, 0.42, 0.15, 0.17, 240, 0.42); // ekmek, eğik duruyor
  kure(-0.52, 0.12, -0.18, 0.15, 0.15, 0.15, 80);
  kure(-0.3, 0.08, -0.32, 0.14, 0.14, 0.14, 70);
  for (let i = 0; i < 90; i++) {
    // şişe: gövde ve boyun
    const y = -0.3 + (i % 18) * 0.055;
    const yaricap = y < 0.42 ? 0.11 : 0.05;
    const t = Math.floor(i / 18) * ((Math.PI * 2) / 5) + y * 3;
    ekle(0.5 + Math.cos(t) * yaricap, y, 0.12 + Math.sin(t) * yaricap, 1);
  }

  // Fiyat çizgisi: sepetin içinden sağ yukarı kırık bir çizgi ve ok başı (simgedeki gibi).
  const kirik: [number, number, number][] = [
    [-0.75, 0.2, 0.0],
    [-0.3, 0.62, 0.05],
    [0.05, 0.48, 0.1],
    [0.55, 0.98, 0.15],
    [0.95, 1.32, 0.18],
  ];
  const cizgi: [number, number, number][] = [];
  for (let s = 0; s < kirik.length - 1; s++) {
    const [a, b] = [kirik[s], kirik[s + 1]];
    const adim = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.022);
    for (let i = 0; i < adim; i++) {
      const u = i / adim;
      cizgi.push([a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u]);
    }
  }
  const uc = kirik[kirik.length - 1];
  for (let i = 0; i <= 14; i++) {
    const u = i / 14;
    cizgi.push([uc[0] - 0.24 * u, uc[1] - 0.02 * u, uc[2]]);
    cizgi.push([uc[0] - 0.03 * u, uc[1] - 0.24 * u, uc[2]]);
  }
  const govdeSayisi = n.length;
  for (const [x, y, z] of cizgi) {
    // kalınlık için üç sıra
    for (const d of [-0.012, 0, 0.012]) ekle(x + d, y - d, z + d * 2, 2);
  }

  return n.map((p, i) => {
    if (p.tur === 2) {
      // Çizgi, sırayla çizilir gibi belirir; düşmez.
      const sira = (i - govdeSayisi) / (n.length - govdeSayisi);
      return { ...p, gecikme: 1500 + sira * 900, sx: p.x, sy: p.y, sz: p.z };
    }
    // Kırıntılar yukarıdan, biraz dağınık düşer; alttakiler önce yerleşir.
    return {
      ...p,
      gecikme: (p.y + 0.4) * 500 + r() * 450,
      sx: p.x * (1.6 + r()) + (r() - 0.5) * 1.2,
      sy: p.y + 2.4 + r() * 1.6,
      sz: p.z * (1.6 + r()) + (r() - 0.5) * 1.2,
    };
  });
}

export const yumusak = (t: number) => 1 - (1 - t) ** 3;


export type Sahne = {
  gen: number;
  yuk: number;
  olcek: number;
  aci: number;
  egim: number;
  /** Açılışın başından beri geçen süre (ms). Çok büyükse her şey yerinde. */
  gecen: number;
  /** Dikey salınım (px). */
  salinim: number;
  renk: string[];
};

type Izdusum = { p: Nokta; x: number; y: number; d: number };

/** Bir kareyi çizer. `sirali` her karede yeniden kullanılan dizi (çöp üretmemek için). */
export function kareyiCiz(ctx: CanvasRenderingContext2D, noktalar: Nokta[], sirali: Izdusum[], s: Sahne) {
  const ca = Math.cos(s.aci);
  const sa = Math.sin(s.aci);
  const ce = Math.cos(s.egim);
  const se = Math.sin(s.egim);
  const kamera = 4.2;
  const cx = s.gen / 2;
  const cy = s.yuk * 0.56 + s.salinim;

  for (let i = 0; i < noktalar.length; i++) {
    const p = noktalar[i];
    const u = Math.max(0, Math.min(1, (s.gecen - p.gecikme) / (p.tur === 2 ? 1 : 1100)));
    const k = yumusak(u);
    const x0 = p.sx + (p.x - p.sx) * k;
    const y0 = p.sy + (p.y - p.sy) * k - 0.3;
    const z0 = p.sz + (p.z - p.sz) * k;
    // Fiyat çizgisi sepetle dönmez, hep izleyiciye dönük durur (grafik gibi okunur).
    const cizgi = p.tur === 2;
    const x1 = cizgi ? x0 : x0 * ca - z0 * sa;
    const z1 = cizgi ? z0 + 0.2 : x0 * sa + z0 * ca;
    const y2 = y0 * ce - z1 * se;
    const z2 = y0 * se + z1 * ce;
    const pers = kamera / (kamera - z2);
    // Henüz çizilmemiş fiyat çizgisi noktaları görünmez.
    sirali[i] = { p, x: cx + x1 * s.olcek * pers, y: cy - y2 * s.olcek * pers, d: p.tur === 2 && u < 1 ? -99 : z2 };
  }
  sirali.length = noktalar.length;
  sirali.sort((a, b) => a.d - b.d);

  ctx.clearRect(0, 0, s.gen, s.yuk);
  let sonRenk = -1;
  for (const z of sirali) {
    if (z.d === -99) continue;
    const derin = Math.max(0, Math.min(1, (z.d + 1.2) / 2.4)); // 0 arkada, 1 önde
    const tur = z.p.tur;
    if (tur !== sonRenk) {
      ctx.fillStyle = s.renk[tur];
      sonRenk = tur;
    }
    ctx.globalAlpha = tur === 2 ? 1 : 0.28 + 0.72 * derin;
    const r = (tur === 2 ? 2.1 : 1.1 + derin * 1.3) * (s.olcek / 120);
    ctx.fillRect(z.x - r / 2, z.y - r / 2, r, r);
  }
  ctx.globalAlpha = 1;
}
