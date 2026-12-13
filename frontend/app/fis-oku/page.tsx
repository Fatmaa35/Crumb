"use client";

import { useState } from "react";
import { istemciApiUrl, type OkunanFis } from "../../lib/api";

// Fişi telefon kamerasıyla çek, okunan satırları kontrol et, onaylayınca kaydet ya da CSV indir.
// Fotoğraf yalnız senin çalıştırdığın arka uca gider; orada bellekte okunur ve saklanmaz.

type Satir = {
  urun: string;
  okunan_ad: string;
  kayitli_urun: boolean;
  birim: "kg" | "l" | "adet";
  adet: string;
  paket_miktari: string;
  tutar: string;
  uyarilar: string[];
  guven: number;
};

const EN_BUYUK_KENAR = 2000;

/** '1.234,50', '79,90' ve '79.90' gibi girişleri sayıya çevirir; anlaşılmazsa NaN. */
function sayi(metin: string): number {
  let m = metin.trim().replace(/\s/g, "");
  if (m.includes(",")) m = m.replace(/\./g, "").replace(",", ".");
  return m === "" ? NaN : Number(m);
}

function tl(x: number): string {
  return x.toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function yazi(x: number): string {
  return String(x).replace(".", ",");
}

/** Büyük fotoğrafı göndermeden önce küçültür: yükleme hızlanır, okuma doğruluğu değişmez. */
async function kucult(dosya: File): Promise<Blob> {
  const bitmap = await createImageBitmap(dosya, { imageOrientation: "from-image" }).catch(() => null);
  if (!bitmap) return dosya;
  const olcek = Math.min(1, EN_BUYUK_KENAR / Math.max(bitmap.width, bitmap.height));
  if (olcek === 1 && dosya.size < 3_000_000) return dosya;
  const tuval = document.createElement("canvas");
  tuval.width = Math.round(bitmap.width * olcek);
  tuval.height = Math.round(bitmap.height * olcek);
  tuval.getContext("2d")!.drawImage(bitmap, 0, 0, tuval.width, tuval.height);
  return new Promise((coz) => tuval.toBlob((b) => coz(b ?? dosya), "image/jpeg", 0.92));
}

export default function FisOku() {
  const [durum, setDurum] = useState<"bos" | "okunuyor" | "kontrol" | "kaydedildi">("bos");
  const [mesaj, setMesaj] = useState("");
  const [onizleme, setOnizleme] = useState<string | null>(null);
  const [okunan, setOkunan] = useState<OkunanFis | null>(null);
  const [tarih, setTarih] = useState("");
  const [zincir, setZincir] = useState("");
  const [sube, setSube] = useState("");
  const [satirlar, setSatirlar] = useState<Satir[]>([]);
  const [tekrarSor, setTekrarSor] = useState(false);

  async function fotoSecildi(e: React.ChangeEvent<HTMLInputElement>) {
    const dosya = e.target.files?.[0];
    e.target.value = "";
    if (!dosya) return;
    if (onizleme) URL.revokeObjectURL(onizleme);
    setOnizleme(URL.createObjectURL(dosya));
    setDurum("okunuyor");
    setMesaj("");
    setTekrarSor(false);
    try {
      const govde = new FormData();
      govde.append("foto", await kucult(dosya), "fis.jpg");
      const yanit = await fetch(`${istemciApiUrl()}/fis-oku`, { method: "POST", body: govde });
      const veri = await yanit.json();
      if (!yanit.ok) throw new Error(typeof veri.detail === "string" ? veri.detail : JSON.stringify(veri.detail));
      const fis = veri as OkunanFis;
      setOkunan(fis);
      setTarih(fis.tarih ?? "");
      setZincir(fis.zincir ?? "");
      setSatirlar(
        fis.satirlar.map((s) => ({
          ...s,
          adet: yazi(s.adet),
          paket_miktari: yazi(s.paket_miktari),
          tutar: s.tutar.toFixed(2).replace(".", ","),
        })),
      );
      setDurum("kontrol");
    } catch (hata) {
      setDurum("bos");
      setMesaj(`Okunamadı: ${(hata as Error).message}. Arka uç çalışıyor mu? (README: Fiş okutma)`);
    }
  }

  function degistir(i: number, alan: keyof Satir, deger: string) {
    setSatirlar((eski) => eski.map((s, j) => (j === i ? { ...s, [alan]: deger } : s)));
  }

  const satirToplami = satirlar.reduce((t, s) => t + (sayi(s.tutar) || 0), 0);
  const fisToplami = okunan?.fis_toplami ?? null;
  const fark = fisToplami === null ? null : Math.round((fisToplami - satirToplami) * 100) / 100;
  const hatalar = satirlar.flatMap((s, i) => {
    const h: string[] = [];
    if (!s.urun.trim()) h.push(`${i + 1}. satırda ürün adı boş`);
    if (!(sayi(s.adet) > 0) || !(sayi(s.paket_miktari) > 0)) h.push(`${i + 1}. satırda adet ya da paket içeriği geçersiz`);
    if (!(sayi(s.tutar) >= 0)) h.push(`${i + 1}. satırda tutar geçersiz`);
    return h;
  });
  if (!tarih) hatalar.push("tarih boş");
  if (satirlar.length === 0) hatalar.push("hiç satır yok");

  function fisGovdesi(tekrar = false) {
    return {
      tarih,
      zincir: zincir.trim() || null,
      sube: sube.trim(),
      kaynak: "kamera",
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

  async function kaydet(tekrar = false) {
    const yanit = await fetch(`${istemciApiUrl()}/fisler`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(fisGovdesi(tekrar)),
    });
    if (yanit.status === 409) {
      setTekrarSor(true);
      setMesaj((await yanit.json()).detail);
      return;
    }
    if (!yanit.ok) {
      setMesaj(`Kaydedilemedi: ${JSON.stringify((await yanit.json()).detail)}`);
      return;
    }
    setTekrarSor(false);
    setDurum("kaydedildi");
    setMesaj(`${satirlar.length} satır kaydedildi.`);
  }

  async function csvIndir() {
    const yanit = await fetch(`${istemciApiUrl()}/fis-csv`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(fisGovdesi()),
    });
    if (!yanit.ok) {
      setMesaj(`CSV oluşturulamadı: ${JSON.stringify((await yanit.json()).detail)}`);
      return;
    }
    const baglanti = document.createElement("a");
    baglanti.href = URL.createObjectURL(await yanit.blob());
    baglanti.download = `fis_${tarih || "tarihsiz"}.csv`;
    baglanti.click();
    URL.revokeObjectURL(baglanti.href);
  }

  return (
    <>
      <h1>Fiş okut</h1>
      <p className="not">
        Fişi düz bir yüzeye koy, tamamı görünecek şekilde yukarıdan çek. Okunan satırları fişle karşılaştır;
        hiçbir şey sen onaylamadan kaydedilmez.
      </p>

      <label className="kamera-dugmesi">
        {durum === "bos" ? "Fişin fotoğrafını çek" : "Yeni fotoğraf çek"}
        <input type="file" accept="image/*" capture="environment" onChange={fotoSecildi} hidden />
      </label>

      {durum === "okunuyor" && <p>Okunuyor…</p>}
      {mesaj && <p className={durum === "kaydedildi" ? "basarili" : "veri-uyarisi"}>{mesaj}</p>}
      {tekrarSor && <button onClick={() => kaydet(true)}>Yine de kaydet</button>}

      {okunan && durum !== "bos" && (
        <div className="fis-kontrol">
          {onizleme && (
            <details>
              <summary>Fotoğraf</summary>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={onizleme} alt="Çekilen fiş" className="fis-foto" />
            </details>
          )}

          {fark === 0 ? (
            <p className="basarili">
              Satırların toplamı fişteki TOPLAM ile tutuyor: {tl(satirToplami)} TL. Fiyatlar büyük olasılıkla doğru okundu.
            </p>
          ) : fisToplami !== null ? (
            <p className="veri-uyarisi">
              Satırların toplamı {tl(satirToplami)} TL, fişteki TOPLAM {tl(fisToplami)} TL (fark {tl(fark ?? 0)} TL).
              Eksik ya da yanlış okunan satır olabilir; fişle karşılaştır.
              {fark !== null && fark > 0 && (
                <button
                  type="button"
                  onClick={() =>
                    setSatirlar((e) => [...e, { urun: "", okunan_ad: "", kayitli_urun: false, birim: "adet", adet: "1",
                      paket_miktari: "1", tutar: fark.toFixed(2).replace(".", ","), uyarilar: ["eksik satır: adını ve miktarını yaz"], guven: 0 }])
                  }
                >
                  {tl(fark)} TL&apos;lik satır ekle
                </button>
              )}
            </p>
          ) : (
            <p className="veri-uyarisi">Fişteki TOPLAM okunamadı; tutarları fişle tek tek karşılaştır.</p>
          )}
          {okunan.uyarilar
            .filter((u) => !u.startsWith("Satırların toplamı") && !u.startsWith("Fişteki TOPLAM"))
            .map((u) => <p key={u} className="veri-uyarisi">{u}</p>)}

          <div className="fis-bilgi">
            <label>Tarih<input type="date" value={tarih} onChange={(e) => setTarih(e.target.value)} required /></label>
            <label>Market<input value={zincir} onChange={(e) => setZincir(e.target.value)} placeholder="ör. Market A" /></label>
            <label>Şube<input value={sube} onChange={(e) => setSube(e.target.value)} /></label>
          </div>

          <div className="fis-satirlar">
            {satirlar.map((s, i) => (
              <div key={i} className={s.uyarilar.length || s.guven < 0.8 ? "fis-satir dikkat" : "fis-satir"}>
                <input className="urun" value={s.urun} onChange={(e) => degistir(i, "urun", e.target.value)} aria-label="Ürün" />
                <select value={s.birim} onChange={(e) => degistir(i, "birim", e.target.value)} aria-label="Birim">
                  <option value="kg">kg</option><option value="l">l</option><option value="adet">adet</option>
                </select>
                <label>adet<input inputMode="decimal" value={s.adet} onChange={(e) => degistir(i, "adet", e.target.value)} /></label>
                <label>paket ({s.birim})<input inputMode="decimal" value={s.paket_miktari} onChange={(e) => degistir(i, "paket_miktari", e.target.value)} /></label>
                <label>tutar (TL)<input inputMode="decimal" value={s.tutar} onChange={(e) => degistir(i, "tutar", e.target.value)} /></label>
                <button type="button" onClick={() => setSatirlar((e) => e.filter((_, j) => j !== i))} aria-label="Satırı sil">Sil</button>
                {s.kayitli_urun && s.okunan_ad !== s.urun && <p className="not">Kayıtlı ürünle eşleşti; fişte: {s.okunan_ad}</p>}
                {s.uyarilar.map((u) => <p key={u} className="not uyari">{u}</p>)}
              </div>
            ))}
            <button type="button" onClick={() => setSatirlar((e) => [...e, { urun: "", okunan_ad: "", kayitli_urun: false, birim: "adet", adet: "1", paket_miktari: "1", tutar: "", uyarilar: [], guven: 1 }])}>
              Satır ekle
            </button>
          </div>

          {hatalar.length > 0 && <p className="veri-uyarisi">Kaydetmeden önce: {hatalar.join("; ")}.</p>}
          <div className="dugmeler">
            <button onClick={() => kaydet()} disabled={hatalar.length > 0 || durum === "kaydedildi"}>Onayla ve kaydet</button>
            <button onClick={csvIndir} disabled={hatalar.length > 0}>CSV indir</button>
          </div>
          <p className="not">
            CSV, fiş şablonuyla aynı biçimdedir: birkaç fişi birleştirip <code>sepet fis-yukle</code> ile yükleyebilirsin.
            Okuma {okunan.sure_sn} sn sürdü.
          </p>
          <details>
            <summary>Okunan ham metin</summary>
            <pre className="ham">{okunan.ham_metin.join("\n")}</pre>
          </details>
        </div>
      )}
    </>
  );
}
