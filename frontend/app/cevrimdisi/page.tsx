import Link from "next/link";

export const metadata = { title: "Çevrimdışı" };

// Service worker, önbellekte olmayan bir sayfa açılınca bağlantı yoksa bunu gösterir.
export default function Cevrimdisi() {
  return (
    <section>
      <h1>Bağlantı yok</h1>
      <p>Bu sayfa henüz telefona kaydedilmedi. Bağlantı yokken de şunları kullanabilirsin:</p>
      <ul>
        <li>
          <Link href="/fis-oku">Fiş okut</Link>: fotoğraf telefonda bekler, bağlantı gelince okunur.
        </li>
        <li>
          <Link href="/fis-ekle">Fiş ekle</Link>: elle girdiğin fiş telefonda bekler.
        </li>
        <li>
          <Link href="/">Pano</Link>: en son açtığın hâliyle görünür.
        </li>
      </ul>
    </section>
  );
}
