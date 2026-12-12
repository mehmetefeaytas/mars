# MARS Tanıtım Videosu — Teslim

**Dosya:** `video/MARS_tanitim.mp4` · **3:11** · 1920×1080 · 30 fps · H.264 + AAC · ~16 MB

Bu sürüm **canlı sistem turu**dur: uygulama gerçekten çalıştırılır, gerçek API'ye
bağlanır, gerçek tıklamalar yapılır ve **sizin kendi ses kayıtlarınız** bu
eylemlerin üzerine oturur. Ekran görüntüsü slaytı yoktur; altyazı da yoktur.

---

## Bu sürümde ne değişti (rev4)

| Konu | Ne yapıldı |
|---|---|
| **Seslendirme** | TTS (`tr-TR-AhmetNeural`) tamamen kaldırıldı. WhatsApp `.m4a` kayıtlarınız (114,2 sn + 74,2 sn) **13 sahneye** otomatik bölündü ve videoya yerleştirildi. |
| **Senkron** | Ekran eylemleri sabit saniyeden çıkarıldı; artık **sesin içindeki işaretlere** bağlı (`cue_ratio`, `kpi_marks`). Anlatım "satıra tıklıyorum" dediği anda tıklama gerçekten oluyor. |
| **Tempo** | Kayıtlar 188,5 sn'ydi; `atempo=1.045` ile **perde bozulmadan** 190,4 sn'ye oturtuldu — 13 sahne tek bir sunum temposuna geldi. |
| **Sayı çelişkisi** | Başlık kartı "%9" diyordu, anlatım "%9,5". Kart `make_video_cards.py` içinde düzeltildi; artık üç yerde de **%9,5**. |
| **Fon müziği** | Pixabay'den telifsiz parça (`331music — Ambient Light Background Corporate`) eklendi. Seviye **ölçülerek** konuşmanın 18 dB altına ayarlandı; konuşma varken ~7 dB daha kısılıyor (ducking). |
| **Tarih tutarlılığı** | Grafikte "başka bir güne tıklıyorum" sahnesi rastgele bir güne (2025-01-10, skor 5/100) düşüyor ve **sonraki sahne** o günün çubuklarını gösteriyordu. Artık tıklama sonrası gün 2026-11-17'ye sabitleniyor, sahne sonunda son güne (2026-12-01) dönülüyor. |

---

## Sahne akışı

| # | Sahne | Süre | Ekranda ne var | Anlatılan |
|---|---|---|---|---|
| 1 | Kanca | 0:00–0:09 | Başlık kartı (hareketsiz) | Bir hisse %9,5 yükseldi — haber mi, tesadüf mü, yönlendirme mi? |
| 2 | Eşiğin matematiği | 0:09–0:26 | Kalın kuyruk grafiği (hareketsiz) | Gauss'ta binde bir, gerçekte yüzde iki |
| 3 | Eşiğin bedeli | 0:26–0:36 | Canlı tarama tablosu, satırlar vurgulanır | 39 değil 576 uyarı = operasyonel maliyet |
| 4 | Sepet taraması | 0:36–0:56 | Sıralama başlığı, satırlar, kaydırma | 52 hisse, 11 sinyal, tek skor |
| 5 | Satırı seç | 0:56–1:06 | En üst satır vurgulanır → **gerçek tıklama** | IEYHO %9,5, skor 73, tahta sığ |
| 6 | Gerekçe | 1:07–1:24 | **Altı** KPI kartı sırayla vurgulanır | Skor 73, getiri %9,5, endeks fazlası %10,7 |
| 7 | Zaman içinde | 1:24–1:39 | Grafikte **başka bir güne tıklanır**, sonra son güne dönülür | 975 günlük geçmiş, gün gün şüphe serisi |
| 8 | Sinyal katkısı | 1:40–1:55 | Hacim satırı **açılır**: 19,8 adım / +14,9 puan | Her çubuk = o sinyalin kattığı puan |
| 9 | Sade dil | 1:56–2:12 | LLM sayfası, **Açıkla**'ya tıklanır | Aynı gün, sade Türkçe |
| 10 | Denetlenebilir gerekçe | 2:12–2:28 | Gerekçe kartı, maddeler vurgulanır | Neyi ölçtü / ne oldu / kaç puan |
| 11 | Haber katmanı | 2:28–2:46 | Haber akışı, kartlar vurgulanır | Haber skoru düşürür, yoksa belirsizlik kalır |
| 12 | Şeffaflık | 2:46–3:02 | Ayarlar, iki kart vurgulanır | Her parametre ekranda, her hesap izlenebilir |
| 13 | Kapanış | 3:03–3:10 | Kapanış kartı (hareketsiz) | 11 sinyal, tek skor, tam açıklama |

**Ses:** kendi kaydınız, `48 kHz` mono · konuşma RMS **−17,4 dBFS** mastarlı ·
boşluklarda müzik **−13,8 dBFS → ölçeklenmiş −24 dB altı** · tepe **0,95**
(pop yok).

**Tutarlılık:** video boyunca tek bir vaka anlatılır — **IEYHO.IS, 01.12.2026,
şüphe skoru 72,9**; günlük getiri %9,5, endekse göre fazlası %10,7, hacim
normalin 19,8 adım üstünde, tahta sığ (likidite önseli 0,76). Kapanış
kartındaki şelale de aynı hissenin **API'den gelen** gerçek katkılarıdır.

> Anlatımdaki sayılar seçilmiş bir güne aittir: `MARS_ASOF_DATE=2026-12-01`.
> Bu değişken ayarlanmazsa API **bugünün** verisini döndürür ve videodaki
> sayılarla eşleşmez.

---

## Nasıl üretildi (yeniden üretilebilir)

```bash
# 0) Uygulamayı çalıştır. MARS_ASOF_DATE videodaki günü sabitler.
MARS_ASOF_DATE=2026-12-01 PYTHONPATH=src .venv/bin/uvicorn mars.api:app --port 8010 &
cd frontend && npx vite build && npx vite preview --port 4173 &
cd ..

# 1) Ses kayıtlarını sahnelere böl (whisper small + Silero VAD)
.venv/bin/python scripts/align_user_audio.py --audio-dir /yol/kayitlar --out docs/video/demo

# 2) Kartlar (kapanış şelalesi canlı demodaki hissenin gerçek verisi)
.venv/bin/python scripts/make_demo_case.py
.venv/bin/python scripts/make_video_cards.py

# 3) Metin + sahne zamanlaması + cue'lar (kendi sesiniz varsa TTS çalışmaz)
.venv/bin/python scripts/build_demo_script.py --audio-dir docs/video/demo --target 190

# 4) Canlı kayıt + kurgu + müzik miksi  (~9 dk)
.venv/bin/python scripts/record_demo.py
```

Her adım ölçüm üretir; hiçbir sayı elle yazılmadı:

- `beats.json` — sahne süreleri, `ffprobe` ile ölçülen gerçek ses sürelerinden
- `docs/video/demo/_hizalama.json` — hangi kayıt aralığının hangi sahneye gittiği
- `docs/video/demo/_cues.json` — sahne içi işaret oranları (tıklama/vurgu anları)
- `docs/video/demo/senaryo.md` — aynı kaynaktan üretilen okunabilir senaryo
- `docs/video/MARS_tanitim.srt` — sesle senkron künye (videoya basılmıyor)

**Tek kaynak kuralı:** metin `build_demo_script.py` içindeki `BEATS` listesinde
durur. Sahnelerin sırası, süresi ve sesi oradan türer. Video kurgusu
`beats.json`'ı okur; iki dosya birbirinden ayrışamaz.

---

## Teknik kararlar ve nedenleri

### 1. Kayıt: CDP screencast, ekran görüntüsü döngüsü değil

`page.screenshot()` döngüsü kare başına 20–50 ms yer; 30 fps'e yetmez ve zamanla
kayar (anlatım ile eylem ayrışır). Bunun yerine Chrome DevTools Protocol'in
`Page.startScreencast`'i kullanıldı: Chrome **her boyadığı anda** kareyi zaman
damgasıyla gönderir. Kurgu, her an için "o ana kadar üretilmiş en son kare"yi
kullanır — statik içerik doğru kalır. Bu render: **2005 kare / 191,2 sn**.

### 2. İmleç ve spotlight sayfaya enjekte edilir

Gerçek fare imleci kayıtta görünmez (işletim sistemi çizer, sayfa değil).
Bu yüzden sayfaya `#__ov` katmanı enjekte edildi: imleç SVG oku (620 ms
`cubic-bezier` kayma), spotlight (dört karartma bandı + amber halka), tıklamada
dalga. Tıklamalar `window.__mars` API'siyle değil, **gerçek** `locator.click()`
ile yapılır; uygulamanın gerçek davranışı kaydedilir.

### 3. Kendi sesinizi hizalama: kelime damgası → sahne sınırı

Kayıt tek parça olduğu için sahne sınırları **sessizlik haritasından** çıkarıldı:

1. Whisper `small` + `word_timestamps` ile kelime kelime transkript (16 kHz kopya —
   **Silero VAD 16 kHz ister**; 48 kHz verilirse sessizce 0 segment döner).
2. Transkript senaryoya `difflib` ile hizalandı; sayı içeren kelimeler
   ("28.000", "%9,5") eşleştirmede **atlanır**, yoksa sınırlar kayar.
3. Her sahne sınırı, komşu konuşma aralıkları arasındaki **en uzun sessizliğe**
   oturtuldu; kesme 48 kHz kopyadan yapıldı.
4. `PAD_HEAD=0.32` — kelime damgasının ~0,3 sn gecikmesini telafi eder.

Doğrulama: 13/13 kesim doğru başlangıç (whisper `small` ile yeniden dinlenerek).

### 4. Cue (işaret) çıkarımı — senkronun kalbi

Sesin hangi oranında "tıklıyorum" dendiği ölçülüp sahne planına yazıldı:

| Sahne | İşaret | Oran |
|---|---|---|
| `sec` (satıra tıkla) | "tıklıyorum" | 0,92 |
| `grafik` (güne tıkla) | "tıkladığımda" | 0,71 |
| `sinyal` (hacme tıkla) | "tıklıyorum" | 0,57 |
| `yorum` (Açıkla) | "okuyabilirsiniz" | 0,15 |
| `gerekce` | KPI sırası | 0,15 / 0,25 / 0,33 / 0,42 / 0,83 |

`record_demo.py` içindeki `_cue(b, varsayılan)` bu oranı kullanır; cue yoksa
eski sabit orana düşer. Böylece **ses değişse de eylem sesi takip eder**.

### 5. Müzik miksi — üç kez yanlış yapıldı, ölçümle düzeltildi

1. `loudnorm` **tüm karışıma** uygulandı: müzik konuşmayı bastırdı
   (boşluk RMS 0,197 > konuşma 0,162). Artık **yalnızca konuşma** mastarlanıyor.
2. `sidechaincompress` çıkışı **sidechain girdisinin süresine kırpılıyor**
   (190 sn ana + 8 sn sidechain → 8 sn çıktı). Miks ayrı adımlara bölündü ve her
   çıktı `atrim` ile sabitlendi.
3. Müzik seviyesi kulakla değil **RMS ölçümüyle** ayarlandı: konuşmanın 18 dB
   altı, sonra ducking, sonra `alimiter`.

### 6. Zamanlama sözleşmesi

```
slot[i]        = lead + ses_süresi[i] + boşluk[i]        (kayıt saati)
audio_start[i] = slot[0] + … + slot[i-1] + lead          (video saati)
```

Eylemler `rec_start`'ta başlar, ses `audio_start`'ta duyulur. Lead = 0,16 sn
(ilk sahnede 0,70 sn — karartmadan sonra). Böylece söz, ekranda olanı anlatır.

---

## Doğrulama

```bash
# Test paketi (bu sürümde 96 test)
PYTHONPATH=src .venv/bin/python -m pytest tests -q

ffprobe -v error -show_entries format=duration,size \
        -show_entries stream=codec_name,width,height,r_frame_rate \
        -of default=noprint_wrappers=1 video/MARS_tanitim.mp4
```

Kare kare kontrol (bu sürümde bakılan anlar):

```bash
S=video/MARS_tanitim.mp4
for t in 4 66 95 109 118 140 152 168 186; do
  ffmpeg -y -ss $t -i $S -frames:v 1 /tmp/k$t.png
done
```

| An | Bakılan |
|---|---|
| 0:04 | Başlık kartı **%9,5** (eski kart %9 diyordu) |
| 1:06 | Satıra tıklama sonrası KPI'lar 73 / %9,5 / +%10,7 |
| 1:35 | Grafikte tıklanan gün (2026-11-17, 73/100) |
| 1:49 | Sinyal çubukları — hacim 19,8 adım / +14,9 puan |
| 3:06 | Kapanış kartı şelalesi: toplam 72,92 |

---

## Yol boyunca bulunan ve düzeltilen gerçek hatalar

1. **Sepetteki 8 hisse analizden tamamen düşüyordu.** `match_text_for_ticker()`
   içinde `_CODE_RE[code]` sözlüğünde olmayan kodlar `KeyError` fırlatıyor, o
   hissenin tüm analizi iptal oluyordu. API "44 satır, 8 hata" dönüyordu; artık
   **52/52**. Regresyon testi eklendi.

2. **Üretim derlemesi API'yi bulamıyordu.** `vite preview` için proxy tanımlı
   değildi; `vite.config.ts`'e `preview.proxy` eklendi.

3. **Grafikte TradingView "TV" filigranı vardı.** `#tv-attr-logo { display: none }`
   ile kaldırıldı (lisans atfı lisans dosyasında kalıyor).

4. **Spotlight hiç çalışmıyordu.** Playwright Python'un `page.evaluate()` imzası
   tek argüman alır; ilk sürüm argümanları ayrı geçtiği için her çağrı sessizce
   `TypeError` verdi. Argümanlar tek diziye alındı; kayıt 1,3 → 37 kare/sn.

5. **SVG `mask` ile karartma görünmüyordu.** Dört düz dikdörtgen bandına geçildi.

6. **`has_text=` Playwright Python'da yok.** `locator.filter(has_text=...)` ile
   değiştirildi.

7. **Grafikte seçilen gün ile özet çelişiyordu.** "Neden Bu Skor?" kartı koşulsuz
   `analysis.summary` gösteriyordu (her zaman son işlem günü). Özet artık seçili
   günün kendi sayılarından üretiliyor.

8. **Kapanış kartı video ile çelişiyordu.** Kart `docs/figures/case.json`
   okuyordu (OZATD · 54,65) ama video IEYHO · 73 anlatıyor. `make_demo_case.py`
   eklendi; kart artık canlı demodaki hissenin API'den gelen katkıları.

9. **Kartlar ile kayıt farklı dizinden okunuyordu.** Bir turda eski kart
   kaydedildi (bu sürümde tekrar yaşandı: başlıkta %9 kaldı). `ASSETS` artık
   **önce geçici dizini** okuyor, yoksa depoya düşüyor.

10. **`spot_kpis` altı KPI'dan yalnızca dördünü geziyordu.** Vurgu artık sahne
    süresine eşit yayılıyor ve altısını da kapsıyor.

11. **Ayarlar "LLM erişilemez" diyordu, oysa LLM çalışıyordu.** Uzak probe
    3 sn timeout'la yapılıyordu; 8 sn'ye çıkarıldı ve 60 sn TTL önbellek eklendi.

12. **`/api/analyze` 90 saniye sürüyordu (rev4'te bulundu).** VeriShield her
    haber için SQLite'a ayrı commit atıyor; DB bir ara **iCloud Drive** altında
    kaldı ve her `commit()` bulut senkronizasyonunu bekledi. Aynı iş geçici
    dizinde **1,5 sn** (60×). `_ensure_not_icloud()` uyarısı eklendi; DB yolu
    her zaman `tempfile.gettempdir()` altında.

13. **"Başka bir güne tıklıyorum" sahnesi rastgele güne düşüyordu (rev4).**
    Tıklama piksel koordinatıyla yapıldığı için hangi güne denk geldiği
    belirsizdi; bir render'da 2025-01-10 (skor **5/100**) seçildi ve sonraki
    sinyal sahnesi o günün çubuklarını gösterdi — anlatım 73 diyordu. Artık
    tıklamadan sonra gün `2026-11-17`'ye sabitleniyor, sahne sonunda son güne
    dönülüyor ve sinyal sahnesi de son günü doğruluyor.

---

## Notlar

- **Fon müziği lisansı:** `video/muzik/LISANS.md` — Pixabay Content License,
  atıf gerekmiyor, ticari kullanım serbest. Kaynak dosya
  `video/muzik/arkafon.mp3` olarak depoda duruyor.
- **Müzik olmadan üretmek:** `MARS_NO_MUSIC=1 .venv/bin/python scripts/record_demo.py`
- **Farklı gün için üretmek:** `MARS_ASOF_DATE` değiştirin **ve** `BEATS`
  metnindeki sayıları güncelleyin; ikisi ayrışırsa video kendi içinde çelişir.
- **Video iCloud'da üretilemiyor:** `frontend/dist` okunurken iCloud zaman
  aşımına düşüyor. Tüm iş `/private/var/folders/.../mars-demo` altında yapılır,
  yalnızca sonuç `video/` altına kopyalanır.
- **Kendi ses kayıtlarınız depoda tutulmuyor** (kişisel veri): `.gitignore`
  `docs/video/demo/beat_*.wav` desenini dışlar. Hizalama metadata'sı
  (`_hizalama.json`, `_cues.json`) izlenir; yeniden üretim için kayıt dosyaları
  gerekir.
- **Eski sürüm:** rev3 (TTS sesli, müziksiz) `git show 898d5da:video/MARS_tanitim.mp4`.
