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
import { Kivrim, YatayCubuklar, type CubukSatiri } from "./Gorsel";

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
      {eski && (
        <p className="serit cevrimdisi">Çevrimdışı: {gunAdi(eski)} tarihli pano gösteriliyor.</p>
      )}
      {hata && <p className="veri-uyarisi" role="alert">{hata}</p>}
      {!pano && yukleniyor && <Iskelet />}
      {pano && pano.ozet.toplam_fis_sayisi === 0 && <IlkAdimlar />}
      {pano && pano.ozet.toplam_fis_sayisi > 0 && (
        <>
          <ButceKarti />
          <PanoOzeti p={pano} />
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
  const satirlar: { yol: string; ad: string; deger: string; not?: string }[] = [];
  if (zam && zam.olaylar.length > 0) {
    satirlar.push({ yol: "/tasarruf#gizli-zam", ad: "Paketi küçülen ürünler", deger: `${zam.olaylar.length}`, not: `Fazladan ${tl(zam.toplam_fazladan, false)} ödedin` });
  }
  if (tas && tas.toplam_tasarruf > 0) {
    satirlar.push({ yol: "/tasarruf#ucuz-yer", ad: "Daha ucuz yerden alsaydın", deger: tl(tas.toplam_tasarruf, false), not: "Son 3 ay" });
  }
  if (satirlar.length === 0) return null;
  return <SatirBaglantilari satirlar={satirlar} etiket="Tasarruf fırsatları" />;
}

/** Ayarlar listesi gibi dokunulan satırlar: solda ad ve kısa not, sağda değer ve ok. */
function SatirBaglantilari({ satirlar, etiket }: { satirlar: { yol: string; ad: string; deger?: string; not?: string }[]; etiket: string }) {
  return (
    <ul className="satir-listesi" aria-label={etiket}>
      {satirlar.map((s) => (
        <li key={s.yol}>
          <Link href={s.yol}>
            <span>
              {s.ad}
              {s.not && <small>{s.not}</small>}
            </span>
            {s.deger && <strong>{s.deger}</strong>}
            <svg className="ok" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><path d="M6 3l5 5-5 5" /></svg>
          </Link>
        </li>
      ))}
    </ul>
  );
}

/** Pano gelene kadar sayfanın iskeleti; ücretsiz sunucu uyanırken uzun sürerse bunu söyler. */
function Iskelet() {
  const [uzun, setUzun] = useState(false);
  useEffect(() => {
    const z = window.setTimeout(() => setUzun(true), 5000);
    return () => window.clearTimeout(z);
  }, []);
  return (
    <div className="iskelet" role="status" aria-label="Pano yükleniyor">
      <span className="iskelet-satir kisa" />
      <span className="iskelet-satir buyuk" />
      <span className="iskelet-satir" />
      <span className="iskelet-blok" />
      {uzun && <p className="not">Sunucu uykudan uyanıyor. İlk açılış yarım dakika kadar sürebilir.</p>}
    </div>
  );
}

function IlkAdimlar() {
  return (
    <section className="ilk-adimlar">
      <p className="ilk-baslik">İlk fişinle başla</p>
      <p className="ilk-not">Birkaç aylık fiş biriktikçe sepetinin ne kadar pahalandığını burada göreceksin.</p>
      <Link href="/fis-oku" className="ana-dugme dugme-bag ilk-eylem">Fiş okut</Link>
      <SatirBaglantilari
        etiket="Başka ekleme yolları"
        satirlar={[
          { yol: "/fis-ekle", ad: "Elle ekle", not: "Ürünü ve tutarı kendin yaz" },
          { yol: "/gecmis#yukle", ad: "Toplu yükle", not: "Excel şablonuyla birden çok fiş" },
        ]}
      />
    </section>
  );
}

function PanoOzeti({ p }: { p: Pano }) {
  const d = p.donem_degisimi;
  return (
    <section className="pano-ozet" aria-label="Özet">
      {d.kisisel_yuzde === null ? (
        <p className="ozet-cumle">Fiyat değişimi için en az iki ayın fişi gerekiyor. Şu an yalnız {ayAdi(d.bas_ay)} var.</p>
      ) : (
        <>
          <p className="ozet-etiket">
            {ayAdi(d.bas_ay, true)} ile {ayAdi(d.son_ay, true)} arasında sepetin
          </p>
          <p className={`ozet-rakam ${d.kisisel_yuzde > 0 ? "artis" : d.kisisel_yuzde < 0 ? "dusus" : ""}`}>
            {yuzde(Math.abs(d.kisisel_yuzde))} {d.kisisel_yuzde >= 0 ? "pahalandı" : "ucuzladı"}
          </p>
          {d.resmi_yuzde !== null && <p className="ozet-kiyas">{resmiKiyas(d.kisisel_yuzde, d.resmi_yuzde)}</p>}
        </>
      )}
      <p className="ozet-harcama">
        Bu dönemde {p.ozet.fis_sayisi} fişte {tl(p.ozet.harcama, false)} harcadın.
      </p>
      {p.uyarilar.length > 0 && (
        <ul className="veri-uyarisi" aria-label="Veri uyarıları">
          {p.uyarilar.map((u) => <li key={u}>{u}</li>)}
        </ul>
      )}
    </section>
  );
}

function resmiKiyas(sen: number, resmi: number): string {
  const fark = sen - resmi;
  const resmiMetin = `Resmî gıda fiyatları ${yuzde(Math.abs(resmi))} ${resmi >= 0 ? "arttı" : "düştü"}`;
  if (Math.abs(fark) < 1) return `${resmiMetin}, seninkiyle hemen hemen aynı.`;
  return `${resmiMetin}. Senin sepetin ${yuzde(Math.abs(fark))} puan ${fark > 0 ? "daha fazla" : "daha az"} pahalandı.`;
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

      <section>
        <h2>Aylık harcama</h2>
        <Cubuklar veriler={p.aylik_harcama} />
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
      .join(", "),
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
    ipucu: `${ayAdi(u.ilk_ay, true)} ${tl(u.ilk_birim_fiyat)}, ${ayAdi(u.son_ay, true)} ${tl(u.son_birim_fiyat)} (${u.birim} başına)`,
  }));
  const [hepsi, setHepsi] = useState(false);
  const gosterilen = hepsi ? satirlar : satirlar.slice(0, 5);
  return (
    <>
      <YatayCubuklar satirlar={gosterilen} etiket="Ürün fiyatlarının değişimi" />
      {satirlar.length > 5 && (
        <button type="button" className="bag" onClick={() => setHepsi((h) => !h)}>
          {hepsi ? "Daha az göster" : `${satirlar.length} ürünün hepsini göster`}
        </button>
      )}
    </>
  );
}
