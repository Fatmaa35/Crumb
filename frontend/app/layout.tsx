import type { ReactNode } from "react";
import "./globals.css";

export const metadata = { title: "Sepet Takip", description: "Kişisel market sepeti enflasyonu" };

export default function KokDuzen({ children }: { children: ReactNode }) {
  return (
    <html lang="tr">
      <body>
        <header>
          <a href="/">Sepet Takip</a>
          <nav>
            <a href="/">Endeks</a>
            <a href="/fis-oku">Fiş okut</a>
            <a href="/fis-ekle">Fiş ekle</a>
          </nav>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
