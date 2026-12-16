import type { NextConfig } from "next";

// Arka ucun adresi. Panel /api/... isteklerini buraya iletir; tarayıcı arka uca doğrudan bağlanmaz.
const API_URL = process.env.API_URL ?? "http://localhost:8000";

const ayar: NextConfig = {
  // `next dev` her açılışta AGENTS.md üretmesin.
  agentRules: false,
  // Fiş okuma yavaş bir bilgisayarda 30 saniyeyi geçebilir; vekil o sürede vazgeçip
  // "sunucuya ulaşılamadı" gösteriyordu. Okumaya 3 dakikaya kadar izin ver.
  experimental: { agentUpgrade: false, proxyTimeout: 180_000 },
  async rewrites() {
    return [{ source: "/api/:yol*", destination: `${API_URL}/:yol*` }];
  },
  async headers() {
    return [
      {
        // Service worker her açılışta yeniden denetlensin; yeni sürüm bekletilmeden gelsin.
        source: "/sw.js",
        headers: [
          { key: "Cache-Control", value: "no-cache, no-store, must-revalidate" },
          { key: "Content-Type", value: "application/javascript; charset=utf-8" },
        ],
      },
    ];
  },
};

export default ayar;
