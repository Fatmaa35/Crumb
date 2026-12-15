"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ApiHatasi, BaglantiYok, api, apiJson, jsonGonder, type Birim, type FisGirdi, type OkunanFis } from "../../lib/api";
import { bekleyenFotolar, fisBeklet, fotoBeklet, sil, type BekleyenFoto } from "../../lib/bekleyen";
import { bugun, gunAdi, sayi, tl, yazi } from "../../lib/bicim";

// Fişi telefon kamerasıyla çek, okunan satırları kontrol et, onaylayınca kaydet ya da CSV indir.
// Fotoğraf yalnız senin çalıştırdığın arka uca gider; orada bellekte okunur ve saklanmaz.
// Sunucuya ulaşılamazsa (markette, ev ağı dışında) fotoğraf telefonda bekler; istersen fişi elle de
// girebilirsin, o da telefonda bekler ve bağlantı gelince kaydedilir.

type Satir = {
  urun: string;
  okunan_ad: string;
  kayitli_urun: boolean;
  birim: Birim;
  adet: string;
  paket_miktari: string;
  tutar: string;
  uyarilar: string[];
  guven: number;
};

type Durum = "bos" | "okunuyor" | "kontrol" | "kaydedildi";

const EN_BUYUK_KENAR = 2000;
const bosSatir = (tutar = "", uyarilar: string[] = []): Satir => ({
  urun: "", okunan_ad: "", kayitli_urun: false, birim: "adet", adet: "1", paket_miktari: "1", tutar, uyarilar, guven: 1,
});

/** Büyük fotoğrafı göndermeden önce küçültür: yükleme hızlanır, telefonda daha az yer kaplar. */
async function kucult(dosya: Blob): Promise<Blob> {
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
  const [durum, setDurum] = useState<Durum>("bos");
  const [mesaj, setMesaj] = useState<{ tur: "tamam" | "uyari"; metin: string } | null>(null);
  const [onizleme, setOnizleme] = useState<string | null>(null);
  const [okunan, setOkunan] = useState<OkunanFis | null>(null);
  const [tarih, setTarih] = useState("");
  const [zincir, setZincir] = useState("");
  const [sube, setSube] = useState("");
  const [satirlar, setSatirlar] = useState<Satir[]>([]);
  const [tekrarSor, setTekrarSor] = useState(false);
  const [bekleyenler, setBekleyenler] = useState<BekleyenFoto[]>([]);
  // Bekleyen bir fotoğraftan okunduysa, fiş kaydedilince o fotoğraf telefondan silinir.
  const [kaynakFoto, setKaynakFoto] = useState<number | null>(null);
  const [sonFoto, setSonFoto] = useState<Blob | null>(null);

  const bekleyenleriOku = useCallback(() => {
    bekleyenFotolar().then(setBekleyenler).catch(() => {});
  }, []);

  useEffect(() => {
    bekleyenleriOku();
    window.addEventListener("sepet-bekleyen", bekleyenleriOku);
    return () => window.removeEventListener("sepet-bekleyen", bekleyenleriOku);
  }, [bekleyenleriOku]);

  function fotoyuGoster(foto: Blob) {
    if (onizleme) URL.revokeObjectURL(onizleme);
    setOnizleme(URL.createObjectURL(foto));
  }

  async function oku(foto: Blob, bekleyenId: number | null) {
    fotoyuGoster(foto);
    setSonFoto(foto);
    setDurum("okunuyor");
    setMesaj(null);
    setTekrarSor(false);
    setKaynakFoto(bekleyenId);
    try {
      const govde = new FormData();
      govde.append("foto", foto, "fis.jpg");
      const fis = await apiJson<OkunanFis>("/fis-oku", { method: "POST", body: govde });
      setOkunan(fis);
      setTarih(fis.tarih ?? "");
      setZincir(fis.zincir ?? "");
      setSube("");
      setSatirlar(
        fis.satirlar.map((s) => ({
          ...s,
          adet: yazi(s.adet),
          paket_miktari: yazi(s.paket_miktari),
          tutar: s.tutar.toFixed(2).replace(".", ","),
        })),
      );
      setDurum("kontrol");
    } catch (h) {
      setDurum("bos");
      if (h instanceof BaglantiYok) {
        if (bekleyenId === null) {
          await fotoBeklet(foto);
          setMesaj({
            tur: "uyari",
            metin: "Sunucuya ulaşılamadı. Fotoğraf telefonda saklandı; bağlantı gelince bu sayfadan okutabilirsin. İstersen şimdi elle de girebilirsin.",
          });
        } else {
          setMesaj({ tur: "uyari", metin: "Sunucuya hâlâ ulaşılamıyor. Fotoğraf telefonda beklemeye devam ediyor." });
        }
      } else {
        setMesaj({ tur: "uyari", metin: `Okunamadı: ${h instanceof Error ? h.message : String(h)}. Fişi elle girebilirsin.` });
      }
    }
  }

  async function fotoSecildi(e: React.ChangeEvent<HTMLInputElement>) {
    const dosya = e.target.files?.[0];
    e.target.value = "";
    if (dosya) oku(await kucult(dosya), null);
  }

  function elleGir() {
    setOkunan(null);
    setTarih(bugun());
    setZincir("");
    setSube("");
    setSatirlar([bosSatir()]);
    setMesaj(null);
    setTekrarSor(false);
    setDurum("kontrol");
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

  function fisGovdesi(tekrar = false): FisGirdi {
    return {
      tarih,
      zincir: zincir.trim() || null,
      sube: sube.trim(),
      kaynak: okunan ? "kamera" : "manuel",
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

  async function bitti(metin: string) {
    if (kaynakFoto !== null) await sil("fotograflar", kaynakFoto);
    setKaynakFoto(null);
    setTekrarSor(false);
    setDurum("kaydedildi");
    setMesaj({ tur: "tamam", metin });
  }

  async function kaydet(tekrar = false) {
    try {
      await api("/fisler", jsonGonder("POST", fisGovdesi(tekrar)));
      await bitti(`${satirlar.length} satır kaydedildi (${tl(satirToplami)}).`);
    } catch (h) {
      if (h instanceof BaglantiYok) {
        await fisBeklet(fisGovdesi(tekrar));
        await bitti("Bağlantı yok. Fiş telefonda bekliyor, bağlantı gelince kendiliğinden kaydedilecek.");
      } else if (h instanceof ApiHatasi && h.durum === 409) {
        setTekrarSor(true);
        setMesaj({ tur: "uyari", metin: h.message });
      } else {
        setMesaj({ tur: "uyari", metin: `Kaydedilemedi: ${h instanceof Error ? h.message : String(h)}` });
      }
    }
  }

  async function csvIndir() {
    try {
      const yanit = await api("/fis-csv", jsonGonder("POST", fisGovdesi()));
      const baglanti = document.createElement("a");
      baglanti.href = URL.createObjectURL(await yanit.blob());
      baglanti.download = `fis_${tarih || "tarihsiz"}.csv`;
      baglanti.click();
      URL.revokeObjectURL(baglanti.href);
    } catch (h) {
      setMesaj({ tur: "uyari", metin: h instanceof BaglantiYok ? "CSV için sunucuya ulaşılamadı." : `CSV oluşturulamadı: ${(h as Error).message}` });
    }
  }

  return (
    <>
      <h1>Fiş okut</h1>
      <p className="not">
        Fişi düz bir yüzeye koy, tamamı görünecek şekilde yukarıdan çek. Okunan satırları fişle karşılaştır;
        hiçbir şey sen onaylamadan kaydedilmez. Fiş yanında değilse <Link href="/fis-ekle">elle ekleyebilirsin</Link>.
      </p>

      <div className="dugmeler">
        <label className="kamera-dugmesi">
          {durum === "bos" ? "Fişin fotoğrafını çek" : "Yeni fotoğraf çek"}
          <input type="file" accept="image/*" capture="environment" onChange={fotoSecildi} hidden />
        </label>
        {durum !== "kontrol" && (
          <button type="button" onClick={elleGir}>Elle gir</button>
        )}
      </div>

      {bekleyenler.length > 0 && durum !== "okunuyor" && (
        <section className="bekleyenler">
          <h2>Okunmayı bekleyen fotoğraflar</h2>
          <ul className="foto-listesi">
            {bekleyenler.map((b) => (
              <BekleyenFotoSatiri key={b.id} kayit={b} oku={() => oku(b.foto, b.id!)} sil={() => window.confirm("Fotoğraf silinsin mi?") && sil("fotograflar", b.id!)} />
            ))}
          </ul>
        </section>
      )}

      {durum === "okunuyor" && <p role="status">Okunuyor…</p>}
      {mesaj && <p className={mesaj.tur === "tamam" ? "basarili" : "veri-uyarisi"} role="status">{mesaj.metin}</p>}
      {tekrarSor && <button type="button" onClick={() => kaydet(true)}>Yine de kaydet</button>}
      {durum === "kaydedildi" && (
        <p>
          <Link href="/">Panoya bak</Link> · <Link href="/gecmis">Geçmiş</Link>
        </p>
      )}

      {durum === "kontrol" && (
        <div className="fis-kontrol">
          {onizleme && sonFoto && (
            <details>
              <summary>Fotoğraf</summary>
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={onizleme} alt="Çekilen fiş" className="fis-foto" />
            </details>
          )}

          {okunan &&
            (fark === 0 ? (
              <p className="basarili">
                Satırların toplamı fişteki TOPLAM ile tutuyor: {tl(satirToplami)}. Fiyatlar büyük olasılıkla doğru okundu.
              </p>
            ) : fisToplami !== null ? (
              <p className="veri-uyarisi">
                Satırların toplamı {tl(satirToplami)}, fişteki TOPLAM {tl(fisToplami)} (fark {tl(fark ?? 0)}).
                Eksik ya da yanlış okunan satır olabilir; fişle karşılaştır.
                {fark !== null && fark > 0 && (
                  <button
                    type="button"
                    onClick={() => setSatirlar((e) => [...e, { ...bosSatir(fark.toFixed(2).replace(".", ","), ["eksik satır: adını ve miktarını yaz"]), guven: 0 }])}
                  >
                    {tl(fark)} tutarında satır ekle
                  </button>
                )}
              </p>
            ) : (
              <p className="veri-uyarisi">Fişteki TOPLAM okunamadı; tutarları fişle tek tek karşılaştır.</p>
            ))}
          {okunan?.uyarilar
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
                <input className="urun" value={s.urun} onChange={(e) => degistir(i, "urun", e.target.value)} aria-label={`${i + 1}. ürün`} placeholder="Ürün" />
                <select value={s.birim} onChange={(e) => degistir(i, "birim", e.target.value)} aria-label="Birim">
                  <option value="kg">kg</option><option value="l">l</option><option value="adet">adet</option>
                </select>
                <label>adet<input inputMode="decimal" value={s.adet} onChange={(e) => degistir(i, "adet", e.target.value)} /></label>
                <label>paket ({s.birim})<input inputMode="decimal" value={s.paket_miktari} onChange={(e) => degistir(i, "paket_miktari", e.target.value)} /></label>
                <label>tutar (TL)<input inputMode="decimal" value={s.tutar} onChange={(e) => degistir(i, "tutar", e.target.value)} /></label>
                <button type="button" className="bag" onClick={() => setSatirlar((e) => e.filter((_, j) => j !== i))} aria-label="Satırı sil">Sil</button>
                {s.kayitli_urun && s.okunan_ad !== s.urun && <p className="not">Kayıtlı ürünle eşleşti; fişte: {s.okunan_ad}</p>}
                {s.uyarilar.map((u) => <p key={u} className="not uyari">{u}</p>)}
              </div>
            ))}
            <button type="button" onClick={() => setSatirlar((e) => [...e, bosSatir()])}>Satır ekle</button>
          </div>

          {hatalar.length > 0 && <p className="veri-uyarisi">Kaydetmeden önce: {hatalar.join("; ")}.</p>}
          <div className="dugmeler">
            <button type="button" className="ana-dugme" onClick={() => kaydet()} disabled={hatalar.length > 0}>Onayla ve kaydet</button>
            <button type="button" onClick={csvIndir} disabled={hatalar.length > 0}>CSV indir</button>
          </div>
          {okunan && (
            <>
              <p className="not">
                CSV, fiş şablonuyla aynı biçimdedir: Geçmiş sayfasından ya da <code>sepet fis-yukle</code> ile yükleyebilirsin.
                Okuma {okunan.sure_sn} sn sürdü.
              </p>
              <details>
                <summary>Okunan ham metin</summary>
                <pre className="ham">{okunan.ham_metin.join("\n")}</pre>
              </details>
            </>
          )}
        </div>
      )}
    </>
  );
}

function BekleyenFotoSatiri({ kayit, oku, sil }: { kayit: BekleyenFoto; oku: () => void; sil: () => void }) {
  const [adres, setAdres] = useState<string | null>(null);
  useEffect(() => {
    const a = URL.createObjectURL(kayit.foto);
    setAdres(a);
    return () => URL.revokeObjectURL(a);
  }, [kayit.foto]);
  return (
    <li>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      {adres && <img src={adres} alt="" />}
      <span>{gunAdi(kayit.eklenme)}</span>
      <button type="button" onClick={oku}>Oku</button>
      <button type="button" className="bag" onClick={sil}>Sil</button>
    </li>
  );
}
