"use client";

// Üst çubuk, telefonda alt gezinme, giriş denetimi, service worker kaydı ve bekleyen fişlerin
// arka planda gönderilmesi. Her sayfada bir kez çalışır.

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, apiJson, oturum, oturumKapat, type Butce } from "../lib/api";
import { bugun } from "../lib/bicim";
import { bekleyenFisler, bekleyenFotolar, bekleyenleriGonder } from "../lib/bekleyen";
import { kaydet, kayitliOku } from "../lib/kayitli";

const SAYFALAR = [
  { yol: "/", ad: "Pano", simge: "▤", alt: true },
  { yol: "/fis-oku", ad: "Fiş okut", simge: "◉", alt: true },
  { yol: "/fis-ekle", ad: "Fiş ekle", simge: "+", alt: false }, // telefonda Fiş okut ve Geçmiş sayfalarından açılır
  { yol: "/liste", ad: "Liste", simge: "✓", alt: true },
  { yol: "/tasarruf", ad: "Tasarruf", simge: "%", alt: true },
  { yol: "/gecmis", ad: "Geçmiş", simge: "☰", alt: true },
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
  const [butce, setButce] = useState<Butce | null>(null);
  const [butceKapali, setButceKapali] = useState<string | null>(null);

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

  return (
    <>
      <header className="ust">
        <Link href="/" className="marka">
          <img src="/ikon/ikon-192.png" alt="" width={28} height={28} />
          Crumb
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
          {SAYFALAR.filter((s) => s.alt).map((s) => (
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
