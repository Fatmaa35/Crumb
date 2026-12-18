"use client";

// Ana sayfa: giriş yapılmışsa pano, yapılmamışsa karşılama sayfası. Oturum tarayıcıda tutulduğu
// için hangisinin gösterileceği ilk çizimden sonra belli olur.

import { useEffect, useState } from "react";
import { oturum } from "../lib/api";
import Karsilama from "./Karsilama";
import Pano from "./Pano";

export default function AnaSayfa() {
  const [uye, setUye] = useState<boolean | null>(null);
  useEffect(() => setUye(oturum() !== null), []);
  if (uye === null) return null;
  return uye ? <Pano /> : <Karsilama />;
}
