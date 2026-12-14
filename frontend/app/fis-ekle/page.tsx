"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { ApiHatasi, BaglantiYok, api, jsonGonder, type Birim, type FisGirdi } from "../../lib/api";
import { fisBeklet } from "../../lib/bekleyen";
import { bugun, sayi, tl } from "../../lib/bicim";
import { kayitliUrunler, type KayitliUrun } from "../../lib/urunler";

// Fişi elle gir: bir ya da birkaç satır. Bağlantı yoksa fiş telefonda bekler.

type Satir = { urun: string; birim: Birim; adet: string; paket_miktari: string; tutar: string };
const bosSatir = (): Satir => ({ urun: "", birim: "adet", adet: "1", paket_miktari: "1", tutar: "" });

export default function FisEkle() {
  const [tarih, setTarih] = useState(bugun());
  const [zincir, setZincir] = useState("");
  const [satirlar, setSatirlar] = useState<Satir[]>([bosSatir()]);
  const [urunler, setUrunler] = useState<KayitliUrun[]>([]);
  const [mesaj, setMesaj] = useState<{ tur: "tamam" | "uyari"; metin: string } | null>(null);
  const [tekrarSor, setTekrarSor] = useState(false);
  const [bekliyor, setBekliyor] = useState(false);

  useEffect(() => {
    kayitliUrunler().then(setUrunler);
  }, []);

  function degistir(i: number, alan: keyof Satir, deger: string) {
    setSatirlar((eski) =>
      eski.map((s, j) => {
        if (j !== i) return s;
        const yeni = { ...s, [alan]: deger };
        // Daha önce alınmış bir ürün seçilince birimini getir.
        if (alan === "urun") {
          const u = urunler.find((x) => x.ad === deger);
          if (u) yeni.birim = u.birim;
        }
        return yeni;
      }),
    );
  }

  const hatalar = satirlar.flatMap((s, i) => {
    const h: string[] = [];
    if (!s.urun.trim()) h.push(`${i + 1}. satırda ürün adı boş`);
    if (!(sayi(s.adet) > 0) || !(sayi(s.paket_miktari) > 0)) h.push(`${i + 1}. satırda miktar geçersiz`);
    if (!(sayi(s.tutar) >= 0)) h.push(`${i + 1}. satırda tutar geçersiz`);
    return h;
  });
  const toplam = satirlar.reduce((t, s) => t + (sayi(s.tutar) || 0), 0);

  function govde(tekrar: boolean): FisGirdi {
    return {
      tarih,
      zincir: zincir.trim() || null,
      sube: "",
      kaynak: "manuel",
      tekrar,
      satirlar: satirlar.map((s) => ({
        urun: s.urun.trim(),
        birim: s.birim,
        adet: sayi(s.adet),
        paket_miktari: sayi(s.paket_miktari),
        tutar: sayi(s.tutar),
      })),
    };
  }

  function temizle() {
    setSatirlar([bosSatir()]);
    setTekrarSor(false);
  }

  async function kaydet(e?: FormEvent, tekrar = false) {
    e?.preventDefault();
    if (hatalar.length) return;
    setBekliyor(true);
    setMesaj(null);
    try {
      await api("/fisler", jsonGonder("POST", govde(tekrar)));
      setMesaj({ tur: "tamam", metin: `${satirlar.length} satırlık fiş kaydedildi (${tl(toplam)}).` });
      temizle();
      kayitliUrunler().then(setUrunler);
    } catch (h) {
      if (h instanceof BaglantiYok) {
        await fisBeklet(govde(tekrar));
        setMesaj({ tur: "tamam", metin: "Bağlantı yok. Fiş telefonda bekliyor, bağlantı gelince kendiliğinden kaydedilecek." });
        temizle();
      } else if (h instanceof ApiHatasi && h.durum === 409) {
        setTekrarSor(true);
        setMesaj({ tur: "uyari", metin: h.message });
      } else {
        setMesaj({ tur: "uyari", metin: `Kaydedilemedi: ${h instanceof Error ? h.message : String(h)}` });
      }
    } finally {
      setBekliyor(false);
    }
  }

  return (
    <>
      <h1>Fiş ekle</h1>
      <p className="not">
        Fiş yanında değilse elle gir. Fotoğraftan okutmak için <Link href="/fis-oku">Fiş okut</Link>, çok sayıda fiş için{" "}
        <Link href="/gecmis#yukle">CSV yükle</Link>.
      </p>
      <form onSubmit={kaydet} className="genis-form">
        <div className="fis-bilgi">
          <label>Tarih<input type="date" value={tarih} onChange={(e) => setTarih(e.target.value)} required /></label>
          <label>Market<input value={zincir} onChange={(e) => setZincir(e.target.value)} placeholder="ör. Market A" /></label>
        </div>
        <datalist id="urun-onerileri">
          {urunler.map((u) => <option key={u.id} value={u.ad} />)}
        </datalist>
        <div className="fis-satirlar">
          {satirlar.map((s, i) => (
            <div key={i} className="fis-satir">
              <input
                className="urun"
                list="urun-onerileri"
                value={s.urun}
                onChange={(e) => degistir(i, "urun", e.target.value)}
                placeholder="Ürün, ör. Makarna 500 g"
                aria-label={`${i + 1}. ürün`}
                required
              />
              <select value={s.birim} onChange={(e) => degistir(i, "birim", e.target.value)} aria-label="Birim">
                <option value="kg">kg</option><option value="l">l</option><option value="adet">adet</option>
              </select>
              <label>kaç paket<input inputMode="decimal" value={s.adet} onChange={(e) => degistir(i, "adet", e.target.value)} /></label>
              <label>paket içeriği ({s.birim})<input inputMode="decimal" value={s.paket_miktari} onChange={(e) => degistir(i, "paket_miktari", e.target.value)} /></label>
              <label>tutar (TL)<input inputMode="decimal" value={s.tutar} onChange={(e) => degistir(i, "tutar", e.target.value)} required /></label>
              <button type="button" className="bag" onClick={() => setSatirlar((e) => (e.length > 1 ? e.filter((_, j) => j !== i) : [bosSatir()]))}>
                Sil
              </button>
            </div>
          ))}
        </div>
        <p className="not">500 g bir paket için birim kg, paket içeriği 0,5. Tutar satırın fişteki toplamı.</p>
        <div className="dugmeler">
          <button type="button" onClick={() => setSatirlar((e) => [...e, bosSatir()])}>Satır ekle</button>
          <button type="submit" className="ana-dugme" disabled={bekliyor || hatalar.length > 0}>
            Kaydet{toplam > 0 ? ` (${tl(toplam)})` : ""}
          </button>
        </div>
        {hatalar.length > 0 && satirlar.some((s) => s.urun || s.tutar) && <p className="not">Kaydetmeden önce: {hatalar.join("; ")}.</p>}
      </form>
      {mesaj && <p className={mesaj.tur === "tamam" ? "basarili" : "veri-uyarisi"} role="status">{mesaj.metin}</p>}
      {tekrarSor && <button type="button" onClick={() => kaydet(undefined, true)}>Yine de kaydet</button>}
    </>
  );
}
