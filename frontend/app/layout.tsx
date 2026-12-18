import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Familjen_Grotesk, IBM_Plex_Sans } from "next/font/google";
import "./globals.css";
import Ust from "./Ust";
import Kurulum from "./Kurulum";

// Yazı tipi derlemede indirilip uygulamayla birlikte sunulur; çalışırken Google'a istek gitmez.
const yazi = IBM_Plex_Sans({
  subsets: ["latin", "latin-ext"],
  weight: ["400", "500", "600"],
  display: "swap",
  variable: "--yazi",
});
// Başlıklar ve büyük rakamlar için daha karakterli bir grotesk.
const baslik = Familjen_Grotesk({
  subsets: ["latin", "latin-ext"],
  weight: ["600", "700"],
  display: "swap",
  variable: "--baslik",
});

export const metadata: Metadata = {
  title: { default: "Crumb", template: "%s | Crumb" },
  description: "Kendi fişlerinden kişisel market sepeti enflasyonu, gizli zamlar, alışveriş listesi ve bütçe",
  applicationName: "Crumb",
  appleWebApp: { capable: true, title: "Crumb", statusBarStyle: "default" },
  formatDetection: { telephone: false },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#ffffff" },
    { media: "(prefers-color-scheme: dark)", color: "#161117" },
  ],
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

// Tarayıcının "uygulamayı yükle" olayı sayfa yüklenirken gelebilir; React hazır olmadan kaçmasın diye
// burada yakalanır. Kurulum kartı (Kurulum.tsx) onu window.__kurulum'dan alır.
const KURULUM_BETIGI = `window.addEventListener("beforeinstallprompt",function(e){e.preventDefault();window.__kurulum=e;window.dispatchEvent(new Event("crumb-kurulum"))});`;

export default function KokDuzen({ children }: { children: ReactNode }) {
  return (
    <html lang="tr" className={`${yazi.variable} ${baslik.variable}`}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: KURULUM_BETIGI }} />
      </head>
      <body>
        <Ust />
        <main>{children}</main>
        <Kurulum />
      </body>
    </html>
  );
}
