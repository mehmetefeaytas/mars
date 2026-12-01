# MARS — 3 Dakikalık Tanıtım Videosu

> **Seslendirme metni, süre ve altyazı tek kaynaktan üretilir:**
> `scripts/build_video_script.py` → `docs/video/video-metni.md` + `docs/video/MARS_tanitim.srt`
>
> Metni değiştirmek isterseniz **betikteki `SCRIPT` listesini** düzenleyip yeniden
> çalıştırın. Süre ve altyazı zamanları otomatik güncellenir — böylece "metin 277
> kelime ama başlıkta 445 yazıyor" türü bir tutarsızlık oluşamaz.
>
> **Ölçülen:** 411 kelime · **3:03** · 2,30 kelime/sn + 0,75 sn sahne duraklaması · 43 altyazı künyesi

---

## 1. Seslendirme metni

Tam metin: **[`video-metni.md`](video-metni.md)** (sahne sahne, zaman damgalı).

Aşağıda sadece okuma yönergesi var:

| Sahne | Zaman | Ton | Vurgulanacak kelimeler |
|---|---|---|---|
| 1 · Kanca | 0:00–0:18 | Merak uyandıran, yavaş | "üç tamamen farklı", "müdahale" |
| 2 · Eşiğin matematiği | 0:19–0:40 | Sakin, sayıları net telaffuz | **kalın kuyruklu**, "otuz dokuz" → "beş yüz yetmiş altı" |
| 3 · Çözüm | 0:41–1:19 | Tempo artar, liste ritmi | **on bir**, "ortak sözleşme" |
| 4 · Açıklanabilirlik | 1:20–1:55 | Duraklamalı, açıklayıcı | **tam olarak**, "üç şeyi söylüyor" |
| 5 · Sonuçlar | 1:55–2:22 | İddialı ama ölçülü | **örtüşmüyor**, "yüzde doksan yedi" |
| 6 · Öz eleştiri | 2:22–2:45 | Alçak ses, dürüst ton | **sıfıra**, "yerel minimum değildi" |
| 7 · Kapanış | 2:45–3:03 | Yavaş, net, son cümlede dur | **şüphe endeksi** |

**Okuma kuralları:**
- 2,30 kelime/sn. Acele ederseniz anlaşılmıyor; yavaşlarsanız 3:15'i aşıyor.
- Cümle sonunda 0,3 sn, sahne sonunda 0,75 sn nefes.
- "Minimum Kovaryans Determinantı" ve "Kuyruk aşım olasılığı" terimlerini
  **hecelemeden, tek nefeste** söyleyin — bölünürse anlaşılmıyor.

---

## 2. Storyboard

| # | Zaman | Görüntü | Hareket | Ekran metni |
|---|-------|---------|---------|-------------|
| 1 | 0:00–0:18 | Kayıt: OZATD.IS mum grafiği | Yavaş zoom-in, mumun üzerine | "Haber mi? Tahta mı? Manipülasyon mu?" |
| 2 | 0:19–0:40 | Animasyon: Gauss vs t₄, eşik çizgisi | Sayaç **39 → 576** | "28.800 gözlem · 39 uyarı → 576 uyarı" |
| 3 | 0:41–1:19 | `01-mimari.png` → terminal screener | 5 kutu sırayla aydınlanır | "11 sinyal · 4 matematik ailesi" |
| 4 | 1:20–1:55 | Şelale ekran kaydı, maddeye tıklama | Tıklama → üç katman açılır | "Ne demek? / O gün ne oldu? / Kaç puan?" |
| 5 | 1:55–2:22 | `04-auc-ga.png` | Güven aralığı çubukları vurgulanır | "0.875 [0.829, 0.914] → 0.977 [0.955, 0.994]" |
| 6 | 2:22–2:45 | `07-kalibrasyon.png` | Sıfır ağırlıklar vurgulanır | "7/11 ağırlık sıfır · ölçülmüş başarısızlık" |
| 7 | 2:45–3:03 | Logo + "Skor ≠ Kanıt" | Sabit | "MARS · 2026" |

---

## 3. Çekim kontrol listesi

**Ekran kayıtları (zamanın %80'i burada harcanır):**

```bash
# Backend ayakta olmalı
cd ~/Library/Mobile\ Documents/com~apple~CloudDocs/mars
PYTHONPATH=src .venv/bin/uvicorn mars.api:app --port 8010
# Tarayıcı: http://localhost:8010
```

| Kayıt | Hazırlık | Süre | Not |
|---|---|---|---|
| R1 · Mum grafiği | 1440×900, koyu tema, OZATD.IS | 22 sn | Fareyi oynatmayın; yalnızca yavaş zoom |
| R2 · Screener | Şüpheli Hisseler, tam tablo görünsün | 14 sn | Sıralama animasyonu için sayfayı bir kez yenile |
| R3 · Şelale | Hisse Analizi, şelale ortada | 38 sn | Bir maddeye tıkla → 2 sn bekle → kapat |
| R4 · Parametreler | 11 ağırlık görünür | 8 sn | Kaydırıcıya **dokunmayın** |

**Teknik ayarlar:**
- 1920×1080, 30 fps (60 fps gereksiz, dosyayı şişirir)
- Fare imleci görünür olsun (tıklamalar izlensin)
- Bildirimler kapalı, yer imiği çubuğu gizli

---

## 4. Bing / Azure TTS için SSML şablonu

Azure Speech "Audio Content Creation" veya `edge-tts` ile kullanılabilir.
Türkçe ses önerisi: `tr-TR-AhmetNeural` (erkek) / `tr-TR-EmelNeural` (kadın).

```bash
# pip install edge-tts
# Hazır düz metin: docs/video/seslendirme-metni.txt (411 kelime, sahne başlıkları yok)

edge-tts --file docs/video/seslendirme-metni.txt --voice tr-TR-AhmetNeural \
         --rate=-4% --pitch=-1Hz --write-media video/ses.mp3

# Süre kontrolü — hedef 178–186 sn
ffprobe -v error -show_entries format=duration -of csv=p=0 video/ses.mp3
```

> 186'yı geçerse `--rate=+2%`, 175'in altındaysa `--rate=-7%` ile yeniden üretin.
> Seslendirmeyi kendiniz yapacaksanız SSML'e gerek yok; Bölüm 1'deki tabloyu izleyin.

SSML kullanmak isterseniz (vurgu kontrolü için):

```xml
<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis"
       xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="tr-TR">
  <voice name="tr-TR-AhmetNeural">
    <mstts:express-as style="newscast-casual" styledegree="1.1">
      <prosody rate="-4%" pitch="-1st">
        <!-- video-metni.md içeriğini buraya, paragraflar arasına
             <break time="750ms"/> koyarak yerleştirin -->
      </prosody>
    </mstts:express-as>
  </voice>
</speak>
```

---

## 5. Birleştirme (ffmpeg)

```bash
mkdir -p video/clips
# R1.mp4 R2.mp4 R3.mp4 R4.mp4 dosyalarını buraya koyun

cat > video/clips/list.txt <<'EOF'
file 'R1.mp4'
file 'R2.mp4'
file 'R3.mp4'
file 'R4.mp4'
EOF

# Görüntü: 1920x1080'e normalize et, sabit fps
ffmpeg -f concat -safe 0 -i video/clips/list.txt \
       -vf "scale=1920:1080:force_original_aspect_ratio=decrease,\
pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30" \
       -c:v libx264 -crf 18 -pix_fmt yuv420p video/goruntu.mp4

# Ses + görüntü + altyazı yakma (opsiyonel; YouTube'a ayrıca .srt yükleyin)
ffmpeg -i video/goruntu.mp4 -i video/ses.mp3 \
       -c:v copy -c:a aac -b:a 192k -shortest video/MARS_tanitim.mp4
```

**Son kontrol:**
```bash
ffprobe -v error -show_entries format=duration -of csv=p=0 video/MARS_tanitim.mp4
# 180–190 sn aralığında olmalı (ses 3:03 + görüntü kuyruğu)
```

---

## 6. Altyazı

`docs/video/MARS_tanitim.srt` — 43 künye, her biri ≈4 sn, satır genişliği
okunabilirlik sınırında. YouTube/Teams'de otomatik altyazı yerine **bunu** yükleyin.

Zamanlar `edge-tts` çıktısıyla uyumludur (aynı kelime/sn hızı varsayımı).
Kendiniz seslendirirseniz, gerçek süreye göre SRT'yi yeniden üretmek için
`scripts/build_video_script.py` içindeki `WPS` değerini kendi hızınıza göre ayarlayın.
