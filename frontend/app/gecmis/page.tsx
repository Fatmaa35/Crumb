"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiHatasi, BaglantiYok, api, apiJson, type GecmisFis, type YuklemeOzeti } from "../../lib/api";
import { bekleyenFisler, bekleyenFotolar, bekleyenleriGonder, sil, type BekleyenFis, type BekleyenFoto } from "../../lib/bekleyen";
import { ayAdi, gunAdi, tl, yazi } from "../../lib/bicim";

const SAYFA = 30;
const KAYNAK = { manuel: "elle", csv: "CSV", kamera: "fotoğraf" } as const;

function hataMetni(h: unknown): string {
  if (h instanceof BaglantiYok) return "Sunucuya ulaşılamadı. Bağlantı gelince yeniden dene.";
  if (h instanceof ApiHatasi) return h.message;
  return String(h);
}

export default function GecmisSayfasi() {
  const [fisler, setFisler] = useState<GecmisFis[]>([]);
  const [toplam, setToplam] = useState<number | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [yukleniyor, setYukleniyor] = useState(false);

  const getir = useCallback(async (atla: number) => {
    setYukleniyor(true);
    setHata(null);
    try {
      const v = await apiJson<{ toplam: number; fisler: GecmisFis[] }>(`/fisler?sinir=${SAYFA}&atla=${atla}`);
      setToplam(v.toplam);
      setFisler((onceki) => (atla === 0 ? v.fisler : [...onceki, ...v.fisler]));
    } catch (h) {
      setHata(hataMetni(h));
    } finally {
      setYukleniyor(false);
    }
  }, []);

  useEffect(() => {
    getir(0);
  }, [getir]);

  async function fisiSil(f: GecmisFis) {
    if (!window.confirm(`${gunAdi(f.tarih)} tarihli ${f.zincir ?? ""} fişi (${tl(f.toplam)}) silinsin mi? Bu geri alınamaz.`)) return;
    try {
      await api(`/fisler/${f.id}`, { method: "DELETE" });
      setFisler((l) => l.filter((x) => x.id !== f.id));
      setToplam((t) => (t === null ? t : t - 1));
    } catch (h) {
      setHata(hataMetni(h));
    }
  }

  // Aylara göre grupla (fişler en yeni önce gelir).
  const gruplar: { ay: string; fisler: GecmisFis[]; toplam: number }[] = [];
  for (const f of fisler) {
    const ay = f.tarih.slice(0, 7);
    const son = gruplar[gruplar.length - 1];
    if (son?.ay === ay) {
      son.fisler.push(f);
      son.toplam += f.toplam;
    } else gruplar.push({ ay, fisler: [f], toplam: f.toplam });
  }

  return (
    <>
      <h1>Geçmiş</h1>
      <Bekleyenler yenile={() => getir(0)} />
      {hata && <p className="veri-uyarisi" role="alert">{hata}</p>}
      {toplam === 0 && (
        <p>
          Henüz fiş yok. <Link href="/fis-oku">Fiş okut</Link> ya da <Link href="/fis-ekle">elle ekle</Link>.
        </p>
      )}
      {gruplar.map((g) => (
        <section key={g.ay} className="ay-grubu">
          <h2>
            {ayAdi(g.ay)} <small>{g.fisler.length} fiş · {tl(g.toplam)}</small>
          </h2>
          <ul className="fis-listesi">
            {g.fisler.map((f) => (
              <li key={f.id}>
                <details>
                  <summary>
                    <span className="fis-tarih">{gunAdi(f.tarih)}</span>
                    <span className="fis-yer">{f.zincir ?? "Market belirtilmemiş"}{f.sube ? `, ${f.sube}` : ""}</span>
                    <span className="fis-tutar">{tl(f.toplam)}</span>
                  </summary>
                  <table>
                    <thead>
                      <tr><th>Ürün</th><th>Miktar</th><th>Tutar</th><th>Birim fiyat</th></tr>
                    </thead>
                    <tbody>
                      {f.satirlar.map((s, i) => (
                        <tr key={i}>
                          <td>
                            {s.urun}
                            <br />
                            <span className="not">{s.kategori}</span>
                          </td>
                          <td>{s.adet > 1 ? `${s.adet} × ` : ""}{yazi(s.paket_miktari)} {s.birim}</td>
                          <td>{tl(s.tutar)}</td>
                          <td>{tl(s.birim_fiyat)}/{s.birim}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <div className="dugmeler">
                    <span className="not">
                      {f.satir_sayisi} satır · {KAYNAK[f.kaynak]}
                    </span>
                    <button type="button" className="tehlike" onClick={() => fisiSil(f)}>Fişi sil</button>
                  </div>
                </details>
              </li>
            ))}
          </ul>
        </section>
      ))}
      {toplam !== null && fisler.length < toplam && (
        <button type="button" onClick={() => getir(fisler.length)} disabled={yukleniyor}>
          {yukleniyor ? "Yükleniyor…" : `Daha eski fişler (${toplam - fisler.length})`}
        </button>
      )}
      <DosyaIslemleri bos={toplam === 0} yuklendi={() => getir(0)} />
    </>
  );
}

function Bekleyenler({ yenile }: { yenile: () => void }) {
  const [fisler, setFisler] = useState<BekleyenFis[]>([]);
  const [fotolar, setFotolar] = useState<BekleyenFoto[]>([]);
  const [mesaj, setMesaj] = useState<string | null>(null);

  const oku = useCallback(() => {
    bekleyenFisler().then(setFisler).catch(() => {});
    bekleyenFotolar().then(setFotolar).catch(() => {});
  }, []);

  useEffect(() => {
    oku();
    window.addEventListener("sepet-bekleyen", oku);
    return () => window.removeEventListener("sepet-bekleyen", oku);
  }, [oku]);

  if (fisler.length === 0 && fotolar.length === 0) return null;

  async function simdiGonder() {
    setMesaj(null);
    const s = await bekleyenleriGonder();
    if (s.baglantiYok) setMesaj("Sunucuya hâlâ ulaşılamıyor. Fişler telefonda bekliyor.");
    else setMesaj(`${s.gonderilen} fiş kaydedildi${s.zatenVar ? `, ${s.zatenVar} tanesi zaten kayıtlıydı` : ""}${s.hatali ? `, ${s.hatali} tanesinde sorun var` : ""}.`);
    if (s.gonderilen) yenile();
  }

  return (
    <section id="bekleyenler" className="bekleyenler">
      <h2>Gönderilmeyi bekleyenler</h2>
      {fisler.length > 0 && (
        <ul className="fis-listesi">
          {fisler.map((b) => (
            <li key={b.id} className={b.hata ? "dikkat" : undefined}>
              <div className="bekleyen-satir">
                <span>
                  {gunAdi(b.fis.tarih)}, {b.fis.zincir ?? "market yok"}: {b.fis.satirlar.length} satır,{" "}
                  {tl(b.fis.satirlar.reduce((t, s) => t + s.tutar, 0))}
                  {b.hata && <span className="uyari"> Sunucu kabul etmedi: {b.hata}</span>}
                </span>
                <button type="button" className="bag" onClick={() => window.confirm("Bekleyen fiş silinsin mi?") && sil("fisler", b.id!)}>
                  Sil
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
      {fotolar.length > 0 && (
        <p>
          {fotolar.length} fotoğraf okunmayı bekliyor. <Link href="/fis-oku">Okut</Link>
        </p>
      )}
      {fisler.length > 0 && (
        <button type="button" onClick={simdiGonder}>Şimdi gönder</button>
      )}
      {mesaj && <p className="not" role="status">{mesaj}</p>}
    </section>
  );
}

/** Yedek alma ve CSV'den toplu yükleme. Seyrek kullanıldığı için kapalı gelir; fiş yoksa ya da
 *  bağlantı #yukle ile gelindiyse açık gelir. */
function DosyaIslemleri({ bos, yuklendi }: { bos: boolean; yuklendi: () => void }) {
  const [acik, setAcik] = useState(false);
  const kutu = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    const isaretli = window.location.hash === "#yukle";
    if (bos || isaretli) setAcik(true);
    if (isaretli) requestAnimationFrame(() => kutu.current?.scrollIntoView());
  }, [bos]);
  return (
    <details ref={kutu} id="yukle" className="dosya-islemleri" open={acik} onToggle={(e) => setAcik(e.currentTarget.open)}>
      <summary>Yedek al ve toplu yükle</summary>
      <DisaAktar />
      <CsvYukle yuklendi={yuklendi} />
    </details>
  );
}

function DisaAktar() {
  const [hata, setHata] = useState<string | null>(null);
  async function indir() {
    setHata(null);
    try {
      const yanit = await api("/fisler/disa-aktar");
      const ad = /filename="([^"]+)"/.exec(yanit.headers.get("content-disposition") ?? "")?.[1] ?? "fisler.csv";
      const adres = URL.createObjectURL(await yanit.blob());
      const a = document.createElement("a");
      a.href = adres;
      a.download = ad;
      a.click();
      URL.revokeObjectURL(adres);
    } catch (h) {
      setHata(hataMetni(h));
    }
  }
  return (
    <section>
      <h3>Yedek al</h3>
      <p className="not">Bütün fişlerin tek bir CSV dosyası olarak iner.</p>
      <button type="button" onClick={indir}>CSV indir</button>
      {hata && <p className="veri-uyarisi" role="alert">{hata}</p>}
    </section>
  );
}

function CsvYukle({ yuklendi }: { yuklendi: () => void }) {
  const girdi = useRef<HTMLInputElement>(null);
  const [dosya, setDosya] = useState<File | null>(null);
  const [onizleme, setOnizleme] = useState<YuklemeOzeti | null>(null);
  const [sonuc, setSonuc] = useState<YuklemeOzeti | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [bekliyor, setBekliyor] = useState(false);

  async function gonder(d: File, kuru: boolean) {
    setHata(null);
    setBekliyor(true);
    const form = new FormData();
    form.append("dosya", d);
    form.append("kuru", String(kuru));
    try {
      const ozet = await apiJson<YuklemeOzeti>("/fis-yukle", { method: "POST", body: form });
      if (kuru) setOnizleme(ozet);
      else {
        setSonuc(ozet);
        setOnizleme(null);
        setDosya(null);
        if (girdi.current) girdi.current.value = "";
        yuklendi();
      }
    } catch (h) {
      setHata(hataMetni(h));
      setOnizleme(null);
    } finally {
      setBekliyor(false);
    }
  }

  return (
    <section>
      <h3>CSV'den toplu yükle</h3>
      <p className="not">
        <a href="/fis_sablonu.csv" download>Şablonu</a> Excel'de doldur, CSV olarak kaydet, buradan seç. Yüklemeden önce özet gösterilir.
      </p>
      <input
        ref={girdi}
        type="file"
        accept=".csv,text/csv"
        onChange={(e) => {
          const d = e.target.files?.[0] ?? null;
          setDosya(d);
          setOnizleme(null);
          setSonuc(null);
          if (d) gonder(d, true);
        }}
      />
      {bekliyor && <p className="not">Denetleniyor…</p>}
      {hata && <p className="veri-uyarisi" role="alert">{hata}</p>}
      {onizleme && dosya && (
        <div className="onizleme">
          <p>
            {onizleme.fis_sayisi} fiş, {onizleme.satir_sayisi} satır, {onizleme.urun_sayisi} ürün ({gunAdi(onizleme.ilk_tarih)} – {gunAdi(onizleme.son_tarih)}).{" "}
            {onizleme.yuklenen} fiş yüklenecek{onizleme.atlanan ? `, ${onizleme.atlanan} tanesi zaten kayıtlı olduğu için atlanacak` : ""}.
          </p>
          {onizleme.uyarilar.length > 0 && (
            <ul className="veri-uyarisi">{onizleme.uyarilar.map((u) => <li key={u}>{u}</li>)}</ul>
          )}
          <div className="dugmeler">
            <button type="button" className="ana-dugme" disabled={bekliyor || onizleme.yuklenen === 0} onClick={() => gonder(dosya, false)}>
              {onizleme.yuklenen} fişi yükle
            </button>
            <button type="button" onClick={() => { setOnizleme(null); setDosya(null); if (girdi.current) girdi.current.value = ""; }}>
              Vazgeç
            </button>
          </div>
        </div>
      )}
      {sonuc && (
        <p className="basarili" role="status">
          {sonuc.yuklenen} fiş yüklendi{sonuc.atlanan ? `, ${sonuc.atlanan} tanesi zaten kayıtlıydı` : ""}.
        </p>
      )}
    </section>
  );
}
