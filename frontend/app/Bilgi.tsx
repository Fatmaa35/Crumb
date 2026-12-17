"use client";

// Başlık ve sağında sessiz bir "Nasıl hesaplanır?" bağlantısı. Açıklama yalnız istenince açılır,
// böylece ekranda varsayılan olarak yalnız gerekli bilgi kalır.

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
  const dugme = (
    <button
      type="button"
      className="bilgi-dugme"
      aria-expanded={acik}
      aria-controls={id}
      aria-label={`${ad}: nasıl hesaplanır`}
      onClick={() => setAcik((a) => !a)}
    >
      {acik ? "Kapat" : "Nasıl hesaplanır?"}
    </button>
  );
  return (
    <>
      <div className="baslik-satiri">
        <Etiket>{baslik}</Etiket>
        <div className="baslik-sag">
          {sag}
          {dugme}
        </div>
      </div>
      <div id={id} className="bilgi-metni" hidden={!acik}>
        {children}
      </div>
    </>
  );
}
