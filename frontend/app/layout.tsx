import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import Ust from "./Ust";

export const metadata: Metadata = {
  title: { default: "Sepet Takip", template: "%s · Sepet Takip" },
  description: "Kendi fişlerinden kişisel market sepeti enflasyonu",
  applicationName: "Sepet Takip",
  appleWebApp: { capable: true, title: "Sepet", statusBarStyle: "default" },
  formatDetection: { telephone: false },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#2563eb" },
    { media: "(prefers-color-scheme: dark)", color: "#111827" },
  ],
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
};

export default function KokDuzen({ children }: { children: ReactNode }) {
  return (
    <html lang="tr">
      <body>
        <Ust />
        <main>{children}</main>
      </body>
    </html>
  );
}
