# Kendi Sesinizle Seslendirme — Kayıt Kılavuzu

**Mevcut teslim (`video/MARS_tanitim.mp4`, 3:11) sizin kendi ses kayıtlarınızla
üretildi.** Yapay ses kullanılmıyor. Bu dosya iki şeyi verir: **metin** ve
**kaydın videoya nasıl oturacağı**.

Kritik nokta: **videoyu elle kurgulamanız gerekmiyor.** Betik süreleri
`ffprobe` ile ölçüp sahne geçişlerini ve ekran eylemlerini yeniden zamanlıyor.
Ekran eylemleri ayrıca **sesin içindeki işaretlere** bağlı: "tıklıyorum"
dediğiniz anda tıklama oluyor.

İki kayıt yolu var:

| Yol | Ne zaman | Komut |
|---|---|---|
| **Tek parça kayıt** (mevcut sürüm) | Telefonla / WhatsApp ile baştan sona okuyun | `scripts/align_user_audio.py` |
| **13 ayrı dosya** | Her sahneyi ayrı take olarak kaydedin | `scripts/build_demo_script.py --audio-dir` |

---

## 0. Tek parça kayıt (mevcut sürümün yolu)

WhatsApp `.m4a` gibi tek bir dosyayı sahnelere betik böler:

```bash
# 1) Transkript + sahne sınırları + cue'lar
.venv/bin/python scripts/align_user_audio.py --audio-dir kayit/ --out docs/video/demo

# 2) Zamanlama (kendi sesiniz varsa TTS hiç çalışmaz)
.venv/bin/python scripts/build_demo_script.py --audio-dir docs/video/demo --target 190

# 3) Canlı kayıt + kurgu + müzik
.venv/bin/python scripts/record_demo.py
```

`align_user_audio.py` şunu yapar:

1. Whisper **`small`** + `word_timestamps` ile kelime kelime transkript çıkarır
   (16 kHz kopyadan — **Silero VAD 16 kHz ister**, 48 kHz verilirse sessizce
   0 segment döner).
2. Transkripti senaryoya `difflib` ile hizalar. **Sayı içeren kelimeler
   ("28.000", "%9,5") eşleştirmede atlanır**, yoksa sınırlar kayar.
3. Her sahne sınırını komşu konuşma aralıkları arasındaki **en uzun
   sessizliğe** oturtur; kesimi 48 kHz kopyadan yapar.
4. `PAD_HEAD=0.32` — kelime damgasının ~0,3 sn gecikmesini telafi eder.
5. Sahne içi işaret oranlarını (`cue_ratio`) ve KPI vurgu sıralarını
   (`kpi_marks`) ölçüp `_cues.json`'a yazar.

Doğrulama: 13/13 kesim doğru başlangıç (whisper `small` ile yeniden dinlenerek).

> Kayıt temiz değilse (gürültü, uzun duraklamalar, cümle tekrarı) hizalama
> şaşabilir. O durumda 13 ayrı dosya yolu daha güvenli.

---

## 1. Kayıt — 13 ayrı dosya

Her sahneyi **ayrı ayrı** kaydedin. Sahne sınırları videodaki ekran
değişimleridir; aralarında ~1,7 sn nefes payı var.

| Dosya adı | Sahne | Hedef süre | Kelime |
|---|---|---|---|
| `beat_00_kanca.wav` | Kanca | 8 sn | 23 |
| `beat_01_esik-mat.wav` | Eşiğin matematiği | 14 sn | 38 |
| `beat_02_esik-sonuc.wav` | Eşiğin bedeli | 11 sn | 28 |
| `beat_03_tarama.wav` | Sepet taraması | 18 sn | 50 |
| `beat_04_sec.wav` | Satırı seç | 10 sn | 21 |
| `beat_05_gerekce.wav` | Gerekçe | 17 sn | 42 |
| `beat_06_grafik.wav` | Zaman içinde | 14 sn | 40 |
| `beat_07_sinyal.wav` | Sinyal katkısı | 16 sn | 41 |
| `beat_08_yorum.wav` | Sade dil | 14 sn | 33 |
| `beat_09_gerekceler.wav` | Denetlenebilir gerekçe | 14 sn | 41 |
| `beat_10_haber.wav` | Haber katmanı | 15 sn | 38 |
| `beat_11_ayar.wav` | Şeffaflık | 13 sn | 30 |
| `beat_12_kapanis.wav` | Kapanış | 8 sn | 15 |

**Biçim:** WAV (mono, 48 kHz) en iyisi. MP3 / M4A / AIFF / FLAC de kabul edilir.
**Adlandırma önemli** — betik dosyaları bu adlardan bulur. Sadece sahne
numarası ya da sadece `kanca.wav` değil, tam olarak `beat_00_kanca.wav`.

> Hedef süreler **zorunlu değil**. ±%15 sapma sorun değil; betik yeniden
> zamanlıyor. Yalnızca çok hızlı okursanız (ör. sahnelerin yarısı) ekran
> eylemleri sıkışır, çok yavaş okursanız (ör. 2 katı) video uzar — teknik
> olarak çalışır ama tempo bozulur.

---

## 2. Metin

### `beat_00_kanca.wav` — 8 sn
Bir hisse senedi bir günde yüzde dokuz buçuk yükseldi. Bu bir haber midir, sığ bir tahtanın tesadüfü müdür, yoksa fiyatı birileri mi yönlendiriyor?

### `beat_01_esik-mat.wav` — 14 sn
Aynı gözlem, üç tamamen farklı hikâye; ve üçü aynı müdahaleyi gerektirmez. Klasik yaklaşım tek bir eşiğe bakar: hacim sınırı geçtiyse alarm ver. Ama getiriler kalın kuyrukludur: Gauss varsayımıyla binde bir görülen bir hareket, gerçek dağılımda yüzde ikide görülür.

### `beat_02_esik-sonuc.wav` — 11 sn
Yirmi sekiz bin gözlemde bu, otuz dokuz uyarı yerine beş yüz yetmiş altı uyarı demek. Yani analistin inceleyemeyeceği kadar çok yanlış pozitif. Ve yanlış pozitif doğrudan operasyonel maliyettir.

### `beat_03_tarama.wav` — 18 sn
MARS bu yüzden tek eşikle değil, on bir sinyalin kanıt birleştirmesiyle çalışıyor. On bir sinyal, dört aile: sağlam istatistik, geometri, finansal model ve öğrenme. Karşınızda canlı tarama: elli iki hisse, son işlem günü için tek tek puanlandı ve şüphe skoruna göre sıralandı. Her satır, on bir sinyalin o günkü birleşimi.

### `beat_04_sec.wav` — 10 sn
En üstteki satır, yüzde dokuz buçuk yükselen IEYHO. Skoru yetmiş üç; yüksek. Tahta bağlamı sığ, likidite önseli yetmiş altı. Satıra tıklıyorum.

### `beat_05_gerekce.wav` — 17 sn
Sistem bizi doğrudan gerekçeye götürüyor. Şüphe skoru yetmiş üç, veri güveni yüzde yüz. Günlük getiri yüzde dokuz buçuk; endekse göre fazlası artı yüzde on virgül altı. Yani hareket piyasadan değil, doğrudan hissenin kendisinden geliyor. Haber etkisi birden; skoru düşüren bir açıklama yok.

### `beat_06_grafik.wav` — 14 sn
Altında dokuz yüz yetmiş beş günlük fiyat geçmişi var; turuncu seri, gün gün şüphe skoru. Kesikli çizgiler otuz beş ve altmış beş eşikleri: orta ve yüksek. Grafikte başka bir güne tıkladığımda o günün bütün hesabı açılıyor: skor, bileşenler ve gerekçe.

### `beat_07_sinyal.wav` — 16 sn
Skoru en çok artıranlar tek tek listeleniyor. Her çubuk, o sinyalin skora kaç puan eklediğini söylüyor; kalan, açıklanamayan bir kısım yok. İşlem hacmine tıklıyorum: bugünkü hacim, son altmış günün normalinin on dokuz virgül sekiz adım üstünde. Bu bir tahmin değil, ölçüm.

### `beat_08_yorum.wav` — 14 sn
Aynı günü sade Türkçeyle de okuyabilirsiniz. Yapay zekâ yorumu, istatistik bilmeyen biri için yazılıyor; ama sayıların hepsi aynı hesaptan geliyor. Yorum değişse bile gerekçeler aynı kurallarla üretiliyor; model kapalıysa kural motoru devreye giriyor.

### `beat_09_gerekceler.wav` — 14 sn
Aşağıda her sinyal için üç şey yazıyor: neyi ölçtüğü, o gün tam olarak ne olduğu ve skora kaç puan eklediği. Hangi sinyalin kaç puan verdiği tek bir toplama denklemiyle kapanıyor. Bunu istatistik bilmeyen biri okuyabilir; bilen biri koddan satır satır doğrulayabilir.

### `beat_10_haber.wav` — 15 sn
Haber akışı ayrı bir katman. Yalnızca borsa ve ekonomi haberleri geçiyor; magazin, spor ve genel siyaset eleniyor. Skoru açıklayan doğrulanmış bir haber varsa skor düşürülür; açıklayan haber yoksa belirsizlik skorda kalır. Sistem bu yüzden haberin kaynağını da tartıyor.

### `beat_11_ayar.wav` — 13 sn
Bütün ağırlıklar, eşikler ve pencereler açık. Hiçbir sayı sihirli değil: her parametre ekrandan değiştirilebilir, her hesap koddan satır satır doğrulanabilir. Açıklanabilirlik sonradan eklenen bir katman değil; skorun tanımının doğal sonucu.

### `beat_12_kapanis.wav` — 8 sn
On bir sinyal. Tek skor, tam açıklama. MARS. Skor bir kanıt değil, bir şüphe endeksidir.

---

## 3. Videoya yerleştirme

```bash
# Kayıtları bir dizine koyun, ör. kayit/
ls kayit/            # beat_00_kanca.wav … beat_12_kapanis.wav

# API + arayüz ayakta olmalı.
# MARS_ASOF_DATE ÖNEMLİ: metin belirli sayıları söylüyor (73/100, %9,52,
# +10,67). Bu ayar olmadan canlı sistem "son işlem günü"nü gösterir ve veri
# ilerledikçe ekranda başka sayılar çıkar — anlatımla çelişir.
MARS_ASOF_DATE=2026-12-01 PYTHONPATH=src .venv/bin/uvicorn mars.api:app --port 8010 &
cd frontend && npx vite build && npx vite preview --port 4173 &
cd ..

# 1) Süreleri ölç, zamanlamayı sizin sesinize göre yeniden kur
.venv/bin/python scripts/build_demo_script.py --audio-dir kayit/

# 2) Canlı ekran kaydı + kurgu (video artık sizin temponuzda)
.venv/bin/python scripts/record_demo.py

# 3) Sonucu teslim konumuna al
cp /private/var/folders/*/T/mars-demo/MARS_tanitim.mp4 video/MARS_tanitim.mp4
```

1. adımın çıktısı doğrudan zamanlamadır:

```
kendi sesiniz kullanilacak: 13 dosya · kayit/
kelime    : 440
ses hizi  : 2.41 kelime/sn
sure      : 3:05 (185.0 sn)
```

Ses hızı 2,3–2,8 kelime/sn aralığındaysa tempo doğal. Altındaysa biraz
hızlı, üstündeyse biraz yavaş okumuşsunuz demektir — metni değiştirmek
gerekmez, sadece okuma hızı.

---

## 4. Kayıt kalitesi — kısa kontrol listesi

- **Mikrofon mesafesi** 15–20 cm, ağzın hafif yanında (patlamaları önler).
- **Oda** yumuşak yüzeyli olsun (perde, halı, kıyafet). Yansımalı odada
  ("yankı") ses amatör durur.
- **Tepe seviye** −6 dB civarında kalsın; kırpma (clipping) olmasın.
  Kaydettikten sonra kontrol:
  `ffmpeg -hide_banner -i kayit/beat_00_kanca.wav -af volumedetect -f null -`
  → `max_volume` −3 dB'den yüksekse o take'i tekrarlayın.
- **Her sahne başında 1 sn sessizlik** bırakın; kırparken nefes payı olur.
  Betik bunu videoda otomatik kısaltmaz, sadece konuşmanın başını hizalar.
- **Tek take'te tek sahne.** Cümle ortasında durup devam ederseniz cümle
  baştan okunmalı — aksi halde ton kırılır.
- **Mastering gerekmiyor:** betik konuşmayı `loudnorm -16 LUFS` + 70 Hz
  highpass ile mastarlıyor. Kaydı olduğu gibi bırakın.
- **Gürültü temizliği** yapmayın; `loudnorm` zaten seviyeyi normalize eder,
  agresif denoise sesi metalik yapar.

---

## 5. Okuma notları

- **Sayılar kelimeyle yazıldı**: "73" değil *yetmiş üç*, "%9,52" değil
  *yüzde dokuz buçuk*. Metne bakarak okuyun; rakam çevirmeyin.
- **Ölçüm bildiren sayılarda hafif vurgu**: *yüzde dokuz buçuk*, *yetmiş üç*,
  *on dokuz virgül sekiz*. Bağlaçlarda ("ama", "yani", "ve") düz okuma.
- **Sahne geçişlerinde durun.** Son cümleyi bitirdikten sonra 1–1,5 sn
  bekleyin; video orada ekran değiştiriyor.
- **Ton**: iddialı değil, ölçülü. Video kanıt sunmuyor, yöntem gösteriyor.
  Son cümle (*"bir kanıt değil, bir şüphe endeksidir"*) bilinçli olarak
  yumuşak kalmalı — sunumun en güçlü anı bu.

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

## Fon müziği

Parça: `video/muzik/arkafon.mp3` — "Ambient Light Background Corporate",
331music, Pixabay Content License (ticari kullanım serbest, atıf gerekmiyor).
Lisans kaydı `video/muzik/LISANS.md`.

`record_demo.py` müziği şu sırayla arar: `mars-demo/muzik.wav` →
**`video/muzik/arkafon.mp3`** (depoda, başka makinede de üretilebilir) →
müzik yok. Kapatmak için `MARS_NO_MUSIC=1`.

Miks üç kez yanlış yapıldı, ölçümle düzeltildi:

1. **`loudnorm` tüm karışıma uygulanmamalı.** Uygulandığında müzik konuşmayı
   bastırdı (boşluk RMS 0,197 > konuşma 0,162). Artık **yalnızca konuşma**
   mastarlanıyor; müzik RMS ölçümüyle konuşmanın 18 dB altına ayarlanıyor.
2. **`sidechaincompress` çıkışı sidechain süresine kırpılır** (190 sn ana +
   8 sn sidechain → 8 sn çıktı). Miks ayrık adımlara bölündü, her çıktı `atrim`
   ile sabitlendi.
3. Müzik seviyesi kulakla değil **ölçümle** doğrulandı: boşluklarda −38…−45 dB,
   konuşmada −15…−16 dB (≈22 dB fark).

---

## Not: metni değiştirirseniz

Tek kaynak `scripts/build_demo_script.py` içindeki `BEATS` listesidir.
Metni orada değiştirip `--audio-dir` olmadan çalıştırırsanız yapay ses
yeniden üretilir. Kendi sesinizle okuyacaksanız metni **önce** değiştirin,
**sonra** kaydedin: betik metnin parmak izini (`sha`) tutuyor, metin
değişince eski kaydı geçersiz sayıyor.

---

## Neden `MARS_ASOF_DATE` şart?

Metin somut sayılar söylüyor: **73/100**, **%9,52**, **+%10,67**, **sığ tahta**,
**19,8 adım**. Bunlar IEYHO hissesinin **1 Aralık 2026** gününe ait.

Canlı sistem her açılışta "son işlem günü"nü gösterir. Bir gün sonra yeni veri
geldiğinde ekranda aynı hissenin **başka** sayıları çıkar — kayıt sırasında
tam olarak bu oldu: anlatım "yetmiş üç" derken ekran **51/100** gösterdi.
Veri iki gün ilerlediğinde skor 73'ten 51'e düştü; ne anlatım ne ekran
yanlıştı, sadece farklı günleri gösteriyorlardı.

`MARS_ASOF_DATE=2026-12-01` analizi o günde dondurur. Ölçüm:

| | Anlatımdaki | `MARS_ASOF_DATE` ile |
|---|---|---|
| Son gün | 2026-12-01 | 2026-12-01 ✅ |
| Şüphe skoru | yetmiş üç | **72,92** ✅ |
| Günlük getiri | %9,5 | **%9,52** ✅ |
| Endeks fazlası | +%10,6 | **+%10,67** ✅ |
| Tahta | sığ | **sığ (önsel 0,76)** ✅ |

**Metni değiştirirseniz** (yeni sayılar söylerseniz) `MARS_ASOF_DATE`'i o güne
göre ayarlayın; sayıların hangi günden geldiğini
`/api/analyze?ticker=IEYHO.IS` çıktısından doğrulayabilirsiniz.
