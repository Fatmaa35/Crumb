// Crumb service worker.
//
// Ne yapar:
// - Uygulama kabuğunu (sayfalar ve /_next/static dosyaları) kurulurken telefona kaydeder; böylece
//   bağlantı yokken de Pano, Fiş okut, Fiş ekle, Liste, Tasarruf ve Geçmiş sayfaları açılır.
// - Sayfaları önce ağdan ister (her zaman en yeni sürüm), ağ yoksa kayıtlı kopyayı gösterir.
// - /api isteklerine hiç dokunmaz: kişisel veri service worker önbelleğine yazılmaz. Pano, tasarruf
//   ve bütçenin çevrimdışı kopyasını sayfalar kendisi tutar (lib/kayitli.ts), alışveriş listesi de
//   telefonda durur; bekleyen fişleri IndexedDB tutar (lib/bekleyen.ts).
//
// Sürümü değiştirince eski önbellek silinir.
const SURUM = "v3";
const KABUK = `sepet-kabuk-${SURUM}`;
const DURAGAN = `sepet-duragan-${SURUM}`;
const SAYFALAR = ["/", "/fis-oku", "/fis-ekle", "/liste", "/tasarruf", "/gecmis", "/giris", "/cevrimdisi"];
const DIGER = ["/manifest.webmanifest", "/ikon/ikon-192.png", "/ikon/ikon-512.png", "/icon.png", "/icon.svg"];

self.addEventListener("install", (olay) => {
  olay.waitUntil(
    (async () => {
      const kabuk = await caches.open(KABUK);
      const duragan = await caches.open(DURAGAN);
      const dosyalar = new Set(DIGER);
      for (const yol of SAYFALAR) {
        try {
          const yanit = await fetch(yol, { cache: "no-store" });
          if (!yanit.ok) continue;
          const html = await yanit.clone().text();
          await kabuk.put(yol, yanit);
          for (const eslesme of html.matchAll(/\/_next\/static\/[^"'\s)\\]+/g)) dosyalar.add(eslesme[0]);
        } catch {
          // Kurulum sırasında bir sayfa açılmazsa diğerleriyle devam et.
        }
      }
      await Promise.all(
        [...dosyalar].map((d) =>
          fetch(d)
            .then((y) => (y.ok ? duragan.put(d, y) : undefined))
            .catch(() => undefined),
        ),
      );
      await self.skipWaiting();
    })(),
  );
});

self.addEventListener("activate", (olay) => {
  olay.waitUntil(
    (async () => {
      for (const ad of await caches.keys()) {
        if (ad.startsWith("sepet-") && ad !== KABUK && ad !== DURAGAN) await caches.delete(ad);
      }
      await self.clients.claim();
    })(),
  );
});

self.addEventListener("fetch", (olay) => {
  const istek = olay.request;
  if (istek.method !== "GET") return;
  const adres = new URL(istek.url);
  if (adres.origin !== self.location.origin) return;
  if (adres.pathname.startsWith("/api/")) return; // kişisel veri: yalnız ağ

  // Sayfa geçişi (React Server Components yükü): yalnız ağ. Ağ yoksa Next.js tam sayfa
  // açmaya döner, o istek de aşağıdaki "navigate" koluna düşer.
  if (istek.headers.get("RSC") === "1" || adres.searchParams.has("_rsc")) return;

  if (istek.mode === "navigate") {
    olay.respondWith(sayfa(istek, adres));
    return;
  }

  if (adres.pathname.startsWith("/_next/static/")) {
    olay.respondWith(onceOnbellek(istek, DURAGAN));
    return;
  }

  if (DIGER.includes(adres.pathname) || adres.pathname.startsWith("/ikon/")) {
    olay.respondWith(onceOnbellek(istek, DURAGAN));
  }
});

async function sayfa(istek, adres) {
  const kabuk = await caches.open(KABUK);
  try {
    const yanit = await fetch(istek);
    if (yanit.ok && SAYFALAR.includes(adres.pathname)) kabuk.put(adres.pathname, yanit.clone());
    return yanit;
  } catch {
    return (
      (await kabuk.match(adres.pathname, { ignoreSearch: true })) ??
      (await kabuk.match("/cevrimdisi")) ??
      new Response("Bağlantı yok.", { status: 503, headers: { "Content-Type": "text/plain; charset=utf-8" } })
    );
  }
}

async function onceOnbellek(istek, depoAdi) {
  const depo = await caches.open(depoAdi);
  const kayitli = await depo.match(istek, { ignoreSearch: true });
  if (kayitli) return kayitli;
  const yanit = await fetch(istek);
  if (yanit.ok) depo.put(istek, yanit.clone());
  return yanit;
}
