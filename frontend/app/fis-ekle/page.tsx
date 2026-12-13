"use client";

import { useState } from "react";
import { istemciApiUrl } from "../../lib/api";

// Tek satırlık hızlı giriş. Bütün bir fiş için /fis-oku (fotoğraftan okuma) ya da CSV şablonu.
export default function FisEkle() {
  const [durum, setDurum] = useState<string>("");

  async function gonder(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const govde = {
      tarih: f.get("tarih"),
      zincir: f.get("zincir") || null,
      satirlar: [{
        urun: f.get("urun"),
        birim: f.get("birim"),
        adet: Number(f.get("adet")),
        paket_miktari: Number(String(f.get("paket_miktari")).replace(",", ".")),
        tutar: Number(String(f.get("tutar")).replace(",", ".")),
      }],
    };
    const yanit = await fetch(`${istemciApiUrl()}/fisler`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(govde),
    });
    setDurum(yanit.ok ? "Kaydedildi." : `Kaydedilemedi: ${JSON.stringify((await yanit.json()).detail)}`);
  }

  return (
    <>
      <h1>Fiş satırı ekle</h1>
      <form onSubmit={gonder}>
        <label>Tarih<input name="tarih" type="date" required /></label>
        <label>Market<input name="zincir" placeholder="ör. Market A" /></label>
        <label>Ürün<input name="urun" required placeholder="ör. Makarna 500 g" /></label>
        <label>Birim
          <select name="birim"><option value="kg">kg</option><option value="l">l</option><option value="adet">adet</option></select>
        </label>
        <label>Kaç paket<input name="adet" type="number" step="any" min="0" defaultValue={1} required /></label>
        <label>Paket içeriği (birim cinsinden, 500 g için 0,5)<input name="paket_miktari" inputMode="decimal" required /></label>
        <label>Satır tutarı (TL)<input name="tutar" inputMode="decimal" required /></label>
        <button type="submit">Kaydet</button>
      </form>
      <p>{durum}</p>
    </>
  );
}
