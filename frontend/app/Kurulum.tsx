"use client";

// "Ana ekrana ekle" kartı. Crumb telefona uygulama gibi kurulabiliyor ama çoğu kişi bunu
// tarayıcının menüsünde aramaz; bu kart ne işe yaradığını ve nasıl yapılacağını gösterir.
//
// - Chrome, Edge ve Samsung Internet "beforeinstallprompt" olayı verir: kartta tek düğme olur.
//   Olay sayfa yüklenirken gelebildiği için layout.tsx'teki küçük betik onu window.__kurulum'a
//   saklar.
// - iPhone ve iPad'de böyle bir olay yok: kart Paylaş > Ana Ekrana Ekle adımlarını gösterir.
// - Uygulama zaten ana ekrandan açıldıysa kart hiç görünmez.
// - "Şimdi değil" denirse iki hafta gösterilmez. Karşılama sayfasının altındaki bağlantı kartı
//   istendiğinde yeniden açar.

import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

interface KurulumOlayi extends Event {
  prompt(): Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

declare global {
  interface Window {
    __kurulum?: KurulumOlayi;
  }
}

type Kip = "dugme" | "ios" | "ios-uygulama-ici" | "android" | "masaustu";

const KAPAT_ANAHTARI = "crumb.kurulum-kapat";
const BEKLEME_GUNU = 14;
const GECIKME_MS = 3000;
/** Kartın açılmayacağı sayfalar: kamera ekranı ve çevrimdışı sayfası. */
const GIZLI = ["/fis-oku", "/cevrimdisi"];
/** Kartı yeniden açmak için gönderilen olay. */
export const KURULUM_GOSTER = "crumb-kurulum-goster";

export function kuruluMu(): boolean {
  if (typeof window === "undefined") return false;
  return (
    window.matchMedia("(display-mode: standalone)").matches ||
    window.matchMedia("(display-mode: fullscreen)").matches ||
    (navigator as Navigator & { standalone?: boolean }).standalone === true
  );
}

function yakindaKapatildi(): boolean {
  const zaman = Number(localStorage.getItem(KAPAT_ANAHTARI));
  return zaman > 0 && Date.now() - zaman < BEKLEME_GUNU * 86_400_000;
}

function ortam() {
  const ua = navigator.userAgent;
  const ios = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  // Instagram, Facebook, TikTok gibi uygulamaların içindeki tarayıcılar ana ekrana ekleyemez.
  const uygulamaIci = /FBAN|FBAV|Instagram|Line\/|Twitter|TikTok|musical_ly|GSA\//.test(ua);
  const android = /Android/.test(ua);
  return { ios, uygulamaIci, android, telefon: ios || android };
}

export default function Kurulum() {
  const yol = usePathname();
  const [kip, setKip] = useState<Kip | null>(null);
  const [telefon, setTelefon] = useState(true);

  useEffect(() => {
    if (kuruluMu()) return;
    const o = ortam();
    setTelefon(o.telefon);
    const iosKipi: Kip = o.uygulamaIci ? "ios-uygulama-ici" : "ios";
    const goster = (k: Kip, zorla = false) => {
      if (!zorla && yakindaKapatildi()) return;
      setKip(k);
    };
    const zamanlayicilar: number[] = [];
    const sonra = (is: () => void, ms: number) => zamanlayicilar.push(window.setTimeout(is, ms));

    const olayGeldi = () => sonra(() => goster("dugme"), GECIKME_MS);
    if (window.__kurulum) olayGeldi();
    window.addEventListener("crumb-kurulum", olayGeldi);

    if (o.ios) sonra(() => goster(iosKipi), GECIKME_MS);
    // Android'de olay gelmediyse (Firefox gibi) menüden nasıl ekleneceğini anlat.
    else if (o.android) sonra(() => !window.__kurulum && goster("android"), GECIKME_MS + 3000);

    const istendi = () =>
      goster(window.__kurulum ? "dugme" : o.ios ? iosKipi : o.android ? "android" : "masaustu", true);
    window.addEventListener(KURULUM_GOSTER, istendi);

    const kuruldu = () => {
      window.__kurulum = undefined;
      setKip(null);
    };
    window.addEventListener("appinstalled", kuruldu);

    return () => {
      zamanlayicilar.forEach((z) => window.clearTimeout(z));
      window.removeEventListener("crumb-kurulum", olayGeldi);
      window.removeEventListener(KURULUM_GOSTER, istendi);
      window.removeEventListener("appinstalled", kuruldu);
    };
  }, []);

  function kapat() {
    localStorage.setItem(KAPAT_ANAHTARI, String(Date.now()));
    setKip(null);
  }

  async function kur() {
    const olay = window.__kurulum;
    if (!olay) return setKip(null);
    await olay.prompt();
    const { outcome } = await olay.userChoice;
    window.__kurulum = undefined; // Tarayıcı aynı olayı bir kez kullandırır.
    if (outcome === "accepted") setKip(null);
    else kapat();
  }

  if (!kip || GIZLI.includes(yol)) return null;

  const masaustu = kip === "masaustu" || (kip === "dugme" && !telefon);
  const baslik =
    kip === "masaustu" ? "Crumb'ı telefonuna kur" : masaustu ? "Crumb'ı bilgisayarına kur" : "Crumb'ı ana ekrana ekle";

  return (
    <aside className="kurulum" aria-labelledby="kurulum-baslik">
      <img src="/ikon/ikon-192.png" alt="" width={44} height={44} />
      <div className="kurulum-govde">
        <h2 id="kurulum-baslik">{baslik}</h2>

        {kip === "dugme" && (
          <p>
            {masaustu ? "Kendi penceresinde" : "Tam ekran"} uygulama gibi açılır, bağlantı yokken de çalışır. Mağazadan
            indirmen gerekmez.
          </p>
        )}

        {kip === "ios" && (
          <>
            <p>Uygulama gibi tam ekran açılır. Mağazadan indirmen gerekmez.</p>
            <ol className="kurulum-adimlar">
              <li>
                <span>
                  <PaylasSimgesi /> Paylaş simgesine dokun
                </span>
              </li>
              <li>
                <span>
                  <EkleSimgesi /> Ana Ekrana Ekle&apos;yi seç
                </span>
              </li>
            </ol>
            <p className="kurulum-not">Paylaş simgesini göremiyorsan önce ••• menüsüne dokun.</p>
          </>
        )}

        {kip === "ios-uygulama-ici" && (
          <p>
            Bu sayfayı önce Safari&apos;de aç. Orada Paylaş simgesine <PaylasSimgesi /> dokunup Ana Ekrana Ekle&apos;yi
            seç.
          </p>
        )}

        {kip === "android" && (
          <p>
            Tarayıcının ⋮ menüsüne dokun, sonra Ana ekrana ekle ya da Uygulamayı yükle&apos;yi seç. Tam ekran uygulama
            gibi açılır.
          </p>
        )}

        {kip === "masaustu" && (
          <p>
            Telefonunun tarayıcısında <strong>{window.location.host}</strong> adresini aç. Crumb orada ana ekrana
            eklemeyi gösterir.
          </p>
        )}

        <div className="kurulum-eylemler">
          {kip === "dugme" && (
            <button type="button" className="ana-dugme" onClick={kur}>
              {masaustu ? "Kur" : "Ana ekrana ekle"}
            </button>
          )}
          <button type="button" className="bag" onClick={kapat}>
            {kip === "dugme" ? "Şimdi değil" : "Tamam"}
          </button>
        </div>
      </div>
    </aside>
  );
}

function PaylasSimgesi() {
  return (
    <svg viewBox="0 0 24 24" width="20" height="20" className="simge" role="img" aria-label="Paylaş">
      <path d="M12 3v12M8 7l4-4 4 4M7 11H5v10h14V11h-2" />
    </svg>
  );
}

function EkleSimgesi() {
  return (
    <svg viewBox="0 0 24 24" width="20" height="20" className="simge" aria-hidden="true">
      <rect x="4" y="4" width="16" height="16" rx="4" />
      <path d="M12 8.5v7M8.5 12h7" />
    </svg>
  );
}
