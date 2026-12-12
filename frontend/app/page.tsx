import Grafik from "./Grafik";
import DisSeriler from "./DisSeriler";
import { endeksGetir, serilerGetir } from "../lib/api";

export const dynamic = "force-dynamic";

const yuzde = (v: number | null) => (v === null ? "–" : `%${v.toLocaleString("tr-TR")}`);

export default async function AnaSayfa() {
  let veri;
  try {
    veri = await endeksGetir();
  } catch {
    return <p>API'ye ulaşılamadı. Arka ucun çalıştığından emin ol (README).</p>;
  }
  const { aylar, resmi_seri, resmi_ad, resmi_kaynak } = veri;
  const seriler = await serilerGetir().catch(() => []);
  if (aylar.length === 0) return <p>Henüz fiş yok. <a href="/fis-ekle">İlk fişi ekle</a> ya da örnek veriyi yükle.</p>;

  const son = aylar[aylar.length - 1];
  return (
    <>
      <h1>Sepet enflasyonum</h1>
      <div className="ozet">
        <div>Son ay ({son.ay})<strong>{yuzde(son.kisisel_aylik_yuzde)}</strong>aylık, kişisel</div>
        <div>Yıllık<strong>{yuzde(son.kisisel_yillik_yuzde)}</strong>kişisel</div>
        <div>Yıllık<strong>{yuzde(son.resmi_yillik_yuzde)}</strong>resmî gıda</div>
      </div>
      <Grafik aylar={aylar} />
      <p className="not">
        İki seri de ilk ay = 100 olacak şekilde ölçeklendi. Resmî seri:{" "}
        {resmi_ad ? `${resmi_ad} (${resmi_seri}). Kaynak: ${resmi_kaynak}.` : `${resmi_seri ?? "tanımlı değil"}.`}{" "}
        Kapsama, o ay sepet ağırlığının gerçekten fişte görülen payıdır.
      </p>
      <table>
        <thead>
          <tr><th>Ay</th><th>Kişisel</th><th>Aylık</th><th>Yıllık</th><th>Resmî</th><th>Aylık</th><th>Yıllık</th><th>Kapsama</th></tr>
        </thead>
        <tbody>
          {aylar.map((a) => (
            <tr key={a.ay}>
              <td>{a.ay}</td>
              <td>{a.kisisel_endeks.toFixed(1)}</td>
              <td>{yuzde(a.kisisel_aylik_yuzde)}</td>
              <td>{yuzde(a.kisisel_yillik_yuzde)}</td>
              <td>{a.resmi_endeks?.toFixed(1) ?? "–"}</td>
              <td>{yuzde(a.resmi_aylik_yuzde)}</td>
              <td>{yuzde(a.resmi_yillik_yuzde)}</td>
              <td>{Math.round(a.kapsama * 100)}%</td>
            </tr>
          ))}
        </tbody>
      </table>
      <DisSeriler seriler={seriler} />
    </>
  );
}
