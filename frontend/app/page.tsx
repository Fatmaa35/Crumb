"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ApiHatasi, BaglantiYok, apiJson, oturum, type DisSeri, type Donem, type GizliZam, type KategoriSatiri, type Pano, type Tasarruf, type UrunDegisimi } from "../lib/api";
import { useCanli } from "../lib/canli";
import { useKayitli } from "../lib/kayitli";
import { ayAdi, gunAdi, tl, yuzde } from "../lib/bicim";
import BilgiBaslik from "./Bilgi";
import ButceKarti from "./Butce";
import Cubuklar from "./Cubuklar";
import DisSeriler from "./DisSeriler";
import Grafik from "./Grafik";
import { CanliRozet, Kivrim, YatayCubuklar, type CubukSatiri } from "./Gorsel";

type Kayitli = { zaman: string; veri: Pano };

const anahtar = (ad: string, donem: Donem) => `sepet.pano.${ad}.${donem}`;

export default function PanoSayfasi() {
  const [donem, setDonem] = useState<Donem>("yil");
  const [pano, setPano] = useState<Pano | null>(null);
  const [eski, setEski] = useState<string | null>(null); // çevrimdışı kopyanın zamanı
  const [hata, setHata] = useState<string | null>(null);
  const [seriler, setSeriler] = useState<DisSeri[]>([]);
  const [yukleniyor, setYukleniyor] = useState(true);
  const [sayac, setSayac] = useState(0);
  const [guncel, setGuncel] = useState<Date | null>(null);
  useCanli(useCallback(() => setSayac((x) => x + 1), []));

  useEffect(() => {
    const o = oturum();
    if (!o) return;
    let iptal = false;
    setYukleniyor(true);
    // Önce telefondaki son kopyayı göster, sonra sunucudan tazele.
    const ham = localStorage.getItem(anahtar(o.ad, donem));
    const kayitli: Kayitli | null = ham ? JSON.parse(ham) : null;
    if (kayitli && sayac === 0) setPano(kayitli.veri);
    apiJson<Pano>(`/pano?donem=${donem}`)
      .then((p) => {
        if (iptal) return;
        setPano(p);
        setEski(null);
        setHata(null);
        setGuncel(new Date());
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
  }, [donem, sayac]);

  useEffect(() => {
    apiJson<DisSeri[]>("/seriler").then(setSeriler).catch(() => {});
  }, []);

  function donemSec(d: Donem) {
    setDonem(d);
    setSayac(0);
  }

  return (
    <>
      <div className="baslik-satiri">
        <h1>Sepetin</h1>
        <div className="secici" role="group" aria-label="Dönem">
          <button type="button" aria-pressed={donem === "yil"} onClick={() => donemSec("yil")}>Son 12 ay</button>
          <button type="button" aria-pressed={donem === "tum"} onClick={() => donemSec("tum")}>Tümü</button>
        </div>
      </div>
      {!eski && <CanliRozet guncel={guncel} />}
      {eski && (
        <p className="serit cevrimdisi">Çevrimdışı: {gunAdi(eski)} tarihli pano gösteriliyor.</p>
      )}
      {hata && <p className="veri-uyarisi" role="alert">{hata}</p>}
      {!pano && yukleniyor && <p className="not">Yükleniyor…</p>}
      {pano && pano.ozet.toplam_fis_sayisi === 0 && <IlkAdimlar />}
      {pano && pano.ozet.toplam_fis_sayisi > 0 && (
        <>
          <PanoOzeti p={pano} />
          <ButceKarti />
          <TasarrufKartlari />
          <PanoIcerik p={pano} />
          <DisSeriler seriler={seriler} />
        </>
      )}
    </>
  );
}

function TasarrufKartlari() {
  const zam = useKayitli<GizliZam>("/gizli-zam").veri;
  const tas = useKayitli<Tasarruf>("/tasarruf?gun=90").veri;
  if (!zam && !tas) return null;
  return (
    <div className="kartlar">
      {zam && (
        <Link href="/tasarruf#gizli-zam" className="kart">
          <span>Gizli zam</span>
          <strong className="sayi">{zam.olaylar.length === 0 ? "Yok" : `${zam.olaylar.length} ürün`}</strong>
          {zam.olaylar.length > 0 && <span>Fazladan {tl(zam.toplam_fazladan, false)}</span>}
        </Link>
      )}
      {tas && (
        <Link href="/tasarruf#ucuz-yer" className="kart">
          <span>Daha ucuz yerden alsaydın (3 ay)</span>
          <strong className="sayi">{tl(tas.toplam_tasarruf, false)}</strong>
        </Link>
      )}
    </div>
  );
}

function IlkAdimlar() {
  return (
    <section className="ilk-adimlar">
      <p>İlk fişini ekle, sepetinin ne kadar pahalandığını burada gör.</p>
      <div className="kartlar">
        <Link href="/fis-oku" className="kart">
          <strong>Fiş okut</strong>
          <span>Fotoğrafını çek</span>
        </Link>
        <Link href="/fis-ekle" className="kart">
          <strong>Elle ekle</strong>
          <span>Ürün ve tutarı yaz</span>
        </Link>
        <Link href="/gecmis#yukle" className="kart">
          <strong>Toplu yükle</strong>
          <span>Excel şablonuyla</span>
        </Link>
      </div>
      <p className="not">Net bir sonuç için birkaç aylık fiş gerekir.</p>
    </section>
  );
}

function Ozet({ p }: { p: Pano }) {
  const d = p.donem_degisimi;
  if (d.kisisel_yuzde === null) {
    return <p className="ozet-cumle">Değişim için en az iki ayın fişi gerekiyor. Şu an yalnız {ayAdi(d.bas_ay)} var.</p>;
  }
  const sen = (
    <>
      Sepetin <strong>{yuzde(Math.abs(d.kisisel_yuzde))} {d.kisisel_yuzde >= 0 ? "pahalandı" : "ucuzladı"}</strong>
    </>
  );
  if (d.resmi_yuzde === null) return <p className="ozet-cumle">{sen}.</p>;
  const fark = d.kisisel_yuzde - d.resmi_yuzde;
  const kiyas =
    Math.abs(fark) < 1
      ? "resmî gıdayla hemen hemen aynı"
      : `resmî gıdadan ${yuzde(Math.abs(fark))} puan ${fark > 0 ? "fazla" : "az"}`;
  return (
    <p className="ozet-cumle">
      {sen}, {kiyas}.
    </p>
  );
}

function PanoOzeti({ p }: { p: Pano }) {
  const d = p.donem_degisimi;
  const kiyas: CubukSatiri[] = [];
  if (d.kisisel_yuzde !== null) {
    kiyas.push({ anahtar: "sen", ad: "Senin sepetin", deger: d.kisisel_yuzde, metin: yuzde(d.kisisel_yuzde, true), sinif: "kisisel" });
  }
  if (d.resmi_yuzde !== null) {
    kiyas.push({ anahtar: "resmi", ad: "Resmî gıda", deger: d.resmi_yuzde, metin: yuzde(d.resmi_yuzde, true), sinif: "resmi" });
  }
  const harcamalar = p.aylik_harcama.map((a) => a.harcama);
  return (
    <>
      <Ozet p={p} />
      <div className="pano-ust">
        {kiyas.length > 0 && (
          <div className="kutucuk">
            <span>Fiyat değişimi · {ayAdi(d.bas_ay, true)} → {ayAdi(d.son_ay, true)}</span>
            <YatayCubuklar satirlar={kiyas} etiket="Senin sepetin ile resmî gıda fiyatlarının değişimi" />
          </div>
        )}
        <div className="kutucuk">
          <span>Harcama</span>
          <div className="kutucuk-satir">
            <strong>{tl(p.ozet.harcama, false)}</strong>
            <Kivrim degerler={harcamalar} etiket="Aylık harcamanın gidişi" />
          </div>
          <small>{p.ozet.fis_sayisi} fiş</small>
        </div>
      </div>

      {p.uyarilar.length > 0 && (
        <ul className="veri-uyarisi" aria-label="Veri uyarıları">
          {p.uyarilar.map((u) => <li key={u}>{u}</li>)}
        </ul>
      )}
    </>
  );
}

function PanoIcerik({ p }: { p: Pano }) {
  return (
    <>
      {p.aylar.length > 0 && (
        <section>
          <BilgiBaslik baslik="Fiyatlar zamanla">
            İlk ay = 100. 110, fiyatların ilk aya göre %10 yüksek olduğu demek. Kapsama, o ay fiyatı bilinen ürünlerin
            harcamadaki payıdır; düşükse o ayın sonucu daha az güvenilir.
          </BilgiBaslik>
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
          </details>
        </section>
      )}

      <section>
        <h2>Aylık harcama</h2>
        <Cubuklar veriler={p.aylik_harcama} />
      </section>

      {p.kategoriler.length > 0 && <Kategoriler satirlar={p.kategoriler} />}

      <section>
        <BilgiBaslik baslik="En çok değişen ürünler">
          Değişim, ürünün ilk ve son alındığı ayın birim fiyatından hesaplanır. {p.urunler.toplam_urun} üründen{" "}
          {p.urunler.karsilastirilabilir_urun} tanesi en az iki ayda alınmış. Fiyatlar için satıra dokun.
        </BilgiBaslik>
        {p.urunler.karsilastirilabilir_urun === 0 ? (
          <p className="not">Bir ürünü en az iki farklı ayda alınca burada görünür.</p>
        ) : (
          <UrunDegisimleri urunler={[...p.urunler.artanlar, ...p.urunler.dusenler]} />
        )}
      </section>
    </>
  );
}

function Kategoriler({ satirlar }: { satirlar: KategoriSatiri[] }) {
  const tahminli = satirlar.some((k) => k.tahmini_urun_sayisi > 0);
  const cubuklar: CubukSatiri[] = satirlar.map((k) => ({
    anahtar: k.kategori,
    ad: (
      <span className="kategori-baslik">
        {k.kategori}
        <Kivrim degerler={k.seri.map((s) => s.endeks)} sinif={egilim(k.degisim_yuzde)} />
      </span>
    ),
    alt: k.uyari ?? undefined,
    deger: k.pay,
    metin: `%${Math.round(k.pay * 100)}`,
    ipucu: [
      tl(k.harcama, false),
      `${k.urun_sayisi} ürün`,
      k.degisim_yuzde !== null ? `fiyatı ${yuzde(k.degisim_yuzde, true)}` : null,
    ]
      .filter(Boolean)
      .join(" · "),
  }));
  return (
    <section>
      <BilgiBaslik baslik="Harcaman nereye gidiyor">
        Çubuk harcamadaki payı, yanındaki çizgi o kategorinin fiyat gidişini gösterir. Ayrıntı için satıra dokun.
        {tahminli && " Kategorisi girilmemiş ürünlerin kategorisi adından tahmin edildi."}
      </BilgiBaslik>
      <YatayCubuklar satirlar={cubuklar} etiket="Kategorilerin harcamadaki payı" />
    </section>
  );
}

function egilim(v: number | null): string {
  if (v === null || Math.abs(v) < 0.5) return "kisisel";
  return v > 0 ? "artis" : "dusus";
}

function UrunDegisimleri({ urunler }: { urunler: UrunDegisimi[] }) {
  // Artanlar ve en az artanlar listesi aynı ürünü içerebilir; bir kez göster.
  const tekil = [...new Map(urunler.map((u) => [`${u.urun}|${u.birim}`, u])).values()].sort(
    (a, b) => b.degisim_yuzde - a.degisim_yuzde,
  );
  const satirlar: CubukSatiri[] = tekil.map((u) => ({
    anahtar: `${u.urun}|${u.birim}`,
    ad: u.urun,
    deger: u.degisim_yuzde,
    metin: yuzde(u.degisim_yuzde, true),
    sinif: u.degisim_yuzde > 0 ? "artis" : u.degisim_yuzde < 0 ? "dusus" : "soluk",
    ipucu: `${tl(u.ilk_birim_fiyat)} → ${tl(u.son_birim_fiyat)} / ${u.birim} · ${ayAdi(u.ilk_ay, true)} – ${ayAdi(u.son_ay, true)}`,
  }));
  return <YatayCubuklar satirlar={satirlar} etiket="Ürün fiyatlarının değişimi" />;
}
