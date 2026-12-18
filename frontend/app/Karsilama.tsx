"use client";

// Giriş yapmamış kişiyi karşılayan sayfa: ne işe yaradığı, nasıl çalıştığı ve hesap açma.

import Link from "next/link";
import { useEffect, useState } from "react";
import NoktaSepet from "./NoktaSepet";
import { KURULUM_GOSTER, kuruluMu } from "./Kurulum";

/** Kurulum kartını kapatan kişi için kalıcı yol. Uygulama zaten kuruluysa görünmez. */
function TelefonaKur() {
  const [goster, setGoster] = useState(false);
  useEffect(() => setGoster(!kuruluMu()), []);
  if (!goster) return null;
  return (
    <p>
      Crumb&apos;ı telefonuna uygulama gibi kurabilirsin.{" "}
      <button type="button" className="bag k-alt-bag" onClick={() => window.dispatchEvent(new Event(KURULUM_GOSTER))}>
        Nasıl kurulur?
      </button>
    </p>
  );
}

const ADIMLAR = [
  { ad: "Fişin fotoğrafını çek", not: "Crumb ürün adlarını ve fiyatları okur. Kaydetmeden önce sen kontrol edersin." },
  { ad: "Birkaç ay biriktir", not: "Aynı ürünü farklı aylarda aldıkça birim fiyatları karşılaştırılır." },
  { ad: "Farkı gör", not: "Senin sepetinin değişimi ile resmî gıda enflasyonu yan yana durur." },
];

const CIKANLAR = [
  { ad: "Kendi enflasyonun", not: "Aldıkların ay ay ne kadar pahalandı" },
  { ad: "Gizli zamlar", not: "Paketi küçülüp fiyatı aynı kalanlar" },
  { ad: "Nerede daha ucuz", not: "Aynı ürünü hangi markette daha ucuza aldın" },
  { ad: "Alışveriş listesi", not: "Sık aldıklarından zamanı gelenler" },
  { ad: "Aylık bütçe", not: "Ay bitmeden sınırı aşacak mısın" },
];

export default function Karsilama() {
  return (
    <div className="karsilama">
      <section className="k-sahne">
        <header className="k-ust">
          <span className="marka">
            <img src="/ikon/ikon-192.png" alt="" width={28} height={28} />
            Crumb
          </span>
          <Link href="/giris" className="k-ust-giris">Giriş yap</Link>
        </header>
        <div className="k-sahne-ic">
          <div className="k-metin">
            <h1>Senin sepetin ne kadar pahalandı?</h1>
            <p>
              Market fişlerini okut. Crumb aldıklarının fiyatını ay ay izler ve TÜİK&apos;in gıda enflasyonuyla yan
              yana koyar.
            </p>
            <div className="k-eylemler">
              <Link href="/giris?kip=kayit" className="k-dugme">Hesap aç</Link>
              <p>
                Hesabın var mı? <Link href="/giris">Giriş yap</Link>
              </p>
            </div>
          </div>
          <NoktaSepet className="k-tuval" />
        </div>
      </section>

      <section className="k-bolum">
        <h2>Üç adımda kendi enflasyonun</h2>
        <ol className="k-adimlar">
          {ADIMLAR.map((a) => (
            <li key={a.ad}>
              <h3>{a.ad}</h3>
              <p>{a.not}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="k-bolum k-fis-bolum">
        <h2>Fişlerinden neler çıkar</h2>
        <div className="k-fis">
          <ul>
            {CIKANLAR.map((c) => (
              <li key={c.ad}>
                <span>{c.ad}</span>
                <small>{c.not}</small>
              </li>
            ))}
          </ul>
          <p className="k-fis-toplam">
            <span>Toplam</span>
            <strong>Ücretsiz</strong>
          </p>
        </div>
        <Link href="/giris?kip=kayit" className="k-dugme koyu">Hesap aç</Link>
      </section>

      <footer className="k-alt">
        <p>Fişlerin yalnız senin hesabında görünür. Resmî gıda endeksi TÜİK&apos;in, TCMB EVDS üzerinden alınır.</p>
        <TelefonaKur />
      </footer>
    </div>
  );
}
