"use client";

// Panodaki aylık bütçe kartı: sınır koy/kaldır, harcama, ay sonu tahmini.

import { useState } from "react";
import { ApiHatasi, BaglantiYok, apiJson, jsonGonder, type Butce } from "../lib/api";
import { ayAdi, sayi, tl } from "../lib/bicim";
import { kaydet, useKayitli } from "../lib/kayitli";

export function butceDuyur(b: Butce) {
  kaydet("/butce", b);
  window.dispatchEvent(new Event("sepet-butce"));
}

export default function ButceKarti() {
  const { veri: b, setVeri, eski } = useKayitli<Butce>("/butce");
  const [duzenle, setDuzenle] = useState(false);
  const [girdi, setGirdi] = useState("");
  const [hata, setHata] = useState<string | null>(null);
  const [mesgul, setMesgul] = useState(false);

  if (!b) return null;

  async function kaydetSinir(sinir: number | null) {
    setMesgul(true);
    setHata(null);
    try {
      const yeni = await apiJson<Butce>("/butce", jsonGonder("PUT", { aylik_sinir: sinir }));
      setVeri(yeni);
      butceDuyur(yeni);
      setDuzenle(false);
    } catch (h) {
      setHata(h instanceof BaglantiYok ? "Sunucuya ulaşılamadı, bütçe değişmedi." : h instanceof ApiHatasi ? h.message : String(h));
    } finally {
      setMesgul(false);
    }
  }

  function gonder(e: React.FormEvent) {
    e.preventDefault();
    const n = sayi(girdi);
    if (!Number.isFinite(n) || n <= 0) {
      setHata("Sıfırdan büyük bir tutar yaz.");
      return;
    }
    kaydetSinir(Math.round(n * 100) / 100);
  }

  const form = (
    <form onSubmit={gonder}>
      <label>
        <span className="gizli">Aylık sınır (TL)</span>
        <input value={girdi} onChange={(e) => setGirdi(e.target.value)} placeholder="ör. 12000" inputMode="decimal" autoFocus />
      </label>
      <button type="submit" className="ana-dugme" disabled={mesgul}>Kaydet</button>
      <button type="button" className="bag" onClick={() => setDuzenle(false)}>Vazgeç</button>
      {b.sinir !== null && (
        <button type="button" className="bag tehlike" disabled={mesgul} onClick={() => kaydetSinir(null)}>Bütçeyi kaldır</button>
      )}
    </form>
  );

  const ac = () => {
    setGirdi(b.sinir ? String(b.sinir).replace(".", ",") : "");
    setDuzenle(true);
  };

  if (b.sinir === null) {
    return (
      <section className="butce">
        <h2>{ayAdi(b.ay)} bütçesi</h2>
        <p>{b.mesaj ?? `Bu ay şimdiye kadar ${tl(b.harcanan, false)} harcadın.`}</p>
        {duzenle ? form : <button type="button" className="bag" onClick={ac}>Aylık sınır koy</button>}
        {hata && <p className="veri-uyarisi" role="alert">{hata}</p>}
      </section>
    );
  }

  const pay = Math.min(b.harcanan / b.sinir, 1);
  const tahminPay = b.ay_sonu_tahmini !== null ? Math.min(b.ay_sonu_tahmini / b.sinir, 1) : 0;
  return (
    <section className={`butce ${b.seviye}`}>
      <div className="baslik-satiri">
        <h2>{ayAdi(b.ay)} bütçesi</h2>
        {!duzenle && <button type="button" className="bag" onClick={ac}>Değiştir</button>}
      </div>
      <div className="kategori-ust">
        <span>{tl(b.harcanan, false)} / {tl(b.sinir, false)}</span>
        <span className="kategori-tutar">%{Math.round((b.harcanan / b.sinir) * 100)}</span>
      </div>
      <div className="pay-cubugu" role="img" aria-label={`Sınırın yüzde ${Math.round(pay * 100)} kadarı harcandı`}>
        {tahminPay > pay && <span className="tahmin" style={{ width: `${tahminPay * 100}%` }} />}
        <span style={{ width: `${pay * 100}%`, position: "relative" }} />
      </div>
      {b.mesaj && <p>{b.mesaj}</p>}
      {(b.gunluk_kalan !== null && b.gunluk_kalan > 0) || eski ? (
        <p className="not">
          {b.gunluk_kalan !== null && b.gunluk_kalan > 0 ? `Sınırda kalmak için günde en çok ${tl(b.gunluk_kalan, false)}.` : ""}
          {eski ? " Sunucuya ulaşılamadı, kayıtlı durum gösteriliyor." : ""}
        </p>
      ) : null}
      {duzenle && form}
      {hata && <p className="veri-uyarisi" role="alert">{hata}</p>}
    </section>
  );
}
