"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiHatasi, BaglantiYok, apiJson, oturum, type DisSeri, type Donem, type GizliZam, type KategoriSatiri, type Pano, type Tasarruf, type UrunDegisimi } from "../lib/api";
import { useKayitli } from "../lib/kayitli";
import { ayAdi, gunAdi, tl, yuzde } from "../lib/bicim";
import ButceKarti from "./Butce";
import Cubuklar from "./Cubuklar";
import DisSeriler from "./DisSeriler";
import Grafik from "./Grafik";

type Kayitli = { zaman: string; veri: Pano };

const anahtar = (ad: string, donem: Donem) => `sepet.pano.${ad}.${donem}`;

export default function PanoSayfasi() {
  const [donem, setDonem] = useState<Donem>("yil");
  const [pano, setPano] = useState<Pano | null>(null);
  const [eski, setEski] = useState<string | null>(null); // çevrimdışı kopyanın zamanı
  const [hata, setHata] = useState<string | null>(null);
  const [seriler, setSeriler] = useState<DisSeri[]>([]);
  const [yukleniyor, setYukleniyor] = useState(true);

  useEffect(() => {
    const o = oturum();
    if (!o) return;
    let iptal = false;
    setYukleniyor(true);
    setHata(null);
    // Önce telefondaki son kopyayı göster, sonra sunucudan tazele.
    const ham = localStorage.getItem(anahtar(o.ad, donem));
    const kayitli: Kayitli | null = ham ? JSON.parse(ham) : null;
    if (kayitli) setPano(kayitli.veri);
    apiJson<Pano>(`/pano?donem=${donem}`)
      .then((p) => {
        if (iptal) return;
        setPano(p);
        setEski(null);
        localStorage.setItem(anahtar(o.ad, donem), JSON.stringify({ zaman: new Date().toISOString(), veri: p }));
      })
      .catch((h) => {
        if (iptal) return;
        if (h instanceof BaglantiYok && kayitli) setEski(kayitli.zaman);
        else if (h instanceof BaglantiYok) setHata("Sunucuya ulaşılamadı ve telefonda kayıtlı bir pano yok.");
        else setHata(h instanceof ApiHatasi ? h.message : String(h));
      })
      .finally(() => !iptal && setYukleniyor(false));
    return () => {
      iptal = true;
    };
  }, [donem]);

  useEffect(() => {
    apiJson<DisSeri[]>("/seriler").then(setSeriler).catch(() => {});
  }, []);

  return (
    <>
      <div className="baslik-satiri">
        <h1>Sepetin</h1>
        <div className="secici" role="group" aria-label="Dönem">
          <button type="button" aria-pressed={donem === "yil"} onClick={() => setDonem("yil")}>Son 12 ay</button>
          <button type="button" aria-pressed={donem === "tum"} onClick={() => setDonem("tum")}>Tümü</button>
        </div>
      </div>
      {eski && (
        <p className="serit cevrimdisi">Sunucuya ulaşılamadı. {gunAdi(eski)} tarihli kayıtlı pano gösteriliyor.</p>
      )}
      {hata && <p className="veri-uyarisi" role="alert">{hata}</p>}
      {!pano && yukleniyor && <p className="not">Yükleniyor…</p>}
      {pano && pano.ozet.toplam_fis_sayisi === 0 && <IlkAdimlar />}
      {pano && pano.ozet.toplam_fis_sayisi > 0 && <ButceKarti />}
      {pano && pano.ozet.toplam_fis_sayisi > 0 && <TasarrufKartlari />}
      {pano && pano.ozet.toplam_fis_sayisi > 0 && <PanoIcerik p={pano} />}
      {pano && pano.ozet.toplam_fis_sayisi > 0 && <DisSeriler seriler={seriler} />}
    </>
  );
}

function TasarrufKartlari() {
  const zam = useKayitli<GizliZam>("/gizli-zam").veri;
  const tas = useKayitli<Tasarruf>("/tasarruf?gun=90").veri;
  if (!zam && !tas) return null;
  return (
    <section className="ilk-adimlar">
      <div className="kartlar">
        {zam && (
          <Link href="/tasarruf#gizli-zam" className="kart">
            <span>Gizli zam</span>
            <strong className="sayi">{zam.olaylar.length === 0 ? "Bulunmadı" : `${zam.olaylar.length} üründe paket küçüldü`}</strong>
            <span>{zam.olaylar.length === 0 ? `${zam.incelenen_urun} ürün incelendi.` : `Yeni boylarla fazladan ${tl(zam.toplam_fazladan, false)} ödedin.`}</span>
          </Link>
        )}
        {tas && (
          <Link href="/tasarruf#ucuz-yer" className="kart">
            <span>Son 3 ayda daha ucuz yer</span>
            <strong className="sayi">{tl(tas.toplam_tasarruf, false)}</strong>
            <span>Aynı ürünleri en ucuz gördüğün yerden alsaydın kalacak fark.</span>
          </Link>
        )}
        <Link href="/liste" className="kart">
          <span>Alışveriş listesi</span>
          <strong className="sayi">Listeye geç</strong>
          <span>Alma zamanı gelenler ve tahmini tutar.</span>
        </Link>
      </div>
    </section>
  );
}

function IlkAdimlar() {
  return (
    <section className="ilk-adimlar">
      <p>Henüz fişin yok. Pano, girdiğin fişlerden senin sepetinin ne kadar pahalandığını hesaplar.</p>
      <div className="kartlar">
        <Link href="/fis-oku" className="kart">
          <strong>Fiş okut</strong>
          <span>Telefonla fişin fotoğrafını çek, satırları kontrol et, kaydet.</span>
        </Link>
        <Link href="/fis-ekle" className="kart">
          <strong>Elle ekle</strong>
          <span>Fiş yanında değilse ürün ve tutarı yaz.</span>
        </Link>
        <Link href="/gecmis#yukle" className="kart">
          <strong>Toplu yükle</strong>
          <span>Excel'de doldurduğun fiş şablonunu (CSV) yükle.</span>
        </Link>
      </div>
      <p className="not">Anlamlı bir sonuç için en az 3 ay, ayda birkaç fiş gerekir.</p>
    </section>
  );
}

function Ozet({ p }: { p: Pano }) {
  const d = p.donem_degisimi;
  if (d.kisisel_yuzde === null) {
    return <p className="ozet-cumle">Değişimi görmek için en az iki ayın fişi gerekiyor. Şu an {ayAdi(d.bas_ay)} var.</p>;
  }
  const sen = `${ayAdi(d.bas_ay)} ile ${ayAdi(d.son_ay)} arasında senin sepetin ${yuzde(Math.abs(d.kisisel_yuzde))} ${d.kisisel_yuzde >= 0 ? "pahalandı" : "ucuzladı"}`;
  if (d.resmi_yuzde === null) return <p className="ozet-cumle">{sen}. Aynı dönem için resmî gıda verisi yok.</p>;
  const fark = d.kisisel_yuzde - d.resmi_yuzde;
  const kiyas =
    Math.abs(fark) < 1
      ? "resmî gıda enflasyonuyla hemen hemen aynı"
      : fark > 0
        ? `resmî gıda enflasyonundan ${yuzde(Math.abs(fark))} puan fazla`
        : `resmî gıda enflasyonundan ${yuzde(Math.abs(fark))} puan az`;
  return (
    <p className="ozet-cumle">
      {sen}; bu, {kiyas} (resmî: {yuzde(d.resmi_yuzde)}).
    </p>
  );
}

function PanoIcerik({ p }: { p: Pano }) {
  const d = p.donem_degisimi;
  return (
    <>
      <Ozet p={p} />
      <div className="kutucuklar">
        <div className="kutucuk">
          <span>Senin sepetin</span>
          <strong>{yuzde(d.kisisel_yuzde, true)}</strong>
          <small>{ayAdi(d.bas_ay, true)} → {ayAdi(d.son_ay, true)}</small>
        </div>
        <div className="kutucuk">
          <span>Resmî gıda</span>
          <strong>{yuzde(d.resmi_yuzde, true)}</strong>
          <small>{p.resmi_ad ?? "veri yok"}</small>
        </div>
        <div className="kutucuk">
          <span>Harcama</span>
          <strong>{tl(p.ozet.harcama, false)}</strong>
          <small>{p.ozet.fis_sayisi} fiş, {p.ozet.urun_sayisi} ürün</small>
        </div>
      </div>

      {p.uyarilar.length > 0 && (
        <ul className="veri-uyarisi" aria-label="Veri uyarıları">
          {p.uyarilar.map((u) => <li key={u}>{u}</li>)}
        </ul>
      )}

      {p.aylar.length > 0 && (
        <section>
          <h2>Fiyatlar zamanla</h2>
          <Grafik aylar={p.aylar} resmiAd={p.resmi_ad} />
          <details>
            <summary>Ay ay tablo</summary>
            <div className="tablo-kap">
              <table>
                <thead>
                  <tr><th>Ay</th><th>Sen</th><th>Aylık</th><th>Yıllık</th><th>Resmî</th><th>Aylık</th><th>Yıllık</th><th>Kapsama</th></tr>
                </thead>
                <tbody>
                  {p.aylar.map((a) => (
                    <tr key={a.ay}>
                      <td>{ayAdi(a.ay, true)}</td>
                      <td>{a.kisisel_endeks.toFixed(1)}</td>
                      <td>{yuzde(a.kisisel_aylik_yuzde)}</td>
                      <td>{yuzde(a.kisisel_yillik_yuzde)}</td>
                      <td>{a.resmi_endeks?.toFixed(1) ?? "–"}</td>
                      <td>{yuzde(a.resmi_aylik_yuzde)}</td>
                      <td>{yuzde(a.resmi_yillik_yuzde)}</td>
                      <td>%{Math.round(a.kapsama * 100)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="not">Kapsama: o ay fiyatı bilinen ürünlerin harcamadaki payı. Düşükse o ayın sonucu daha az güvenilir.</p>
          </details>
        </section>
      )}

      <section>
        <h2>Aylık harcama</h2>
        <Cubuklar veriler={p.aylik_harcama} />
      </section>

      {p.kategoriler.length > 0 && <Kategoriler satirlar={p.kategoriler} />}

      <section>
        <h2>En çok değişen ürünler</h2>
        {p.urunler.karsilastirilabilir_urun === 0 ? (
          <p className="not">Bir ürünün değişimi için o ürünü en az iki farklı ayda almış olman gerekiyor.</p>
        ) : (
          <>
            <p className="not">
              {p.urunler.toplam_urun} üründen {p.urunler.karsilastirilabilir_urun} tanesi en az iki ayda alınmış. Değişim, ilk ve son
              alındığı ayın birim fiyatından.
            </p>
            <div className="iki-sutun">
              <UrunListesi baslik="En çok pahalananlar" urunler={p.urunler.artanlar} />
              <UrunListesi baslik="Ucuzlayanlar ya da en az artanlar" urunler={p.urunler.dusenler} />
            </div>
          </>
        )}
      </section>
    </>
  );
}

function Kategoriler({ satirlar }: { satirlar: KategoriSatiri[] }) {
  const tahminli = satirlar.some((k) => k.tahmini_urun_sayisi > 0);
  const enCokPay = Math.max(...satirlar.map((k) => k.pay), 0.0001);
  return (
    <section>
      <h2>Harcaman nereye gidiyor</h2>
      <ul className="kategoriler">
        {satirlar.map((k) => (
          <li key={k.kategori}>
            <div className="kategori-ust">
              <span className="kategori-ad">{k.kategori}</span>
              <span className="kategori-tutar">{tl(k.harcama, false)} · %{Math.round(k.pay * 100)}</span>
            </div>
            <div className="pay-cubugu" aria-hidden="true">
              <span style={{ width: `${(k.pay / enCokPay) * 100}%` }} />
            </div>
            <div className="kategori-alt not">
              {k.degisim_yuzde === null ? (k.uyari ?? "Değişim yok.") : <>Dönemde {yuzde(k.degisim_yuzde, true)}{k.uyari ? `. ${k.uyari}` : ""}</>}
              {" · "}{k.urun_sayisi} ürün
            </div>
          </li>
        ))}
      </ul>
      {tahminli && (
        <p className="not">
          Kategorisi girilmemiş ürünler adından tahmin edildi. Fiş şablonunda kategori sütununu doldurursan tahmin yerine o kullanılır.
        </p>
      )}
    </section>
  );
}

function UrunListesi({ baslik, urunler }: { baslik: string; urunler: UrunDegisimi[] }) {
  return (
    <div>
      <h3>{baslik}</h3>
      {urunler.length === 0 ? (
        <p className="not">Yok.</p>
      ) : (
        <ol className="urun-listesi">
          {urunler.map((u) => (
            <li key={u.urun}>
              <div>
                <span className="urun-ad">{u.urun}</span>
                <span className="not">
                  {tl(u.ilk_birim_fiyat)} → {tl(u.son_birim_fiyat)} / {u.birim} · {ayAdi(u.ilk_ay, true)}–{ayAdi(u.son_ay, true)}
                </span>
              </div>
              <strong className={u.degisim_yuzde > 0 ? "artis" : "dusus"}>{yuzde(u.degisim_yuzde, true)}</strong>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
