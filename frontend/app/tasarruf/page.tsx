"use client";

// Tasarruf: gizli zamlar (aynı fiyata küçülen paketler) ve nerede daha ucuzdu.
// İki sayfa da yalnız kişinin kendi fişlerine dayanır; dış kaynaklar ayrı gösterilir.

import { useState } from "react";
import { ApiHatasi, BaglantiYok, api, jsonGonder, type Eslesme, type GizliZam, type GizliZamOlayi, type Tasarruf } from "../../lib/api";
import { gunAdi, tl, yuzde } from "../../lib/bicim";
import { useKayitli } from "../../lib/kayitli";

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
      </div>
      {eski && <p className="serit cevrimdisi">Sunucuya ulaşılamadı. {gunAdi(eski)} tarihli kayıtlı sonuçlar gösteriliyor.</p>}

      <section id="gizli-zam">
        <h2>Gizli zamlar</h2>
        <p className="not">Fiyatı aynı kalıp paketi küçülen ya da fiyatı paketten az artan ürünler. Karşılaştırma birim fiyatla (TL/kg, TL/L, TL/adet) yapılır.</p>
        {zam.hata && <p className="veri-uyarisi" role="alert">{zam.hata}</p>}
        {!zam.veri && zam.yukleniyor && <p className="not">Yükleniyor…</p>}
        {zam.veri && <GizliZamlar v={zam.veri} />}
      </section>

      <section id="ucuz-yer">
        <div className="baslik-satiri">
          <h2>Nerede daha ucuzdu</h2>
          <div className="secici" role="group" aria-label="Dönem">
            {DONEMLER.map((d) => (
              <button key={d.gun} type="button" aria-pressed={gun === d.gun} onClick={() => setGun(d.gun)}>
                {d.ad}
              </button>
            ))}
          </div>
        </div>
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
      <p className="not">
        {v.incelenen_urun} ürün incelendi, paketi küçülüp birim fiyatı artan ürün bulunmadı. {v.not}
      </p>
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
          <small>yeni boyla yaptığın alımlarda</small>
        </div>
      </div>
      <ul className="olaylar">
        {v.olaylar.map((o) => <Olay key={`${o.urun}-${o.ilk_yeni_tarih}`} o={o} />)}
      </ul>
      <p className="not">{v.not}</p>
    </>
  );
}

function Olay({ o }: { o: GizliZamOlayi }) {
  return (
    <li className="olay">
      <div className="olay-ust">
        <span className="urun-ad">{o.urun}</span>
        <span className={`etiket ${o.tur === "gizli" ? "uyari-etiket" : ""}`}>{o.tur === "gizli" ? "Gizli zam" : "Kısmen gizli"}</span>
      </div>
      <p>
        {o.eski_miktar_metni} → {o.yeni_miktar_metni} ({yuzde(-o.kuculme_yuzde, true)}), paket fiyatı {tl(o.eski_paket_fiyati)} → {tl(o.yeni_paket_fiyati)}.
        Birim fiyat {yuzde(o.birim_fiyat_degisim_yuzde, true)} arttı.
      </p>
      <p className="not">
        {o.aciklama} Son eski boy {gunAdi(o.son_eski_tarih)}, ilk yeni boy {gunAdi(o.ilk_yeni_tarih)}
        {o.zincirler.length > 0 ? ` (${o.zincirler.join(", ")})` : ""}.
        {o.fazladan_odenen > 0 ? ` Fazladan: ${tl(o.fazladan_odenen)}.` : ""}
        {o.guven === "dusuk" ? " Az alım var, sonuç kesin değil." : ""}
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
          <small>başka zincirde daha ucuza aldığın ürünler</small>
        </div>
        <div className="kutucuk">
          <span>Raf fiyatlarına göre</span>
          <strong>{tl(d.toplam_tasarruf, false)}</strong>
          <small>{d.raf.length} ürün karşılaştırıldı</small>
        </div>
      </div>
      <p className="not">
        {gunAdi(t.donem.bas)} – {gunAdi(t.donem.son)}. Tutarlar, aynı miktarı daha ucuz yerden alsaydın ödeyeceğin farktır.
      </p>
      {t.uyarilar.length > 0 && (
        <ul className="veri-uyarisi">
          {t.uyarilar.map((u) => <li key={u}>{u}</li>)}
        </ul>
      )}

      <h3>Kendi marketlerin</h3>
      {k.urunler.length === 0 ? (
        <p className="not">Bu dönemde aynı ürünü iki farklı zincirden almadın ya da fark %2'nin altında kaldı.</p>
      ) : (
        <>
          <ol className="urun-listesi">
            {k.urunler.map((u) => (
              <li key={`${u.urun}-${u.birim}`}>
                <div>
                  <span className="urun-ad">{u.urun}</span>
                  <span className="not">
                    En ucuz: {u.en_ucuz_zincir}. {u.alim_sayisi} alımın {u.pahali_alim_sayisi} tanesi daha pahalı yerden.{" "}
                    {u.son_fiyatlar.map((f) => `${f.zincir} ${tl(f.birim_fiyat)}/${u.birim}`).join(" · ")}
                  </span>
                </div>
                <strong>{tl(u.olasi_tasarruf)}</strong>
              </li>
            ))}
          </ol>
          {k.zincirler.length > 1 && (
            <div className="tablo-kap">
              <table>
                <thead>
                  <tr><th>Zincir</th><th>Alım</th><th>Daha pahalı</th><th>Fark</th></tr>
                </thead>
                <tbody>
                  {k.zincirler.map((z) => (
                    <tr key={z.zincir}>
                      <td>{z.zincir}</td>
                      <td>{z.alim}</td>
                      <td>{z.pahali_alim}</td>
                      <td>{tl(z.tasarruf)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}

      <h3>Raf fiyatları</h3>
      {d.raf.length === 0 ? (
        <p className="not">Aldığın ürünlerle eşleşen, alım tarihine yakın bir raf fiyatı yok. Raf fiyatları izlenen ürünler için <code>sepet sok-cek</code> ve <code>sepet op-cek</code> ile toplanır.</p>
      ) : (
        <ol className="urun-listesi">
          {d.raf.map((r) => (
            <li key={`${r.urun}-${r.dis_ad}`}>
              <div>
                <span className="urun-ad">{r.urun}</span>
                <span className="not">
                  {r.kaynak}: {r.dis_ad}. Sen {tl(r.son_alim.birim_fiyat)}/{r.birim} ({gunAdi(r.son_alim.tarih)}), raf {tl(r.son_dis.birim_fiyat)}/{r.birim} ({gunAdi(r.son_dis.tarih)}).
                  {r.elle ? " Eşleşmeyi sen seçtin." : ""}
                </span>
              </div>
              <strong>{r.tasarruf > 0 ? tl(r.tasarruf) : "Fark yok"}</strong>
            </li>
          ))}
        </ol>
      )}

      {d.hal.length > 0 && (
        <>
          <h3>Hal fiyatına göre</h3>
          <p className="not">Hal fiyatı toptan fiyattır, markette o fiyata alınamaz. Bu yüzden tasarrufa katılmaz; yalnız ödediğin fiyatın kaç katı olduğunu gösterir.</p>
          <ol className="urun-listesi">
            {d.hal.map((h) => (
              <li key={`${h.urun}-${h.dis_ad}`}>
                <div>
                  <span className="urun-ad">{h.urun}</span>
                  <span className="not">
                    {h.kaynak}: {h.dis_ad}. Sen {tl(h.son_alim.birim_fiyat)}/{h.birim}, hal {tl(h.son_hal.birim_fiyat)}/{h.birim}.
                  </span>
                </div>
                <strong>{h.kat.toLocaleString("tr-TR", { maximumFractionDigits: 1 })} kat</strong>
              </li>
            ))}
          </ol>
        </>
      )}

      {d.eslesmeler.length > 0 && <Eslesmeler liste={d.eslesmeler} yenile={yenile} />}
      <p className="not">{t.not}</p>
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
      <p className="not">
        Fişteki ürünlerin raf ve hal listesindeki hangi ürünle karşılaştırıldığı. Yanlış bir eşleşmeyi kapatırsan o ürün artık karşılaştırılmaz.
      </p>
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
