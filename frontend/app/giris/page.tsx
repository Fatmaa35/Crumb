"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState, type FormEvent } from "react";
import { ApiHatasi, BaglantiYok, apiJson, jsonGonder, oturumAc } from "../../lib/api";

type Kip = "giris" | "kayit";

function GirisFormu() {
  const yonlendir = useRouter();
  const parametre = useSearchParams();
  const [kip, setKip] = useState<Kip>(parametre.get("kip") === "kayit" ? "kayit" : "giris");
  const [ad, setAd] = useState("");
  const [parola, setParola] = useState("");
  const [hata, setHata] = useState<string | null>(null);
  const [bekliyor, setBekliyor] = useState(false);
  const [uzun, setUzun] = useState(false);

  // Ücretsiz sunucu boşta uyur; ilk istek yarım dakika sürebilir. Beş saniyeyi geçerse söyle.
  useEffect(() => {
    if (!bekliyor) {
      setUzun(false);
      return;
    }
    const z = window.setTimeout(() => setUzun(true), 5000);
    return () => window.clearTimeout(z);
  }, [bekliyor]);

  // Yalnız kendi sitemizdeki bir sayfaya dön.
  const sonraHam = parametre.get("sonra") ?? "/";
  const sonra = sonraHam.startsWith("/") && !sonraHam.startsWith("//") && !sonraHam.startsWith("/giris") ? sonraHam : "/";

  function kipSec(k: Kip) {
    setKip(k);
    setHata(null);
  }

  async function gonder(e: FormEvent) {
    e.preventDefault();
    setHata(null);
    setBekliyor(true);
    try {
      const o = await apiJson<{ ad: string; anahtar: string }>(`/hesap/${kip}`, jsonGonder("POST", { ad, parola }));
      oturumAc(o);
      // Ana sayfa oturumu açılışta okur; tam yükleme karşılama yerine panoyu getirir.
      if (sonra === "/") window.location.assign("/");
      else yonlendir.replace(sonra);
    } catch (h) {
      if (h instanceof BaglantiYok) setHata("Sunucuya ulaşılamadı. Bağlantını kontrol edip tekrar dene.");
      else if (h instanceof ApiHatasi) setHata(h.message);
      else setHata(String(h));
    } finally {
      setBekliyor(false);
    }
  }

  const kayit = kip === "kayit";

  return (
    <section className="giris">
      <h1>{kayit ? "Hesap aç" : "Tekrar hoş geldin"}</h1>
      <p className="giris-alt">
        {kayit ? "Kullanıcı adı ve parola yeter, e-posta gerekmez." : "Fişlerin ve panon seni bekliyor."}
      </p>
      <div className="secici giris-secici" role="group" aria-label="Giriş ya da hesap açma">
        <button type="button" aria-pressed={!kayit} onClick={() => kipSec("giris")}>Giriş yap</button>
        <button type="button" aria-pressed={kayit} onClick={() => kipSec("kayit")}>Hesap aç</button>
      </div>
      <form onSubmit={gonder}>
        <label>
          Kullanıcı adı
          <input
            value={ad}
            onChange={(e) => setAd(e.target.value)}
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            required
            minLength={3}
            maxLength={40}
          />
          {kayit && <small>3-40 karakter: harf, rakam, nokta, tire, alt çizgi</small>}
        </label>
        <label>
          Parola
          <input
            type="password"
            value={parola}
            onChange={(e) => setParola(e.target.value)}
            autoComplete={kayit ? "new-password" : "current-password"}
            required
            minLength={kayit ? 8 : 1}
          />
          {kayit && <small>En az 8 karakter</small>}
        </label>
        {hata && (
          <p className="veri-uyarisi" role="alert">
            {hata}
          </p>
        )}
        <button className="ana-dugme genis" disabled={bekliyor}>
          {bekliyor ? (kayit ? "Hesap açılıyor…" : "Giriş yapılıyor…") : kayit ? "Hesap aç" : "Giriş yap"}
        </button>
        {uzun && (
          <p className="not" role="status">
            Sunucu uykudan uyanıyor. İlk açılış yarım dakika kadar sürebilir.
          </p>
        )}
      </form>
      <p className="giris-geri">
        <Link href="/">Crumb nedir?</Link>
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
