"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";
import { ApiHatasi, BaglantiYok, apiJson, jsonGonder, oturumAc } from "../../lib/api";

function GirisFormu() {
  const yonlendir = useRouter();
  const parametre = useSearchParams();
  const [kip, setKip] = useState<"giris" | "kayit">("giris");
  const [ad, setAd] = useState("");
  const [parola, setParola] = useState("");
  const [hata, setHata] = useState<string | null>(null);
  const [bekliyor, setBekliyor] = useState(false);

  // Yalnız kendi sitemizdeki bir sayfaya dön.
  const sonraHam = parametre.get("sonra") ?? "/";
  const sonra = sonraHam.startsWith("/") && !sonraHam.startsWith("//") && !sonraHam.startsWith("/giris") ? sonraHam : "/";

  async function gonder(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setBekliyor(true);
    try {
      const o = await apiJson<{ ad: string; anahtar: string }>(`/hesap/${kip}`, jsonGonder("POST", { ad, parola }));
      oturumAc(o);
      yonlendir.replace(sonra);
    } catch (h) {
      if (h instanceof BaglantiYok) setHata("Sunucuya ulaşılamadı. Bilgisayardaki arka uç çalışıyor mu, telefon aynı ağda mı?");
      else if (h instanceof ApiHatasi) setHata(h.message);
      else setHata(String(h));
    } finally {
      setBekliyor(false);
    }
  }

  return (
    <section className="giris">
      <h1>{kip === "giris" ? "Giriş yap" : "Hesap aç"}</h1>
      <p className="not">
        Fişlerin ve panon yalnız senin hesabında görünür. Hesap bu bilgisayardaki sunucuda tutulur; e-posta istemez.
      </p>
      <form onSubmit={gonder}>
        <label>
          Kullanıcı adı
          <input
            value={ad}
            onChange={(e) => setAd(e.target.value)}
            autoComplete="username"
            autoCapitalize="none"
            required
            minLength={3}
            maxLength={40}
          />
        </label>
        <label>
          Parola
          <input
            type="password"
            value={parola}
            onChange={(e) => setParola(e.target.value)}
            autoComplete={kip === "giris" ? "current-password" : "new-password"}
            required
            minLength={kip === "kayit" ? 8 : 1}
          />
        </label>
        {kip === "kayit" && <p className="not">Ad 3-40 karakter: harf, rakam, nokta, tire, alt çizgi. Parola en az 8 karakter.</p>}
        {hata && (
          <p className="veri-uyarisi" role="alert">
            {hata}
          </p>
        )}
        <button className="ana-dugme" disabled={bekliyor}>
          {bekliyor ? "Bekle…" : kip === "giris" ? "Giriş yap" : "Hesap aç"}
        </button>
      </form>
      <p>
        {kip === "giris" ? "Hesabın yok mu? " : "Hesabın var mı? "}
        <button type="button" className="bag" onClick={() => { setKip(kip === "giris" ? "kayit" : "giris"); setHata(null); }}>
          {kip === "giris" ? "Hesap aç" : "Giriş yap"}
        </button>
      </p>
    </section>
  );
}

export default function GirisSayfasi() {
  return (
    <Suspense>
      <GirisFormu />
    </Suspense>
  );
}
