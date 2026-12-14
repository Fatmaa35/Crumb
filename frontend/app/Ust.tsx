"use client";

// Üst çubuk, telefonda alt gezinme, giriş denetimi, service worker kaydı ve bekleyen fişlerin
// arka planda gönderilmesi. Her sayfada bir kez çalışır.

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, oturum, oturumKapat } from "../lib/api";
import { bekleyenFisler, bekleyenFotolar, bekleyenleriGonder } from "../lib/bekleyen";

const SAYFALAR = [
  { yol: "/", ad: "Pano", simge: "▤" },
  { yol: "/fis-oku", ad: "Fiş okut", simge: "◉" },
  { yol: "/fis-ekle", ad: "Fiş ekle", simge: "+" },
  { yol: "/gecmis", ad: "Geçmiş", simge: "☰" },
];

/** Giriş gerektirmeyen sayfalar. */
const ACIK = ["/giris", "/cevrimdisi"];

export default function Ust() {
  const yol = usePathname();
  const yonlendir = useRouter();
  const [ad, setAd] = useState<string | null>(null);
  const [cevrimici, setCevrimici] = useState(true);
  const [bekleyen, setBekleyen] = useState(0);
  const [bildirim, setBildirim] = useState<string | null>(null);

  // Oturum yoksa giriş sayfasına.
  useEffect(() => {
    const o = oturum();
    setAd(o?.ad ?? null);
    if (!o && !ACIK.includes(yol)) yonlendir.replace(`/giris?sonra=${encodeURIComponent(yol)}`);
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
        setBildirim(`${s.gonderilen} bekleyen fiş kaydedildi.${s.zatenVar ? ` ${s.zatenVar} tanesi zaten kayıtlıydı.` : ""}`);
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

  return (
    <>
      <header className="ust">
        <Link href="/" className="marka">
          <img src="/ikon/ikon-192.png" alt="" width={28} height={28} />
          Sepet Takip
        </Link>
        {gezinme && (
          <nav className="ust-gezinme" aria-label="Sayfalar">
            {SAYFALAR.map((s) => (
              <Link key={s.yol} href={s.yol} aria-current={yol === s.yol ? "page" : undefined}>
                {s.ad}
              </Link>
            ))}
          </nav>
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
          Çevrimdışısın. Girdiğin fişler telefonda bekler, bağlantı gelince kendiliğinden gönderilir.
        </p>
      )}
      {cevrimici && bekleyen > 0 && gezinme && (
        <p className="serit" role="status">
          Telefonda gönderilmeyi bekleyen {bekleyen} kayıt var. <Link href="/gecmis#bekleyenler">Gör</Link>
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
            <Link key={s.yol} href={s.yol} aria-current={yol === s.yol ? "page" : undefined}>
              <span aria-hidden="true">{s.simge}</span>
              {s.ad}
            </Link>
          ))}
        </nav>
      )}
    </>
  );
}
