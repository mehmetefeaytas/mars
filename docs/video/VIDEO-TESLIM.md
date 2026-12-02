# MARS Tanıtım Videosu — Teslim

**Dosya:** `video/MARS_tanitim.mp4` · **3:02** · 1920×1080 · 30 fps · H.264 + AAC · 20,7 MB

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

**Seslendirme:** `tr-TR-AhmetNeural` (Microsoft/Bing ses motoru), `rate=+0%`, `pitch=-1Hz` — 322 kelime, 182 sn.

**Altyazı:** 45 künye, videoya yakılmış (readable ~4–6 sn/künye). Ayrıca `docs/video/MARS_tanitim.srt` — YouTube/Teams'e yüklenebilir.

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
