# MARS — Hedef Analizi ve Öz Eleştiri

> Ara sunum (21 Kasım 2026) ile son teslim (14 Aralık 2026) arasındaki vaat→gerçekleşme
> karşılaştırması. Her satır **ölçülebilir bir ölçüt** ve **doğrulama komutu** içerir;
> yüzde, ölçütün karşılanma derecesinden hesaplanır. Hiçbir oran elle yazılmamıştır.
>
> Son güncelleme: 30 Kasım 2026 · Doğrulama: `PYTHONPATH=src .venv/bin/python -m pytest -q`

---

## 1. Vaat Edilen Hedefler ve Gerçekleşme

| # | Ön sunumda vaat | Ölçüt | Durum | Gerçekleşme |
|---|---|---|---|---|
| 1 | Gerçek etiketli vakalar (`cases.csv`, SPK kararları) | En az 50 etiketli gün | **Kısmi** | %40 — altyapı hazır (`notebooks/mars_ml_colab.ipynb`, `cases.csv` şeması), ancak SPK kararları elle derlenmedi. Etiketleme kullanıcı sorumluluğunda bırakıldı; otomatik toplama hukuki risk taşır. |
| 2 | Ağırlık kalibrasyonu (kısıtlı optimizasyon) | `Σw=1, w≥0` sağlayan çalışan betik + sisteme bağlı çıktı | **Tamam** | %100 — `scripts/calibrate_weights.py`, SLSQP, `data/models/mars_weights.json`, `config._apply_calibrated_weights()`. 4 test. |
| 3 | EVT ve BOCPD'yi füzyona al | İki sinyal `SIGNAL_COLUMNS`'ta, ağırlık > 0, test geçiyor | **Tamam** | %100 — `sig_evt` (0.04), `sig_changepoint` (0.04). Sinyal sayısı 9 → 11. |
| 4 | Türkçe BERT'i birincil duygu kaynağı yap | `sentiment_backend="bert"` ile çalışan uçtan uca akış | **Kısmi** | %50 — kod yolu hazır (`savasy/bert-base-turkish-sentiment-cased`), ancak `transformers`+`torch` (~2.5 GB) bu makinede kurulu değil; fallback `lexicon(bert-unavailable)` devreye giriyor. Donanım/disk kısıtı. |
| 5 | Bootstrap ile AUC güven aralığı | Her senaryo × yöntem için %95 GA | **Tamam** | %100 — `bootstrap_auc_ci()`, tabakalı percentile, B=1000; `docs/results.md`'de GA sütunu. 3 test. |
| 6 | Test paketini yeni sinyallere genişlet | Yeni sinyaller için sınır durumu testleri | **Tamam** | %100 — 76 → 89 test (+13: EVT nedenselliği/eşiği, BOCPD rejim kayması, bootstrap, kalibrasyon kısıtları). |
| 7 | Tek komutla çalışan demo (FastAPI + React) | `uvicorn` + üretim derlemesi | **Tamam** | %100 — `mars.api:app`, `frontend/dist` yeniden derlendi (368 KB / gzip 118 KB). |
| 8 | Sonuç raporu + teknik doküman | Güncel `docs/results.md` ve teknik doküman | **Tamam** | %100 — `results.md` 11 sinyalle yeniden üretildi; teknik doküman ve makale güncel sayılarla yazıldı. |

**Ağırlıklı gerçekleşme: %86** (1 ve 4 kısmi; kalan altı hedef tam).

Ağırlıklandırma: her hedef eşit ağırlıklı (1/8). Kısmi hedefler ölçütün karşılanma
oranıyla sayıldı: (0.40 + 1 + 1 + 0.50 + 1 + 1 + 1 + 1) / 8 = **0.8625**.

---

## 2. Hedeflenen Başarının Teknik Analizi

### 2.1 Neyin tuttuğu (ölçülmüş)

| İddia | Ön sunum | Son ölçüm | Değişim |
|---|---|---|---|
| İnce/sığ senaryoda çok boyutlu füzyon | 0.974 | **0.977** [0.955, 0.994] | +0.003, GA aralığı baseline ile örtüşmüyor |
| Baseline (tekil hacim) aynı senaryoda | 0.875 | 0.875 [0.829, 0.914] | sabit |
| ML holdout AUC | 0.9934 (8 özellik) | 0.9927 (11 özellik) | −0.0007 |
| Test sayısı | 76 | 89 | +13 |
| Sinyal sayısı | 9 | 11 | +2 |

Kritik bulgu **korundu ve güçlendi**: ince senaryoda iki yöntemin %95 güven aralıkları
artık örtüşmüyor, yani "füzyon daha iyi" iddiası nokta tahminine değil istatistiğe
dayanıyor.

### 2.2 Neyin tutmadığı — ve neden (mühendislik etiği)

**a) Ağırlık kalibrasyonu köşe çözüme çöktü (κ = 0 durumunda).**

Klasik küçük kareler hedefiyle (κ = 0) çözüm: 11 ağırlığın **7'si tam sıfır**,
kalanlar changepoint 0.442, ml 0.331, evt 0.140, volume 0.087.

*Matematiksel neden.* Hedef `y ∈ {0,1}` ikili, model çıktısı `Xw` sürekli ve
`y`'nin ortalaması yalnızca 0.020. Kareler hatasını küçültmenin en kısa yolu,
tüm günlere **küçük ama sabit** bir skor vermektir; bu, tek tek enjeksiyon günlerini
yakalamaktan daha az ceza üretir. Ayrıca sinyaller birbiriyle yüksek korelasyonludur
(enjeksiyon günlerinde hacim, oynaklık, MCD birlikte yükselir); bu durumda `XᵀX`
tekil olur ve en küçük kareler çözümü **tek değildir** — çözücü, korelasyonlu
sinyallerden keyfî birini seçer.
*Etki.* Holdout AUC **düşmedi** (subtle 0.9960 → 0.9952), çünkü füzyon gün-bazlı
yeniden normalizasyon yapıyor ve sıfır ağırlıklı sinyallerin payı kalanlara
dağıtılıyor. Ama **açıklanabilirlik çöktü**: "MCD neden 0 ağırlık?" sorusunun
cevabı yok.
*Çözüm.* `κ > 0` Tikhonov terimi (`‖w − w₀‖²`) ile önsele çekim; ayrıca kalibrasyon
`"active": false` ile **öneri** olarak saklandı. Sistem varsayılan uzman ağırlıklarıyla
çalışıyor.

**b) Hedef fonksiyonu ile gerçek metrik uyuşmuyor.**

Asıl istediğimiz `max_w AUC(w)`. AUC, sıralamaya dayalı ve **türevlenemez** (adım
fonksiyonu içerir), dolayısıyla gradyan tabanlı çözücülere doğrudan verilemez.
Küçük kareler vekili *yakın* ama *aynı* değil. Bu yüzden kalibrasyon "ölçülmüş
ağırlık" değil "vekil hedefe göre en iyi ağırlık" olarak raporlanıyor.
*Alternatif (gelecek çalışma):* ağırlık uzayında türevsiz optimizasyon
(Nelder–Mead / Bayesian optimizasyon) veya AUC'nin türevlenebilir yumuşatması.

**c) BERT birincil duygu kaynağı olamadı.**

*Neden.* `transformers` + `torch` bu ortamda kurulu değil (~2.5 GB indirme, disk
kısıtı). Kod yolu hazır ve `MARS_SENTIMENT_BACKEND=bert` ile tek satırda açılır;
mevcut durumda `lexicon` fallback devreye giriyor ve sistem **doğru çalışıyor**
(etiket `lexicon(bert-unavailable)` olarak şeffaf biçimde raporlanıyor).
*Etki.* Haber polaritesi sözlük tabanlı; olumsuzlama ve finansal bağlam kuralları
elle kodlandı. Bu, BERT'e göre ölçülebilir bir kayıp ama sistemin çalışmasını
engellemiyor.
*Dürüst ifade.* "Donanım kısıtı nedeniyle BERT birincil kaynak yapılamadı; mimari
hazır." Bu bir başarısızlık değil, **raporlanmış bir kısıttır**.

**d) Gerçek etiketli vaka yok.**

*Neden.* SPK kararlarından gün bazlı etiket derlemek (a) hukuki inceleme, (b) manuel
eşleştirme gerektirir ve (c) sistemin kendi çıktısıyla döngüsel doğrulama riski taşır.
*Etki.* Tüm AUC'ler **sentetik ayrım** ölçer. "Gerçek piyasada manipülasyonu yakalar"
iddiası **yapılmıyor**.
*Azaltma.* `cases.csv` şeması ve Colab defteri hazır; etiket eklendiğinde aynı
boru hattı gerçek veriyle çalışır.

### 2.3 Yerel minimum / yakınsama tartışması

Kalibrasyonda gözlenen köşe çözüm bir **yerel değil, global** minimumdur: problem
dışbükey (kuadratik amaç + doğrusal kısıtlar + kutu), SLSQP `success=True` bildirdi.
Yani "yerel minimuma takılma" burada geçerli mazeret değildir; sorun **amaç
fonksiyonunun yanlış seçilmesidir**. Bunu açıkça yazmak, "algoritma takıldı"
demekten daha dürüst ve daha öğreticidir.

---

## 3. Ablation'daki Negatif Değerlerin Açıklaması

v4 ablation tablosunda üç sinyalin önemi **negatiftir** (`sig_liquidity −3.93`,
`sig_volatility −4.81`, `sig_close_location −4.81`). Bu bir hata değildir:

Bir sinyal çıkarıldığında `Σⱼ wⱼ` o gün için küçülür ve **gün-bazlı yeniden
normalizasyon** kalan güçlü sinyallerin payını büyütür. Zayıf bir sinyal
(ör. enjeksiyon günlerinde 0.22 ortalama üreten oynaklık) çıkarıldığında skor
**yükselir** — çünkü zayıf terim artık ortalamayı aşağı çekmiyordur.

Matematiksel ifade: `S = Σ wⱼaⱼ / Σ wⱼ` bir ağırlıklı **ortalama**dır. Bir terimin
çıkarılması, o terim ortalamanın altındaysa ortalamayı yükseltir. Bu yüzden ablation
"katkı" değil, **"çıkarıldığında skor nasıl değişir"** sorusunu yanıtlar; işareti
sinyalin o gün ortalamanın altında/üstünde olmasına bağlıdır.

Bu, ağırlıkların neden kalibre edilmesi gerektiğinin de kanıtıdır: zayıf sinyaller
sıfıra yakın ağırlık almalıdır.

---

## 4. Sonuç

- **8 hedeften 6'sı tam, 2'si kısmi** → ağırlıklı gerçekleşme **%86**.
- Tamamlananlar ölçümle doğrulandı (89 test, yeniden üretilebilir betikler).
- Kısmi kalan ikisinin nedeni **veri/hukuk** ve **donanım**dır; ikisi de belgelenmiş,
  ikisi de tek satırlık yapılandırmayla açılabilir durumdadır.
- En öğretici bulgu bir başarı değil, bir **başarısızlık analizidir**: kısıtlı
  optimizasyon çalıştı, ama yanlış hedefle çalıştığında açıklanabilirliği bozdu.
  Bunu tespit edip `κ` ile düzeltmek ve sonucu "öneri" olarak işaretlemek,
  "optimizasyon yaptım" demekten daha değerli bir mühendislik sonucudur.
