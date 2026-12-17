import type { DisSeri } from "../lib/api";

const yuzde = (v: number | null) => (v === null ? "–" : `%${v.toLocaleString("tr-TR")}`);

/** Raf, hal ve gönüllü fiyat serileri. Kişisel endeksten ayrı gösterilir, grafiğe karıştırılmaz.
 *  İkincil bilgi olduğu için kapalı gelir; açınca her serinin uyarıları ve tablosu görünür. */
export default function DisSeriler({ seriler }: { seriler: DisSeri[] }) {
  if (seriler.length === 0) return null;
  const uyarili = seriler.some((s) => s.uyarilar.length > 0);
  return (
    <details className="dis-seriler">
      <summary>
        Ek fiyat serileri ({seriler.length}){uyarili && <span className="not">, bazılarında az veri var</span>}
      </summary>
      <p className="not">Bunlar senin fişlerin değil; kişisel endeksine katılmaz.</p>
      {seriler.map((s) => (
        <div key={s.kaynak} className="dis-seri">
          <h3>{s.ad}</h3>
          <p className="not">
            {s.urun_sayisi} ürün, {s.gozlem_sayisi} fiyat, {s.agirlik}, {s.baz}. {s.not}
          </p>
          {s.uyarilar.length > 0 && (
            <ul className="veri-uyarisi" aria-label="Veri uyarıları">
              {s.uyarilar.map((u) => (
                <li key={u}>{u}</li>
              ))}
            </ul>
          )}
          <div className="tablo-kap">
            <table>
              <thead>
                <tr><th>Ay</th><th>Endeks</th><th>Aylık</th><th>Yıllık</th><th>Kapsama</th></tr>
              </thead>
              <tbody>
                {s.aylar.map((a) => (
                  <tr key={a.ay}>
                    <td>{a.ay}</td>
                    <td>{a.endeks.toFixed(1)}</td>
                    <td>{yuzde(a.aylik_yuzde)}</td>
                    <td>{yuzde(a.yillik_yuzde)}</td>
                    <td>{Math.round(a.kapsama * 100)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ))}
    </details>
  );
}
