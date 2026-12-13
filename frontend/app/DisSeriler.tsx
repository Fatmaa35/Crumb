import type { DisSeri } from "../lib/api";

const yuzde = (v: number | null) => (v === null ? "–" : `%${v.toLocaleString("tr-TR")}`);

/** Raf, hal ve gönüllü fiyat serileri. Kişisel endeksten ayrı gösterilir, grafiğe karıştırılmaz. */
export default function DisSeriler({ seriler }: { seriler: DisSeri[] }) {
  if (seriler.length === 0) return null;
  return (
    <section>
      <h2>Ek fiyat serileri</h2>
      <p className="not">
        Bunlar senin fişlerin değil. Her seri kendi kaynağından gelir, ürünleri eşit ağırlıklıdır ve
        kişisel endeksine katılmaz.
      </p>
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
      ))}
    </section>
  );
}
