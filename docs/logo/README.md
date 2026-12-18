# Crumb logosu

<img src="logo.svg" alt="Crumb logosu" width="96">

Noktalardan bir C. Karşılama sayfasındaki noktalı sepetle aynı dil.

- Noktalar C'nin ucuna doğru büyür ve son ikisi buğday sarısına döner: fiyatlar yükseliyor.
- Uçtan kopan kırıntı uygulamanın adı: *crumb*, kırıntı.
- Sekme simgesi gibi küçük boylarda nokta sayısı 9'dan 7'ye iner, noktalar irileşir.

| Renk | Değer | Nerede |
| --- | --- | --- |
| Patlıcan | `#2d1230` | İkon zemini, açık temada noktalar |
| Krem | `#fbf3f8` | İkonda ve koyu temada noktalar |
| Buğday | `#f2a93b` | Vurgu noktaları ve kırıntı (açık zeminde `#c27812`) |

Ölçüler 64x64 ızgarada `frontend/scripts/ikon_uret.py` içinde. Betik tüm ikonları (sekme, ana ekran, maskelenebilir, iPhone) ve `frontend/public/logo.svg` dosyasını yeniden üretir:

```bash
cd frontend && python scripts/ikon_uret.py
```

Başlıktaki logo aynı ölçülerle `frontend/app/Logo.tsx` içinde çizilir ve renklerini temadan alır.
