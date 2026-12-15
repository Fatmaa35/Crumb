"use client";

// Alışveriş listesi. Liste telefonda durur (markette bağlantı olmasa da açılır); sunucu yalnız
// öneri ve tahmini tutar verir. Öneriler, bir ürünü genelde kaç günde bir aldığına bakar.

import { useEffect, useMemo, useState } from "react";
import { ApiHatasi, BaglantiYok, apiJson, jsonGonder, oturum, type ListeOnerileri, type ListeOnerisi, type ListeTahmini, type ListeTahminKalemi } from "../../lib/api";
import { gunAdi, sayi, tl } from "../../lib/bicim";
import { kaydet, kayitliOku, useKayitli } from "../../lib/kayitli";

type Kalem = { id: string; ad: string; adet: number | null; alindi: boolean };

const listeAnahtari = (ad: string) => `sepet.liste.${ad}`;

function listeOku(): Kalem[] {
  const o = oturum();
  if (!o) return [];
  try {
    return JSON.parse(localStorage.getItem(listeAnahtari(o.ad)) ?? "[]") as Kalem[];
  } catch {
    return [];
  }
}

function yeniId() {
  return `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`;
}

const anahtarAd = (ad: string) => ad.trim().toLocaleLowerCase("tr-TR");

export default function ListeSayfasi() {
  const [kalemler, setKalemler] = useState<Kalem[] | null>(null);
  const [ad, setAd] = useState("");
  const [adet, setAdet] = useState("");
  const [tahmin, setTahmin] = useState<ListeTahmini | null>(null);
  const [tahminEski, setTahminEski] = useState(false);
  const [tahminHata, setTahminHata] = useState<string | null>(null);
  const oneri = useKayitli<ListeOnerileri>("/liste/oneriler");

  useEffect(() => {
    setKalemler(listeOku());
    const k = kayitliOku<ListeTahmini>("liste-tahmin");
    if (k) setTahmin(k.veri);
  }, []);

  // Liste her değişince telefona yaz.
  useEffect(() => {
    const o = oturum();
    if (o && kalemler) localStorage.setItem(listeAnahtari(o.ad), JSON.stringify(kalemler));
  }, [kalemler]);

  const alinacak = useMemo(() => (kalemler ?? []).filter((k) => !k.alindi), [kalemler]);
  const imza = JSON.stringify(alinacak.map((k) => [k.ad, k.adet]));

  // Tahmini tutar: liste durulunca sunucuya sor.
  useEffect(() => {
    if (!kalemler) return;
    if (alinacak.length === 0) {
      setTahmin(null);
      return;
    }
    const z = window.setTimeout(() => {
      apiJson<ListeTahmini>("/liste/tahmin", jsonGonder("POST", { kalemler: alinacak.map((k) => ({ ad: k.ad, adet: k.adet })) }))
        .then((t) => {
          setTahmin(t);
          setTahminEski(false);
          setTahminHata(null);
          kaydet("liste-tahmin", t);
        })
        .catch((h) => {
          if (h instanceof BaglantiYok) setTahminEski(true);
          else setTahminHata(h instanceof ApiHatasi ? h.message : String(h));
        });
    }, 600);
    return () => window.clearTimeout(z);
  }, [imza]);

  function ekle(yeniAd: string, yeniAdet: number | null) {
    const temiz = yeniAd.trim().slice(0, 120);
    if (!temiz) return;
    setKalemler((l) => {
      const liste = l ?? [];
      if (liste.some((k) => !k.alindi && anahtarAd(k.ad) === anahtarAd(temiz))) return liste;
      return [...liste, { id: yeniId(), ad: temiz, adet: yeniAdet, alindi: false }];
    });
  }

  function gonder(e: React.FormEvent) {
    e.preventDefault();
    const n = sayi(adet);
    ekle(ad, Number.isFinite(n) && n > 0 ? Math.min(n, 1000) : null);
    setAd("");
    setAdet("");
  }

  const isaretle = (id: string) => setKalemler((l) => (l ?? []).map((k) => (k.id === id ? { ...k, alindi: !k.alindi } : k)));
  const sil = (id: string) => setKalemler((l) => (l ?? []).filter((k) => k.id !== id));
  const alinanlariTemizle = () => setKalemler((l) => (l ?? []).filter((k) => !k.alindi));

  const tahminHaritasi = new Map<string, ListeTahminKalemi>();
  for (const t of tahmin?.kalemler ?? []) tahminHaritasi.set(anahtarAd(t.ad), t);
  const listedekiler = new Set((kalemler ?? []).filter((k) => !k.alindi).map((k) => anahtarAd(k.ad)));
  const alinanSayi = (kalemler ?? []).length - alinacak.length;

  return (
    <>
      <div className="baslik-satiri">
        <h1>Alışveriş listesi</h1>
      </div>

      <form className="liste-formu" onSubmit={gonder}>
        <label>
          <span className="gizli">Ürün</span>
          <input value={ad} onChange={(e) => setAd(e.target.value)} placeholder="Ürün (ör. süt)" maxLength={120} />
        </label>
        <label>
          <span className="gizli">Paket sayısı</span>
          <input value={adet} onChange={(e) => setAdet(e.target.value)} placeholder="Adet" inputMode="decimal" className="kisa" />
        </label>
        <button type="submit" className="ana-dugme" disabled={!ad.trim()}>
          Ekle
        </button>
      </form>

      {kalemler && kalemler.length === 0 && <p className="not">Liste boş. Aşağıdaki önerilerden ekleyebilir ya da kendin yazabilirsin.</p>}

      {kalemler && kalemler.length > 0 && (
        <section>
          <ul className="liste">
            {kalemler.map((k) => {
              const t = k.alindi ? undefined : tahminHaritasi.get(anahtarAd(k.ad));
              return (
                <li key={k.id} className={k.alindi ? "alindi" : undefined}>
                  <label className="liste-kalem">
                    <input type="checkbox" checked={k.alindi} onChange={() => isaretle(k.id)} />
                    <span>
                      <span className="urun-ad">
                        {k.ad}
                        {k.adet ? ` × ${k.adet.toLocaleString("tr-TR")}` : ""}
                      </span>
                      {t && <KalemNotu t={t} />}
                    </span>
                  </label>
                  <span className="liste-sag">
                    {t?.tahmini_tutar != null && <strong>{tl(t.tahmini_tutar)}</strong>}
                    <button type="button" className="bag" aria-label={`${k.ad} sil`} onClick={() => sil(k.id)}>
                      Sil
                    </button>
                  </span>
                </li>
              );
            })}
          </ul>
          {alinanSayi > 0 && (
            <button type="button" className="bag" onClick={alinanlariTemizle}>
              Alınan {alinanSayi} ürünü listeden kaldır
            </button>
          )}
          <Toplam t={tahmin} bos={alinacak.length === 0} eski={tahminEski} hata={tahminHata} />
        </section>
      )}

      <section>
        <h2>Öneriler</h2>
        {oneri.eski && <p className="serit cevrimdisi">Sunucuya ulaşılamadı. {gunAdi(oneri.eski)} tarihli öneriler gösteriliyor.</p>}
        {oneri.hata && <p className="veri-uyarisi" role="alert">{oneri.hata}</p>}
        {!oneri.veri && oneri.yukleniyor && <p className="not">Yükleniyor…</p>}
        {oneri.veri && <Oneriler v={oneri.veri} listede={listedekiler} ekle={ekle} />}
      </section>
    </>
  );
}

function KalemNotu({ t }: { t: ListeTahminKalemi }) {
  if (!t.eslesen) return <span className="not">Fişlerinde bulunamadı, tutara katılmadı.</span>;
  const parcalar = [t.eslesen !== t.ad ? t.eslesen : null, t.miktar_metni, t.son_zincir ? `son ${t.son_zincir}` : null].filter(Boolean);
  return (
    <span className="not">
      {parcalar.join(" · ")}
      {t.fiyat_eski && t.fiyat_tarihi ? ` · fiyat ${gunAdi(t.fiyat_tarihi)} tarihli` : ""}
      {t.en_ucuz_zincir && t.en_ucuz_tutar != null ? ` · ${t.en_ucuz_zincir}'de ${tl(t.en_ucuz_tutar)}` : ""}
    </span>
  );
}

function Toplam({ t, bos, eski, hata }: { t: ListeTahmini | null; bos: boolean; eski: boolean; hata: string | null }) {
  if (bos) return null;
  if (hata) return <p className="veri-uyarisi" role="alert">{hata}</p>;
  if (!t) return eski ? <p className="not">Tahmini tutar için bağlantı gerekiyor.</p> : null;
  return (
    <div className="liste-toplam">
      <div>
        <span>Tahmini tutar</span>
        <strong>{tl(t.toplam)}</strong>
      </div>
      {t.en_ucuzla_toplam < t.toplam - 0.5 && (
        <p className="not">Her ürünü son 60 günde en ucuz aldığın yerden alsan yaklaşık {tl(t.en_ucuzla_toplam)}.</p>
      )}
      <p className="not">
        Son ödediğin fiyatlarla hesaplandı.
        {t.bilinmeyen > 0 ? ` ${t.bilinmeyen} ürün fişlerinde yok, tutara katılmadı.` : ""}
        {t.eski_fiyatli > 0 ? ` ${t.eski_fiyatli} ürünün fiyatı 60 günden eski.` : ""}
        {eski ? " Sunucuya ulaşılamadığı için son hesaplanan tutar gösteriliyor." : ""}
      </p>
    </div>
  );
}

function Oneriler({ v, listede, ekle }: { v: ListeOnerileri; listede: Set<string>; ekle: (ad: string, adet: number | null) => void }) {
  if (v.sik_alinan.length === 0) return <p className="not">{v.not}</p>;
  const sik = v.sik_alinan.filter((o) => o.durum === "sonra").slice(0, 10);
  return (
    <>
      {v.zamani_gelen.length > 0 ? (
        <>
          <h3>Alma zamanı gelenler</h3>
          <OneriListesi liste={v.zamani_gelen} listede={listede} ekle={ekle} />
          <p className="not">Hepsi yaklaşık {tl(v.tahmini_toplam)}.</p>
        </>
      ) : (
        <p className="not">Şu an alma zamanı gelen bir ürün yok.</p>
      )}
      {v.yakinda.length > 0 && (
        <>
          <h3>Bu hafta</h3>
          <OneriListesi liste={v.yakinda} listede={listede} ekle={ekle} />
        </>
      )}
      {sik.length > 0 && (
        <details>
          <summary>Sık aldıkların</summary>
          <OneriListesi liste={sik} listede={listede} ekle={ekle} />
        </details>
      )}
      <p className="not">{v.not}</p>
    </>
  );
}

function OneriListesi({ liste, listede, ekle }: { liste: ListeOnerisi[]; listede: Set<string>; ekle: (ad: string, adet: number | null) => void }) {
  return (
    <ul className="urun-listesi">
      {liste.map((o) => {
        const var_ = listede.has(anahtarAd(o.urun));
        const adet = o.her_zamanki_adet >= 1 ? Math.round(o.her_zamanki_adet) : null;
        return (
          <li key={`${o.urun}-${o.birim}`}>
            <div>
              <span className="urun-ad">{o.urun}</span>
              <span className="not">
                Genelde {Math.round(o.aralik_gun)} günde bir, son {gunAdi(o.son_alim)}. Her seferinde {o.her_zamanki_miktar_metni}, yaklaşık {tl(o.tahmini_tutar)}.
                {o.en_ucuz ? ` ${o.en_ucuz.zincir}'de ${tl(o.en_ucuz.tahmini_tutar)}.` : ""}
              </span>
            </div>
            <button type="button" className="bag" disabled={var_} onClick={() => ekle(o.urun, adet)}>
              {var_ ? "Listede" : "Ekle"}
            </button>
          </li>
        );
      })}
    </ul>
  );
}
