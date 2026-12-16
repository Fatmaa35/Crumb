"use client";

// Başlık ve yanında küçük bir "i" düğmesi. Açıklama yalnız düğmeye basılınca görünür, böylece
// ekranda varsayılan olarak yalnız gerekli bilgi kalır.

import { useId, useState, type ReactNode } from "react";

type Ozellik = {
  baslik: ReactNode;
  seviye?: 1 | 2 | 3;
  /** Başlığın sağında durur (ör. dönem seçici). */
  sag?: ReactNode;
  /** Açıklama metni. */
  children: ReactNode;
};

export default function BilgiBaslik({ baslik, seviye = 2, sag, children }: Ozellik) {
  const [acik, setAcik] = useState(false);
  const id = useId();
  const Etiket = `h${seviye}` as "h1" | "h2" | "h3";
  const ad = typeof baslik === "string" ? baslik : "Bu bölüm";
  const baslikOgesi = (
    <Etiket>
      {baslik}
      <button
        type="button"
        className="bilgi-dugme"
        aria-expanded={acik}
        aria-controls={id}
        aria-label={`${ad} hakkında`}
        title="Nasıl hesaplanıyor?"
        onClick={() => setAcik((a) => !a)}
      >
        i
      </button>
    </Etiket>
  );
  return (
    <>
      {sag ? (
        <div className="baslik-satiri">
          {baslikOgesi}
          {sag}
        </div>
      ) : (
        baslikOgesi
      )}
      <div id={id} className="bilgi-metni" hidden={!acik}>
        {children}
      </div>
    </>
  );
}
