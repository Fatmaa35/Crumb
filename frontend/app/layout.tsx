import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { IBM_Plex_Sans } from "next/font/google";
import "./globals.css";
import Ust from "./Ust";

// Yazı tipi derlemede indirilip uygulamayla birlikte sunulur; çalışırken Google'a istek gitmez.
const yazi = IBM_Plex_Sans({
  subsets: ["latin", "latin-ext"],
  weight: ["400", "500", "600"],
  display: "swap",
  variable: "--yazi",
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
    { media: "(prefers-color-scheme: dark)", color: "#141215" },
  ],
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export default function KokDuzen({ children }: { children: ReactNode }) {
  return (
    <html lang="tr" className={yazi.variable}>
      <body>
        <Ust />
        <main>{children}</main>
      </body>
    </html>
  );
}
