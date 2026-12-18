"use client";

// Üst çubuk, telefonda alt gezinme, giriş denetimi, service worker kaydı ve bekleyen fişlerin
// arka planda gönderilmesi. Her sayfada bir kez çalışır.

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { api, apiJson, oturum, oturumKapat, type Butce } from "../lib/api";
import { bugun } from "../lib/bicim";
import { bekleyenFisler, bekleyenFotolar, bekleyenleriGonder } from "../lib/bekleyen";
import { kaydet, kayitliOku } from "../lib/kayitli";

// Alt gezinmedeki sıra; Fiş okut ortada ve vurgulu, çünkü en sık yapılan iş. Fiş ekle,
// Fiş okut ve Geçmiş sayfalarından açılır.
const SAYFALAR = [
  { yol: "/", ad: "Pano", simge: "pano" },
  { yol: "/liste", ad: "Liste", simge: "liste" },
  { yol: "/fis-oku", ad: "Fiş okut", simge: "kamera" },
  { yol: "/tasarruf", ad: "Tasarruf", simge: "etiket" },
  { yol: "/gecmis", ad: "Geçmiş", simge: "fis" },
] as const;

const CIZIMLER: Record<(typeof SAYFALAR)[number]["simge"], ReactNode> = {
  pano: <path d="M5 20v-8M12 20V5M19 20v-5" />,
  liste: <path d="M10 6h10M10 12h10M10 18h10M4 6l1.2 1.2L7.5 5M4 12l1.2 1.2 2.3-2.2M4 18l1.2 1.2 2.3-2.2" />,
  kamera: (
    <>
      <path d="M4 8h3.2l1.8-2.5h6l1.8 2.5H20v11H4z" />
      <circle cx="12" cy="13" r="3.3" />
    </>
  ),
  etiket: (
    <>
      <path d="M3.5 12.5V4h8.5l8.5 8.5-8 8z" />
      <circle cx="8" cy="8.5" r="1.4" />
    </>
  ),
  fis: <path d="M6 3h12v18l-3-1.8-3 1.8-3-1.8L6 21zM9.5 8h5M9.5 12h5M9.5 16h3" />,
};

function Simge({ ad }: { ad: (typeof SAYFALAR)[number]["simge"] }) {
  return (
    <svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true" className="simge">
      {CIZIMLER[ad]}
    </svg>
  );
}

/** Giriş gerektirmeyen sayfalar. Ana sayfa da açık: giriş yoksa karşılama sayfasını gösterir. */
const ACIK = ["/giris", "/cevrimdisi"];

export default function Ust() {
  const yol = usePathname();
  const yonlendir = useRouter();
  const [ad, setAd] = useState<string | null>(null);
  const [cevrimici, setCevrimici] = useState(true);
  const [bekleyen, setBekleyen] = useState(0);
  const [bildirim, setBildirim] = useState<string | null>(null);
  const [butce, setButce] = useState<Butce | null>(null);
  const [butceKapali, setButceKapali] = useState<string | null>(null);

  // Oturum yoksa giriş sayfasına.
  useEffect(() => {
    const o = oturum();
    setAd(o?.ad ?? null);
    if (!o && !ACIK.includes(yol) && yol !== "/") yonlendir.replace(`/giris?sonra=${encodeURIComponent(yol)}`);
  }, [yol, yonlendir]);

  // Service worker: yalnız üretim sürümünde (geliştirmede önbellek kafa karıştırır).
  useEffect(() => {
    if (process.env.NODE_ENV !== "production" || !("serviceWorker" in navigator)) return;
    navigator.serviceWorker.register("/sw.js", { scope: "/", updateViaCache: "none" }).catch(() => {});
  }, []);

  // Çevrimiçi durumu ve bekleyenlerin gönderimi.
  useEffect(() => {
    let iptal = false;
    async function say() {
      const [f, p] = await Promise.all([bekleyenFisler(), bekleyenFotolar()]).catch(() => [[], []]);
      if (!iptal) setBekleyen(f.length + p.length);
    }
    async function gonder() {
      if (!oturum() || !navigator.onLine) return;
      const s = await bekleyenleriGonder().catch(() => null);
      if (s && s.gonderilen + s.zatenVar > 0 && !iptal) {
        setBildirim(`${s.gonderilen} bekleyen fiş kaydedildi.${s.zatenVar ? ` ${s.zatenVar} tanesi zaten vardı.` : ""}`);
      }
      say();
    }
    function durum() {
      setCevrimici(navigator.onLine);
      if (navigator.onLine) gonder();
    }
    durum();
    say();
    window.addEventListener("online", durum);
    window.addEventListener("offline", durum);
    window.addEventListener("sepet-bekleyen", say);
    const zamanlayici = window.setInterval(gonder, 60_000);
    return () => {
      iptal = true;
      window.removeEventListener("online", durum);
      window.removeEventListener("offline", durum);
      window.removeEventListener("sepet-bekleyen", say);
      window.clearInterval(zamanlayici);
    };
  }, [ad]);

  // Bütçe uyarısı: sınır aşıldıysa ya da bu gidişle aşılacaksa üstte bir şerit. Uygulama
  // kapalıyken bildirim gönderilmez; şerit yalnız uygulama açılınca görünür.
  useEffect(() => {
    if (!ad) return;
    const oku = () => setButce(kayitliOku<Butce>("/butce")?.veri ?? null);
    oku();
    setButceKapali(localStorage.getItem(`sepet.kayit.${ad}.butce-kapat`));
    apiJson<Butce>("/butce")
      .then((b) => {
        kaydet("/butce", b);
        setButce(b);
      })
      .catch(() => {});
    window.addEventListener("sepet-butce", oku);
    return () => window.removeEventListener("sepet-butce", oku);
  }, [ad]);

  function butceUyarisiniKapat() {
    const gun = bugun();
    localStorage.setItem(`sepet.kayit.${ad}.butce-kapat`, gun);
    setButceKapali(gun);
  }

  useEffect(() => {
    if (!bildirim) return;
    const z = window.setTimeout(() => setBildirim(null), 6000);
    return () => window.clearTimeout(z);
  }, [bildirim]);

  async function cik() {
    await api("/hesap/cikis", { method: "POST" }).catch(() => {});
    oturumKapat();
    yonlendir.replace("/giris");
  }

  const gezinme = ad && !ACIK.includes(yol);
  // Karşılama sayfasının kendi üst çubuğu var.
  if (!ad && yol === "/") return null;

  return (
    <>
      <header className="ust">
        <Link href="/" className="marka">
          <img src="/ikon/ikon-192.png" alt="" width={24} height={24} />
          Crumb
        </Link>
        {gezinme && (
          <nav className="ust-gezinme" aria-label="Sayfalar">
            {SAYFALAR.filter((s) => s.yol !== "/fis-oku").map((s) => (
              <Link key={s.yol} href={s.yol} aria-current={yol === s.yol ? "page" : undefined}>
                {s.ad}
              </Link>
            ))}
          </nav>
        )}
        {gezinme && (
          <Link href="/fis-oku" className="ust-eylem" aria-current={yol === "/fis-oku" ? "page" : undefined}>
            Fiş okut
          </Link>
        )}
        {ad && (
          <div className="kullanici">
            <span title="Giriş yapan">{ad}</span>
            <button type="button" className="bag" onClick={cik}>
              Çıkış
            </button>
          </div>
        )}
      </header>
      {!cevrimici && (
        <p className="serit cevrimdisi" role="status">
          Çevrimdışısın. Fişlerin telefonda bekler, bağlantı gelince gönderilir.
        </p>
      )}
      {cevrimici && bekleyen > 0 && gezinme && (
        <p className="serit" role="status">
          {bekleyen} kayıt gönderilmeyi bekliyor. <Link href="/gecmis#bekleyenler">Gör</Link>
        </p>
      )}
      {gezinme && butce && (butce.seviye === "asildi" || butce.seviye === "asacak") && butceKapali !== bugun() && butce.mesaj && (
        <p className="serit tehlike-serit" role="status">
          {butce.mesaj}
          <button type="button" className="bag" onClick={butceUyarisiniKapat}>
            Bugün gösterme
          </button>
        </p>
      )}
      {bildirim && (
        <p className="serit basarili-serit" role="status">
          {bildirim}
        </p>
      )}
      {gezinme && (
        <nav className="alt-gezinme" aria-label="Sayfalar">
          {SAYFALAR.map((s) => (
            <Link
              key={s.yol}
              href={s.yol}
              className={s.yol === "/fis-oku" ? "ana-eylem" : undefined}
              aria-current={yol === s.yol ? "page" : undefined}
            >
              <span className="simge-kap">
                <Simge ad={s.simge} />
              </span>
              {s.ad}
            </Link>
          ))}
        </nav>
      )}
    </>
  );
}
