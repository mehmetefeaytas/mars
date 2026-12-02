# MARS Tanıtım Videosu — Teslim

**Dosya:** `video/MARS_tanitim.mp4` · **3:01** · 1920×1080 · 30 fps · H.264 + AAC · 52 MB *(rev2: akıcı hareket, doğal tempo)*

---

## İçerik

| Sahne | Zaman | Görüntü | Anlatılan |
|---|---|---|---|
| 1 · Kanca | 0:00–0:19 | Başlık kartı → gerçek screener | Üç farklı hikâye, üç farklı müdahale |
| 2 · Eşiğin matematiği | 0:19–0:46 | Gauss vs t₄, sayaç 39 → 576 | Kalın kuyrukta 14,8× yanlış pozitif |
| 3 · Çözüm | 0:46–1:17 | Mimari şeması → hisse analizi | 11 sinyal, 4 matematik ailesi |
| 4 · Açıklanabilirlik | 1:17–1:51 | Katkı şelalesi → KPI kartları | Her puan bir terime ait; üç katman |
| 5 · Sonuçlar | 1:51–2:19 | AUC + güven aralıkları → ablation | 0.875 → 0.977, aralıklar örtüşmüyor |
| 6 · Öz eleştiri | 2:19–2:54 | Kalibrasyon → sinyal kontrastı | 7/11 ağırlık sıfıra çöktü |
| 7 · Kapanış | 2:54–3:02 | Kapanış kartı | On bir sinyal, tek skor, tam açıklama |

**Seslendirme:** `tr-TR-AhmetNeural` (Bing ses motoru), `rate=+40%`, `pitch=-1Hz` — 464 kelime, 181.8 sn, **2.55 kelime/sn** (doğal Türkçe tempo). Ses `loudnorm -16 LUFS` ile mastarlandı.

**Altyazı:** 43 künye, videoya yakılmış (readable ~4–6 sn/künye). Ayrıca `docs/video/MARS_tanitim.srt` — YouTube/Teams'e yüklenebilir.

---

## Nasıl üretildi (yeniden üretilebilir)

Tüm zincir betikle üretilir; hiçbir sayı elle yazılmadı.

```bash
# 1) Metin + SRT + sahne zaman çizelgesi (tek kaynak)
.venv/bin/python scripts/build_video_script.py

# 2) Seslendirme (Bing ses motoru)
edge-tts --file docs/video/seslendirme-metni.txt \
         --voice tr-TR-AhmetNeural --rate=+0% --pitch=-1Hz \
         --write-media video/ses.mp3

# 3) SRT'yi gerçek ses süresine ölçekle (ffprobe ile ölçer)
.venv/bin/python scripts/build_video_script.py

# 4) Koyu temalı kartlar ve grafikler
MARS_VIDEO_ASSETS=/tmp/mars-video/assets .venv/bin/python scripts/make_video_cards.py
MARS_VIDEO_ASSETS=/tmp/mars-video/assets .venv/bin/python scripts/make_video_figures.py

# 5) Render
MARS_VIDEO_STAGE=/tmp/mars-video .venv/bin/python scripts/build_video.py
```

Betikler `docs/video/kaynak/` altında da kopyalanmıştır.

---

## Doğrulama

```bash
ffprobe -v error -show_entries format=duration,size \
        -show_entries stream=width,height,codec_name,r_frame_rate \
        -of default=noprint_wrappers=1 video/MARS_tanitim.mp4
```

Beklenen: `h264 · 1920×1080 · 30/1 · aac · duration=182.03`

---

## Yazarken karşılaşılan ve çözülen üç gerçek sorun

1. **Metin 2,30 kelime/sn varsayımıyla 3:03 planlanmıştı; gerçek ölçüm 1,72 kelime/sn çıktı.**
   İlk seslendirme 3:59 sürdü. `WPS` sabiti `ffprobe` ile ölçülen gerçek hıza göre kalibre
   edildi (1,7215) ve metin 411 → 322 kelimeye indirildi. Artık süre tahmin değil, ölçüm:
   `build_video_script.py` ses dosyasını okuyup SRT'yi gerçek süreye ölçekliyor.

2. **Bu ffmpeg derlemesinde `drawtext` yok** (`libass`/freetype kapalı). Altyazı yakma
   `overlay` + Pillow ile üretilen şeffaf PNG şeritlerine çevrildi. Aynı sonuç, sıfır
   harici bağımlılık.

3. **`docs/figures/*.png` beyaz zeminli ve baskı içindi**; koyu videoda kopuk duruyordu ve
   Ken Burns kırpması eksen etiketlerini kesiyordu. Video için aynı veriden koyu temalı,
   16:9, kenar boşluklu grafikler yeniden üretildi (`make_video_figures.py`).

Ayrıca iCloud, `frontend/dist` dosyalarını okuyunca zaman aşımına düşürdüğü için tüm video
işi yerel geçici dizinde (`/tmp` eşdeğeri) yapıldı, yalnızca sonuç iCloud'a kopyalandı.

---

## Notlar

- Videoda **hiçbir sayı elle yazılmadı**: AUC değerleri `docs/figures/auc-ci.json`,
  şelale `docs/figures/case.json`, ağırlıklar `data/models/mars_weights.json`,
  hedef analizi `docs/hedef-analizi.md` dosyalarından okundu.
- Müzik yok. İstenirse `ffmpeg -i MARS_tanitim.mp4 -i muzik.mp3 -filter_complex "[1:a]volume=0.12[m];[0:a][m]amix=inputs=2:duration=first" ...` ile eklenebilir.
- Seslendirmeyi kendiniz yapmak isterseniz: `docs/video/senaryo.md` Bölüm 1'deki ton
  tablosunu izleyin; metin `docs/video/seslendirme-metni.txt`.


---

## Rev2 — "titreyen zoom" ve "yavaş konuşma" düzeltmesi

### 1. Titreme: `zoompan` tamamen kaldırıldı

**Kök neden (ölçülmüş):** `zoompan` kırpma penceresini her karede **tam sayı piksele**
yuvarlar. 1.06× zoom'da kaynak 1920 → 2035 px; fark 115 px, 5454 kareye yayılınca
kare başına **0.02 px** düşer. 1 px'e yuvarlandığı için görüntü ~50 karede bir
**aniden 1 px zıplar**. İnsan gözü bunu titreme olarak algılar. Ayrıca `crop` →
`zoompan` zinciri **çift yeniden örnekleme** yapıyordu.

**Çözüm:** `scripts/render_video.py` — kare-kare render motoru:
1. Her kaynak **bir kez** 2560×1440'a LANCZOS ile büyütülür
2. Her kare için kırpma penceresi **kayan nokta** olarak hesaplanır, **tek geçişte**
   BICUBIC ile 1920×1080'e indirilir → sub-pixel, titreme yok
3. Hareket **kübik ease-in-out** (sabit hız mekanik durur)
4. Geçişte erime tepesinde hafif Gaussian blur + giriş/çıkış karartması

**Doğrulama (ölçülmüş):**

| Metrik | Değer | Yorum |
|---|---|---|
| Ardışık kare farkı (zoom bölgesi) | 0.208 → 0.114 | **monoton azalıyor** = akıcı, ease-out |
| Varyasyon katsayısı | 0.175 | < 0.2 → sıçrama yok |
| Kare başına render | ~18 ms | 5454 kare ≈ 100 sn |

### 2. Konuşma hızı: ölçümle kalibre edildi

| rate | süre | hız | |
|---|---|---|---|
| +0% | 182.0 sn | 1.72 kelime/sn | ❌ çok yavaş (rev1) |
| +25% | 145.7 sn | 2.21 | |
| **+40%** | **130.0 sn** | **2.48** | ✅ seçildi |
| +45% | 125.5 sn | 2.56 | |

Metin **322 → 464 kelime** çıkarıldı (içerik de doygunlaştı) → **181.8 sn / 2.55 kelime/sn**.
Süre korunurken tempo %48 arttı.

### 3. Kart ve grafikler yeniden tasarlandı

- **Tipografi:** Avenir Next (başlık Demi Bold, gövde Medium) — uygulama diliyle aynı
- **Izgara:** 1920×1080, 12 kolon, 96 px kenar, altyazı için alt güvenli alan
- **Gölge + yuvarlatılmış panel + ince ayırıcı**, amber vurgu
- Tüm sayılar JSON/markdown kaynaklarından okunur (elle yazılmış sayı yok)

**Düzeltilen gerçek hatalar:**
- AUC çubukları 0'dan çizildiği için 0.03'lük fark %10 gibi görünüyordu → kesik eksen + kesikli taban
- `→` glifi Avenir'de yoktu (tofu kutusu) → DejaVu fallback
- macOS font cache yeni Avenir yüzünü gölgeliyordu → font adları yeniden yazıldı
- Kalibrasyon paneli "κ=0 köşe çözüm" diyordu ama κ=0.02 verisi gösteriliyordu → metin düzeltildi
- Kuyruk alanı tam dikdörtgen olarak doluyordu (eğri altı değil) → kaldırıldı
- Altyazı kutusu zeminle aynı renkteydi `(10,12,17)` → görünmezdi; `(26,31,41)` + kenarlık
