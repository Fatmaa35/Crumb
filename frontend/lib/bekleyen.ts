// Sunucuya ulaşılamadığında telefonda bekleyen işler (IndexedDB).
//
// Arka uç evdeki bilgisayarda çalışır; markette telefon o bilgisayara ulaşamaz. Bu yüzden:
// - elle girilen ya da onaylanan fişler "fisler" deposunda bekler, bağlantı gelince gönderilir;
// - çekilen fiş fotoğrafları "fotograflar" deposunda bekler, bağlantı gelince okutulur.
// Her kayıt kimin hesabıyla girildiğini tutar; başka biri giriş yaparsa onun adına gönderilmez.

import { ApiHatasi, BaglantiYok, api, jsonGonder, oturum, type FisGirdi } from "./api";

const VT = "sepet-takip";
const SURUM = 1;

export type BekleyenFis = { id?: number; ad: string; fis: FisGirdi; eklenme: string; hata?: string };
export type BekleyenFoto = { id?: number; ad: string; foto: Blob; eklenme: string };

type Depo = "fisler" | "fotograflar";

function ac(): Promise<IDBDatabase> {
  return new Promise((coz, reddet) => {
    const istek = indexedDB.open(VT, SURUM);
    istek.onupgradeneeded = () => {
      for (const ad of ["fisler", "fotograflar"]) {
        if (!istek.result.objectStoreNames.contains(ad)) istek.result.createObjectStore(ad, { keyPath: "id", autoIncrement: true });
      }
    };
    istek.onsuccess = () => coz(istek.result);
    istek.onerror = () => reddet(istek.error);
  });
}

async function islem<T>(depo: Depo, kip: IDBTransactionMode, is: (d: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const vt = await ac();
  return new Promise((coz, reddet) => {
    const t = vt.transaction(depo, kip);
    const istek = is(t.objectStore(depo));
    t.oncomplete = () => {
      vt.close();
      coz(istek.result);
    };
    t.onerror = () => reddet(t.error);
  });
}

function bildir() {
  window.dispatchEvent(new Event("sepet-bekleyen"));
}

async function liste<T extends { ad: string }>(depo: Depo): Promise<T[]> {
  const o = oturum();
  if (!o || typeof indexedDB === "undefined") return [];
  const hepsi = (await islem(depo, "readonly", (d) => d.getAll())) as T[];
  return hepsi.filter((x) => x.ad === o.ad);
}

export const bekleyenFisler = () => liste<BekleyenFis>("fisler");
export const bekleyenFotolar = () => liste<BekleyenFoto>("fotograflar");

export async function fisBeklet(fis: FisGirdi) {
  const o = oturum();
  if (!o) throw new Error("giriş yok");
  await islem("fisler", "readwrite", (d) => d.add({ ad: o.ad, fis, eklenme: new Date().toISOString() }));
  bildir();
}

export async function fotoBeklet(foto: Blob) {
  const o = oturum();
  if (!o) throw new Error("giriş yok");
  await islem("fotograflar", "readwrite", (d) => d.add({ ad: o.ad, foto, eklenme: new Date().toISOString() }));
  bildir();
}

export async function sil(depo: Depo, id: number) {
  await islem(depo, "readwrite", (d) => d.delete(id));
  bildir();
}

async function guncelle(kayit: BekleyenFis) {
  await islem("fisler", "readwrite", (d) => d.put(kayit));
}

export type GonderimSonucu = { gonderilen: number; zatenVar: number; hatali: number; baglantiYok: boolean };

let suruyor = false;

/** Bekleyen fişleri sırayla gönderir. Aynı fiş zaten kayıtlıysa (409) bekleyenlerden düşer;
 * sunucu reddederse (422) hata mesajıyla bekler, kullanıcı Geçmiş sayfasında görür. */
export async function bekleyenleriGonder(): Promise<GonderimSonucu> {
  const sonuc: GonderimSonucu = { gonderilen: 0, zatenVar: 0, hatali: 0, baglantiYok: false };
  if (suruyor) return sonuc;
  suruyor = true;
  try {
    for (const kayit of await bekleyenFisler()) {
      try {
        await api("/fisler", jsonGonder("POST", kayit.fis));
        await sil("fisler", kayit.id!);
        sonuc.gonderilen++;
      } catch (hata) {
        if (hata instanceof BaglantiYok) {
          sonuc.baglantiYok = true;
          break;
        }
        if (hata instanceof ApiHatasi && hata.durum === 409) {
          await sil("fisler", kayit.id!);
          sonuc.zatenVar++;
        } else if (hata instanceof ApiHatasi && hata.durum !== 401) {
          await guncelle({ ...kayit, hata: hata.message });
          sonuc.hatali++;
        } else {
          throw hata;
        }
      }
    }
  } finally {
    suruyor = false;
    bildir();
  }
  return sonuc;
}
