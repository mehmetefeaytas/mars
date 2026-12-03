# MARS Tanıtım Videosu — Teslim

**Dosya:** `video/MARS_tanitim.mp4` · **3:00** · 1920×1080 · 30 fps · H.264 + AAC · 14,7 MB

Bu sürüm **canlı sistem turu**dur: uygulama gerçekten çalıştırılır, gerçek API'ye
bağlanır, gerçek tıklamalar yapılır ve anlatım bu eylemlerin üzerine oturur.
Ekran görüntüsü slaytı yoktur; altyazı da yoktur (anlatım seslendirmededir).

---

## Ne değişti (rev3)

Talebiniz dört maddeden oluşuyordu; her biri kök nedeniyle çözüldü:

| Talep | Nasıl çözüldü |
|---|---|
| **Altyazı olmasın** | Altyazı üretimi ve yakma tamamen kaldırıldı. SRT yine üretiliyor (YouTube/Teams için) ama videoya basılmıyor. |
| **Ekran görüntüsü kötü** | Sunum için alınmış statik PNG'ler (`docs/sunum-assets/*.png`, 3200×2000, tarayıcı kenarlıklı) artık kullanılmıyor. Yerine **canlı uygulama** 1920×1080 tam kare kaydediliyor. |
| **Görüntüler uzaklaşmasın/yakınlaşmasın** | Ken-burns/zoom tamamen kaldırıldı. Canlı kareler olduğu gibi akar; üç tam-kare grafik (başlık, eşik, kapanış) **hareketsiz** gösterilir. |
| **Canlı çalışır hâl + tıklamalar + vurgu** | Gerçek Chrome, gerçek tıklama. Her etkileşimde imleç kayar, hedef alan **spotlight** ile aydınlanır (çevresi %52 karartılır), amber halka çizilir, tıklamada dalga animasyonu oynar. |

---

## Sahne akışı

| # | Sahne | Süre | Ekranda ne var | Anlatılan |
|---|---|---|---|---|
| 1 | Kanca | 0:00–0:08 | Başlık kartı (hareketsiz) | Üç farklı hikâye, üç farklı müdahale |
| 2 | Eşiğin matematiği | 0:08–0:23 | Kalın kuyruk grafiği (hareketsiz) | Gauss'ta binde bir, gerçekte yüzde iki |
| 3 | Eşiğin bedeli | 0:23–0:34 | Canlı tarama tablosu, satırlar vurgulanır | 39 değil 576 uyarı = operasyonel maliyet |
| 4 | Sepet taraması | 0:34–0:56 | Sıralama başlığı, satırlar, aşağı-yukarı kaydırma | 52 hisse, 11 sinyal, tek skor |
| 5 | Satırı seç | 0:56–1:06 | En üst satır vurgulanır → **gerçek tıklama** | IEYHO %9,5 yükseldi, skor 73 |
| 6 | Gerekçe | 1:06–1:23 | **Altı** KPI kartı sırayla vurgulanır | Skor 73, getiri %9,5, endeks fazlası %10,7 |
| 7 | Zaman içinde | 1:23–1:37 | Grafikte **başka bir güne tıklanır** | 975 günlük geçmiş, gün gün şüphe serisi |
| 8 | Sinyal katkısı | 1:37–1:53 | Hacim satırı **açılır / kapanır** | Her çubuk = o sinyalin kattığı puan |
| 9 | Sade dil | 1:53–2:06 | LLM sayfası, **Açıkla**'ya tıklanır | Aynı gün, sade Türkçe |
| 10 | Denetlenebilir gerekçe | 2:06–2:20 | Gerekçe kartı, maddeler vurgulanır | Neyi ölçtü / ne oldu / kaç puan |
| 11 | Haber katmanı | 2:20–2:35 | Haber akışı, kartlar vurgulanır | Haber skoru düşürür, yoksa belirsizlik kalır |
| 12 | Şeffaflık | 2:35–2:49 | Ayarlar, iki kart vurgulanır | Her parametre ekranda, her hesap izlenebilir |
| 13 | Kapanış | 2:49–3:03 | Kapanış kartı (hareketsiz) | 11 sinyal, tek skor, tam açıklama |

**Seslendirme:** `tr-TR-AhmetNeural` (Bing ses motoru), `rate=+40%`, `pitch=-1Hz`
— 440 kelime, ölçülen **2,57 kelime/sn** (doğal Türkçe sunum temposu).
Ses `loudnorm -16 LUFS` + 70 Hz highpass ile mastarlandı.

**Tutarlılık:** video boyunca tek bir vaka anlatılır — **IEYHO.IS, 01.12.2026,
şüphe skoru 72,9**. Kapanış kartındaki şelale de aynı hissenin API'den gelen
katkılarıdır. Sunum ve makale `docs/figures/case.json` (OZATD vakası) kullanmaya
devam eder; iki doküman ayrı vakaları anlatabilir, ama **video kendi içinde
tutarlıdır**.

## Nasıl üretildi (yeniden üretilebilir)

```bash
# 0) Uygulamayı çalıştır (API + üretim derlemesi)
PYTHONPATH=src .venv/bin/uvicorn mars.api:app --port 8010 &
cd frontend && npx vite build && npx vite preview --port 4173 &
cd ..

# 1) Kapanış kartının şelalesi — canlı demodaki hissenin GERÇEK verisi
.venv/bin/python scripts/make_demo_case.py          # → docs/video/demo/case.json

# 2) Kartlar (bu adım 1'i okur)
.venv/bin/python scripts/make_video_cards.py        # → video/assets/*.png

# 3) Metin + sahne zamanlaması + sesler (sesler sahne sahne üretilir)
.venv/bin/python scripts/build_demo_script.py

# 4) Canlı kayıt + kurgu  (~4 dk)
.venv/bin/python scripts/record_demo.py
```

Her adım ölçüm üretir; hiçbir sayı elle yazılmadı:

- `beats.json` — sahne süreleri, `ffprobe` ile ölçülen gerçek ses sürelerinden
- `docs/video/demo/senaryo.md` — aynı kaynaktan üretilen okunabilir senaryo
- `docs/video/MARS_tanitim.srt` — sesle senkron künye (videoya basılmıyor)
- `docs/video/seslendirme-metni.txt` — düz metin (TTS/kendi okumanız için)
- `docs/video/SESLENDIRME.md` — sahne sahne süreli metin + okuma notları

**Tek kaynak kuralı:** metin `build_demo_script.py` içindeki `BEATS` listesinde
durur. Sahnelerin sırası, süresi ve sesi oradan türer. Video kurgusu
`beats.json`'ı okur; iki dosya birbirinden ayrışamaz.

---

## Teknik kararlar ve nedenleri

### 1. Kayıt: CDP screencast, ekran görüntüsü döngüsü değil

`page.screenshot()` döngüsü kare başına 20–50 ms yer; 30 fps'e yetmez ve zamanla
kayar (anlatım ile eylem ayrışır). Bunun yerine Chrome DevTools Protocol'in
`Page.startScreencast`'i kullanıldı: Chrome **her boyadığı anda** kareyi zaman
damgasıyla gönderir. Ölçüm: hareketli bölgede **37 kare/sn**, statik bölgede
kare gönderilmez (Chrome zaten boyamıyor). Kurgu, her an için "o ana kadar
üretilmiş en son kare"yi kullanır — statik içerik doğru kalır.

### 2. İmleç ve spotlight sayfaya enjekte edilir

Gerçek fare imleci kayıtta görünmez (işletim sistemi çizer, sayfa değil).
Bu yüzden sayfaya `#__ov` katmanı enjekte edildi:

- **İmleç**: SVG ok, `cubic-bezier(.22,.61,.36,1)` ile 620 ms'de kayar
- **Spotlight**: hedef alanın çevresine dört karartma bandı (%52 opaklık) +
  amber halka + yumuşak parlama
- **Tıklama**: imleç küçülür → halka dalgası yayılır → gerçek DOM tıklaması

Tıklamalar `window.__mars` API'siyle değil, **gerçek** `locator.click()` ile
yapılır; yani uygulamanın gerçek davranışı kaydedilir.

### 3. Isınma turu (soğuk önbellek sorunu)

İlk tarama verileri indirdiği için ~40 sn, ilk LLM yorumu ~10 sn sürer. Kayıt
sırasında ekran boş kalmasın diye kayıttan önce tüm uçlar bir kez çağrılır
(ölçülen: 4 sn, önbellek sıcak). Kayıt başladığında her ekran anında gelir.

### 4. Zamanlama sözleşmesi

```
slot[i]       = lead + ses_süresi[i] + boşluk[i]     (kayıt saati)
audio_start[i]= slot[0] + … + slot[i-1] + lead        (video saati)
```

Eylemler `rec_start`'ta başlar, ses `audio_start`'ta duyulur. Lead = 0,16 sn
(ilk sahnede 0,70 sn — karartmadan sonra). Böylece söz, ekranda olanı anlatır.

---

## Doğrulama

```bash
# Test paketi (bu sürümde 94 test)
PYTHONPATH=src .venv/bin/python -m pytest tests -q

ffprobe -v error -show_entries format=duration,size \
        -show_entries stream=codec_name,width,height,r_frame_rate \
        -of default=noprint_wrappers=1 video/MARS_tanitim.mp4
```

Kare kare kontrol için:

```bash
ffmpeg -ss 42 -i video/MARS_tanitim.mp4 -frames:v 1 /tmp/k42.png
ffmpeg -ss 96 -i video/MARS_tanitim.mp4 -frames:v 1 /tmp/k96.png
```

---

## Yol boyunca bulunan ve düzeltilen gerçek hatalar

1. **Sepetteki 8 hisse analizden tamamen düşüyordu.** `match_text_for_ticker()`
   içinde `_CODE_RE[code]` sözlüğünde olmayan kod (ALKLC, VSNMD, BİGEN, BURVA,
   DMRGD, GMTAS, TEHOL, TRHOL) `KeyError` fırlatıyor, o hissenin tüm analizi
   iptal oluyordu. API "44 satır, 8 hata" dönüyordu; artık **52/52**. Regresyon
   testi eklendi (`test_unlisted_basket_code_does_not_crash`).

2. **Üretim derlemesi API'yi bulamıyordu.** `vite preview` için proxy tanımlı
   değildi; `dist` ile açılan arayüz boş ekran veriyordu. `vite.config.ts`'e
   `preview.proxy` eklendi.

3. **Grafikte TradingView "TV" filigranı vardı.** `lightweight-charts` kendi
   logosunu sol alta basıyor; sunumda ve videoda üçüncü taraf logosu olarak
   duruyordu. `#tv-attr-logo { display: none }` ile kaldırıldı (lisans atfı
   `node_modules`/lisans dosyasında kalıyor).

4. **Spotlight hiç çalışmıyordu.** Playwright Python'un `page.evaluate()`
   imzası tek argüman alır; ilk sürüm argümanları ayrı ayrı geçtiği için her
   çağrı sessizce `TypeError` verdi. Sonuç: imleç/karartma yok **ve** ekran
   boyanmadığı için kayıt 1,3 kare/sn'ye düştü. Argümanlar tek diziye alındı;
   kayıt 37 kare/sn'ye çıktı.

5. **SVG `mask` ile karartma görünmüyordu.** Bazı Chrome sürümlerinde maske
   uygulanmadığı için karartma katmanı hiç çizilmiyordu. Dört düz dikdörtgen
   bandına geçildi — her yerde çalışır.

6. **`has_text=` Playwright Python'da yok.** `locator.filter(has_text=...)`
   ile değiştirildi; "Açıkla" düğmesi tıklanabilir oldu.

7. **Grafikten başka bir güne tıklayınca özet yanlış günü anlatıyordu.**
   "Neden Bu Skor?" kartı koşulsuz olarak `analysis.summary` gösteriyordu; o
   metin **her zaman son işlem günü** için üretilir. 2025-01-10 seçildiğinde
   başlık o günü, metin ise "2026-12-01 için şüphe skoru 73" diyordu. Özet
   artık seçili günün kendi sayılarından üretiliyor (video karesi 1:52 ve 1:58
   bunu doğruluyor: 2025-01-10 · 5/100 · özet aynı gün).

8. **Kapanış kartı video ile çelişiyordu.** Kart `docs/figures/case.json`
   okuyordu (OZATD.IS · 54,65) ama video baştan sona IEYHO · 73 anlatıyor.
   `make_demo_case.py` eklendi: kartın şelalesi artık canlı demodaki hissenin
   **API'den gelen** gerçek katkıları (IEYHO · 72,92). `case.json` dokunulmadı —
   sunum ve makale onu kullanmaya devam ediyor.

9. **Kartlar ile kayıt farklı dizinden okunuyordu.** `make_video_cards.py`
   `MARS_VIDEO_ASSETS`'e yazarken `record_demo.py` sabit `video/assets`
   okuyordu; bir turda eski kart kaydedildi. Kayıt betiği de aynı ortam
   değişkenini okuyacak şekilde düzeltildi.

10. **`spot_kpis` altı KPI'dan yalnızca dördünü geziyordu.** Anlatım
    "haber etkisi birden" derken ekranda vurgu yoktu. Vurgu artık sahne
    süresine eşit yayılıyor ve altı kartın hepsini kapsıyor.

11. **Ayarlar ekranı "LLM erişilemez" diyordu, oysa LLM çalışıyordu.**
    `llm_available()` uzak sağlayıcıya **3 saniye** timeout ile bakıyordu;
    gateway bir an yavaşlayınca rozet kırmızıya düşüyordu — aynı karede
    LLM yorumu başarıyla üretilmişti. Ayrıca `/api/meta` her sayfa geçişinde
    çağrıldığı için probe her seferinde ağa çıkıyor, rozet sayfalar arasında
    yanıp sönüyordu. Uzak için timeout **8 sn**'ye çıkarıldı ve **60 sn TTL
    önbellek** eklendi (iki regresyon testiyle kilitlendi).

---

## Notlar

- **Müzik yok.** İstenirse:
  `ffmpeg -i MARS_tanitim.mp4 -i muzik.mp3 -filter_complex "[1:a]volume=0.10[m];[0:a][m]amix=inputs=2:duration=first" -c:v copy cikti.mp4`
- **Kendi sesinizle okumak isterseniz:** `docs/video/seslendirme-metni.txt`
  düz metindir; `docs/video/demo/senaryo.md` hangi cümlenin hangi ekranda
  söylendiğini gösterir. Kayıt betiği `--no-tts` ile sesleri yeniden üretmez.
- **Video iCloud'da üretilemiyor:** `frontend/dist` okunurken iCloud zaman
  aşımına düşüyor. Tüm iş `/private/var/folders/.../mars-demo` altında yapılır,
  yalnızca sonuç `video/` altına kopyalanır.
- **Eski sürüm:** rev2 (`zoompan`sız kart videosu) `git show fee05f1:video/MARS_tanitim.mp4`
  ile geri alınabilir; betikleri `scripts/render_video.py` olarak duruyor.
