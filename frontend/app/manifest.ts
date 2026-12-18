import type { MetadataRoute } from "next";

// Telefona "uygulama olarak yükle" bilgisi. Next.js bunu /manifest.webmanifest adresinde sunar.
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Crumb",
    short_name: "Crumb",
    description: "Kendi fişlerinden kişisel market sepeti enflasyonu, gizli zamlar, alışveriş listesi ve bütçe",
    lang: "tr",
    dir: "ltr",
    id: "/",
    start_url: "/",
    scope: "/",
    display: "standalone",
    orientation: "portrait",
    background_color: "#ffffff",
    theme_color: "#ffffff",
    categories: ["finance", "shopping"],
    icons: [
      { src: "/ikon/ikon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
      { src: "/ikon/ikon-512.png", sizes: "512x512", type: "image/png", purpose: "any" },
      { src: "/ikon/ikon-maskeli-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
    shortcuts: [
      { name: "Fiş okut", url: "/fis-oku", icons: [{ src: "/ikon/ikon-192.png", sizes: "192x192" }] },
      { name: "Alışveriş listesi", short_name: "Liste", url: "/liste", icons: [{ src: "/ikon/ikon-192.png", sizes: "192x192" }] },
      { name: "Fiş ekle", url: "/fis-ekle", icons: [{ src: "/ikon/ikon-192.png", sizes: "192x192" }] },
      { name: "Geçmiş", url: "/gecmis", icons: [{ src: "/ikon/ikon-192.png", sizes: "192x192" }] },
    ],
  };
}
