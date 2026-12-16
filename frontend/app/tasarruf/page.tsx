"use client";

// Tasarruf: gizli zamlar (aynı fiyata küçülen paketler) ve nerede daha ucuzdu.
// İki sayfa da yalnız kişinin kendi fişlerine dayanır; dış kaynaklar ayrı gösterilir.

import { useState } from "react";
import { ApiHatasi, BaglantiYok, api, jsonGonder, type Eslesme, type GizliZam, type GizliZamOlayi, type Tasarruf } from "../../lib/api";
import { gunAdi, tl, yuzde } from "../../lib/bicim";
import { useKayitli } from "../../lib/kayitli";
import BilgiBaslik from "../Bilgi";
import { CanliRozet, YatayCubuklar } from "../Gorsel";

const DONEMLER = [
  { gun: 30, ad: "30 gün" },
  { gun: 90, ad: "3 ay" },
  { gun: 365, ad: "1 yıl" },
];

export default function TasarrufSayfasi() {
  const [gun, setGun] = useState(90);
  const zam = useKayitli<GizliZam>("/gizli-zam");
  const tas = useKayitli<Tasarruf>(`/tasarruf?gun=${gun}`);
  const eski = zam.eski ?? tas.eski;

  return (
    <>
      <div className="baslik-satiri">
        <h1>Tasarruf</h1>
        {!eski && <CanliRozet guncel={tas.guncel ?? zam.guncel} />}
      </div>
      {eski && <p className="serit cevrimdisi">Çevrimdışı: {gunAdi(eski)} tarihli sonuçlar gösteriliyor.</p>}

      <section id="gizli-zam">
        <BilgiBaslik baslik="Gizli zamlar">
          Fiyatı aynı kalıp paketi küçülen ya da fiyatı paketten az artan ürünler. Karşılaştırma birim fiyatla (TL/kg, TL/L,
          TL/adet) yapılır. {zam.veri?.not}
        </BilgiBaslik>
        {zam.hata && <p className="veri-uyarisi" role="alert">{zam.hata}</p>}
        {!zam.veri && zam.yukleniyor && <p className="not">Yükleniyor…</p>}
        {zam.veri && <GizliZamlar v={zam.veri} />}
      </section>

      <section id="ucuz-yer">
        <BilgiBaslik
          baslik="Nerede daha ucuzdu"
          sag={
            <div className="secici" role="group" aria-label="Dönem">
              {DONEMLER.map((d) => (
                <button key={d.gun} type="button" aria-pressed={gun === d.gun} onClick={() => setGun(d.gun)}>
                  {d.ad}
                </button>
              ))}
            </div>
          }
        >
          {tas.veri?.not}
        </BilgiBaslik>
        {tas.hata && <p className="veri-uyarisi" role="alert">{tas.hata}</p>}
        {!tas.veri && tas.yukleniyor && <p className="not">Yükleniyor…</p>}
        {tas.veri && <UcuzYer t={tas.veri} yenile={tas.yenile} />}
      </section>
    </>
  );
}

function GizliZamlar({ v }: { v: GizliZam }) {
  if (v.olaylar.length === 0) {
    return (
      <p className="not">{v.incelenen_urun} ürün incelendi, gizli zam bulunmadı.</p>
    );
  }
  return (
    <>
      <div className="kutucuklar">
        <div className="kutucuk">
          <span>Küçülen paket</span>
          <strong>{v.olaylar.length}</strong>
          <small>{v.incelenen_urun} ürün incelendi</small>
        </div>
        <div className="kutucuk">
          <span>Küçülme yüzünden fazladan</span>
          <strong>{tl(v.toplam_fazladan, false)}</strong>
          <small>yeni boyla alımlarda</small>
        </div>
      </div>
      <ul className="olaylar">
        {v.olaylar.map((o) => <Olay key={`${o.urun}-${o.ilk_yeni_tarih}`} o={o} />)}
      </ul>
    </>
  );
}

function Olay({ o }: { o: GizliZamOlayi }) {
  const yeni = Math.max(100 - o.kuculme_yuzde, 2);
  return (
    <li className="olay" title={`${tl(o.eski_paket_fiyati)} → ${tl(o.yeni_paket_fiyati)} · ${gunAdi(o.ilk_yeni_tarih)}${o.zincirler.length > 0 ? ` · ${o.zincirler.join(", ")}` : ""}`}>
      <div className="olay-ust">
        <span className="urun-ad">{o.urun}</span>
        <span className={`etiket ${o.tur === "gizli" ? "uyari-etiket" : ""}`}>{o.tur === "gizli" ? "Gizli zam" : "Kısmen gizli"}</span>
      </div>
      <div className="paket-kiyas" role="img" aria-label={`Paket ${o.eski_miktar_metni} iken ${o.yeni_miktar_metni} oldu`}>
        <span>{o.eski_miktar_metni}</span>
        <span className="paket-iz"><i className="eski" style={{ width: "100%" }} /></span>
        <span>{o.yeni_miktar_metni}</span>
        <span className="paket-iz"><i className="yeni" style={{ width: `${yeni}%` }} /></span>
      </div>
      <p>
        Birim fiyat <strong>{yuzde(o.birim_fiyat_degisim_yuzde, true)}</strong>
        {o.fazladan_odenen > 0 && <> · fazladan <strong>{tl(o.fazladan_odenen, false)}</strong></>}
        {o.guven === "dusuk" && <span className="not"> · az alım, kesin değil</span>}
      </p>
    </li>
  );
}

function UcuzYer({ t, yenile }: { t: Tasarruf; yenile: () => void }) {
  const k = t.kendi_magazalar;
  const d = t.dis_kaynaklar;
  return (
    <>
      <div className="kutucuklar">
        <div className="kutucuk">
          <span>Kendi marketlerinde</span>
          <strong>{tl(k.toplam_tasarruf, false)}</strong>
          <small>{k.urunler.length} ürün daha ucuzdu</small>
        </div>
        <div className="kutucuk">
          <span>Raf fiyatlarına göre</span>
          <strong>{tl(d.toplam_tasarruf, false)}</strong>
          <small>{d.raf.length} ürün karşılaştırıldı</small>
        </div>
      </div>
      <p className="not">
        {gunAdi(t.donem.bas)} – {gunAdi(t.donem.son)}
      </p>
      {t.uyarilar.length > 0 && (
        <ul className="veri-uyarisi">
          {t.uyarilar.map((u) => <li key={u}>{u}</li>)}
        </ul>
      )}

      <h3>Kendi marketlerin</h3>
      {k.urunler.length === 0 ? (
        <p className="not">Aynı ürünü iki farklı zincirden almadın ya da fark çok küçük.</p>
      ) : (
        <>
          <YatayCubuklar
            etiket="Ürün başına olası tasarruf"
            satirlar={k.urunler.map((u) => ({
              anahtar: `${u.urun}-${u.birim}`,
              ad: u.urun,
              alt: `En ucuz ${u.en_ucuz_zincir}`,
              deger: u.olasi_tasarruf,
              metin: tl(u.olasi_tasarruf, false),
              ipucu: u.son_fiyatlar.map((f) => `${f.zincir} ${tl(f.birim_fiyat)}/${u.birim}`).join(" · "),
            }))}
          />
          {k.zincirler.length > 1 && (
            <>
              <h3>Zincirlere göre fark</h3>
              <YatayCubuklar
                etiket="Zincirlere göre daha pahalıya ödenen tutar"
                satirlar={k.zincirler.map((z) => ({
                  anahtar: z.zincir,
                  ad: z.zincir,
                  alt: `${z.alim} alımın ${z.pahali_alim} tanesi daha pahalı`,
                  deger: z.tasarruf,
                  metin: tl(z.tasarruf, false),
                  sinif: z.tasarruf > 0 ? "artis" : "soluk",
                }))}
              />
            </>
          )}
        </>
      )}

      <h3>Raf fiyatları</h3>
      {d.raf.length === 0 ? (
        <p className="not">Aldığın ürünlerle eşleşen güncel raf fiyatı yok.</p>
      ) : (
        <YatayCubuklar
          etiket="Raf fiyatına göre olası tasarruf"
          satirlar={d.raf.map((r) => ({
            anahtar: `${r.urun}-${r.dis_ad}`,
            ad: r.urun,
            deger: r.tasarruf,
            metin: r.tasarruf > 0 ? tl(r.tasarruf, false) : "Fark yok",
            sinif: r.tasarruf > 0 ? "kisisel" : "soluk",
            ipucu: `Sen ${tl(r.son_alim.birim_fiyat)}/${r.birim} · ${r.kaynak} rafı ${tl(r.son_dis.birim_fiyat)}/${r.birim}`,
          }))}
        />
      )}

      {d.hal.length > 0 && (
        <>
          <BilgiBaslik baslik="Hal fiyatına göre" seviye={3}>
            Hal fiyatı toptan fiyattır, markette o fiyata alınamaz. Bu yüzden tasarrufa katılmaz; yalnız ödediğin fiyatın kaç
            katı olduğunu gösterir.
          </BilgiBaslik>
          <YatayCubuklar
            etiket="Ödediğin fiyat hal fiyatının kaç katı"
            satirlar={d.hal.map((h) => ({
              anahtar: `${h.urun}-${h.dis_ad}`,
              ad: h.urun,
              deger: h.kat,
              metin: `${h.kat.toLocaleString("tr-TR", { maximumFractionDigits: 1 })} kat`,
              sinif: "soluk",
              ipucu: `Sen ${tl(h.son_alim.birim_fiyat)}/${h.birim} · hal ${tl(h.son_hal.birim_fiyat)}/${h.birim}`,
            }))}
          />
        </>
      )}

      {d.eslesmeler.length > 0 && <Eslesmeler liste={d.eslesmeler} yenile={yenile} />}
    </>
  );
}

function Eslesmeler({ liste, yenile }: { liste: Eslesme[]; yenile: () => void }) {
  const [mesaj, setMesaj] = useState<string | null>(null);
  const [mesgul, setMesgul] = useState<number | null>(null);

  async function degistir(e: Eslesme, islem: "kapat" | "geri") {
    setMesgul(e.urun_id);
    setMesaj(null);
    try {
      if (islem === "kapat") await api("/eslesmeler", jsonGonder("PUT", { urun_id: e.urun_id, izlenen_id: null }));
      else await api(`/eslesmeler/${e.urun_id}`, { method: "DELETE" });
      yenile();
    } catch (h) {
      setMesaj(h instanceof BaglantiYok ? "Sunucuya ulaşılamadı, eşleşme değişmedi." : h instanceof ApiHatasi ? h.message : String(h));
    } finally {
      setMesgul(null);
    }
  }

  return (
    <details className="eslesmeler">
      <summary>Ürün eşleşmeleri ({liste.length})</summary>
      <p className="not">Yanlış bir eşleşmeyi kapatırsan o ürün artık karşılaştırılmaz.</p>
      {mesaj && <p className="veri-uyarisi" role="alert">{mesaj}</p>}
      <ul className="urun-listesi">
        {liste.map((e) => (
          <li key={`${e.urun_id}-${e.izlenen_id ?? "yok"}`}>
            <div>
              <span className="urun-ad">{e.urun}</span>
              <span className="not">
                {e.izlenen_id === null ? "Karşılaştırma kapalı." : `${e.kaynak}: ${e.dis_ad}`}
                {e.puan !== null && !e.elle ? ` · benzerlik %${Math.round(e.puan * 100)}` : ""}
              </span>
            </div>
            {e.elle ? (
              <button type="button" className="bag" disabled={mesgul === e.urun_id} onClick={() => degistir(e, "geri")}>
                Otomatiğe dön
              </button>
            ) : (
              <button type="button" className="bag" disabled={mesgul === e.urun_id} onClick={() => degistir(e, "kapat")}>
                Yanlış eşleşme
              </button>
            )}
          </li>
        ))}
      </ul>
    </details>
  );
}
