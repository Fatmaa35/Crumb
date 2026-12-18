# Ücretsiz yayınlama: Render + Neon

Arka uç (`crumb-api`) ve panel (`crumb-panel`) Render'ın ücretsiz planında, veritabanı Neon'un
ücretsiz planında çalışır.

## Neden veritabanı Neon'da

Render'ın ücretsiz veritabanı 30 gün sonra sona eriyor, 14 gün içinde ücretli plana geçilmezse
verisiyle siliniyor. Neon'un ücretsiz planı süresiz: proje başına 1 GB, ayda 100 CU-saat işlem payı
(en küçük boyutta yaklaşık 400 saat).
Neon 5 dakika boşta kalınca uyur, ilk sorguda saniyenin altında uyanır; kullanılmayan projeyi silmez.

## Ücretsiz planın sınırları

- Her iki servis 15 dakika kullanılmayınca uyur. Uyuyan uygulamayı açmak yaklaşık bir dakika sürer.
- Ücretsiz arka uç 0,1 CPU ile çalışır. Fiş okuma fiş başına 40-50 saniye sürer (kısıtlı işlemcide
  ölçüldü). Uyandıktan sonraki ilk okuma bir dakika daha uzun sürebilir. Panel 3 dakika bekler.
- Fiş okuma 512 MB belleğe sığsın diye fotoğraf okunmadan önce 1280 piksele küçültülür
  (`OCR_EN_BUYUK_KENAR=1280`). Bellek 760 MB'tan 450 MB'a iniyor; SCU-CENG veri setinden 150 market
  fişinde doğruluk değişmedi (fiyat %88,6 → %88,4, tam doğru fiş %65,3). Aynı anda tek fiş okunur.
- Bu yetmedi: Render bir kez "exceeded its memory limit" deyip arka ucu yeniden başlattı. Sebepleri ve
  düzeltmeleri (sunucu gibi çalıştırılıp 12 gerçek fişle, 2000 px ve 20 MP fotoğraflarla ölçüldü):
  - Telefonun tam boy fotoğrafı (12-20 MP) önce tam boy açılıyordu: tepe 692 MB. Artık JPEG açılırken
    küçültülüyor.
  - Okumadan kalan boş bellek geri verilmiyor, süreç okumalarla 290-530 MB'ta kalıyordu. Her okumadan
    sonra geri veriliyor ve bellek havuzu sayısı sınırlı (`sepet/bellek.py`): okuma sonrası 198 MB.
  - Dar fişlerde metin bulma adımı fotoğrafı gereksiz büyütüyordu; büyütme 1280 px'le sınırlandı.
  - Sonuç: tepe en çok 456 MB (önce 477-692 MB). 150 fişte fiyat %89,1, tam doğru fiş %65,3.
- Fotoğraf Render'daki sunucunda işlenir, başka bir servise gönderilmez.
- Render'da ücretsiz servislerin Shell'i yoktur; komutları kendi bilgisayarından çalıştırırsın.

## Kurulum

1. **Neon:** neon.com'da hesap aç, bölge olarak **Frankfurt** seçip bir proje oluştur.
   **Connect**'te bağlantı adresini kopyala: `postgresql://...neon.tech/...?sslmode=require` biçiminde,
   içinde `-pooler` geçmeyen adres.
2. **Render:** render.com'da hesap aç, GitHub hesabını bağla ve Crumb deposuna erişim ver.
3. **New > Blueprint**'te Crumb deposunu seç. `DATABASE_URL` sorulunca Neon adresini yapıştır, **Apply** de.
4. Kurulum bitince `crumb-api`'nin adresini kopyala (`https://crumb-api-....onrender.com`).
   `crumb-panel` > **Environment**'a `API_URL` adıyla bu adresi ekle ve
   **Save, rebuild, and deploy** ile kaydet. Adres derlemeye girdiği için yeniden derleme gerekir.
5. `crumb-panel`'in adresini aç, **Hesap aç** ile hesabını aç.
6. `crumb-api` > **Environment**'a `KAYIT_ACIK=false` ekle. Yoksa adresi bilen herkes hesap açabilir.

Telefona uygulama olarak yükleme Render'ın HTTPS adresiyle çalışır.

## TÜİK karşılaştırması

`crumb-api` > **Environment**'a `EVDS_API_KEY` ve `GIDA_SERI_KODU` ekle. Veriyi çekmek için kendi
bilgisayarında `backend/.env` dosyasında `DATABASE_URL`'i Neon adresi yapıp çalıştır:

```bash
crumb evds-cek --baslangic 2025-01
```

## İleride ücretli plana geçmek

Okuma yavaş gelirse yalnız `crumb-api`'yi 0.5 CPU planına (ayda 7 $) almak yeter: fiş başına okuma
yaklaşık 10 saniyeye iner.
