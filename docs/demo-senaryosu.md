# MARS — 5 Dakikalık Canlı Demo Senaryosu

> Sunum bittikten sonra kesintisiz açılacak. Hazırlık kontrol listesi en altta.
> Hedef: izleyicinin **"bu çalışıyor ve açıklanabilir"** cümlesini kurduğu 5 dakika.

---

## 0. Ön koşullar (sunumdan 15 dakika önce)

```bash
# 1) Backend
cd ~/Library/Mobile\ Documents/com~apple~CloudDocs/mars
PYTHONPATH=src .venv/bin/uvicorn mars.api:app --port 8010

# 2) Tarayıcıda: http://localhost:8010
#    (frontend/dist üretim derlemesi API üzerinden servis edilir)
```

| Kontrol | Beklenen | Değilse |
|---|---|---|
| `curl -s localhost:8010/api/health` | `{"status":"ok"}` | Backend ayakta değil, komutu tekrar çalıştır |
| `/api/meta` → `signals.count` | **11** | Eski derleme/eski süreç: backend'i yeniden başlat |
| `/api/meta` → `weights_source` | `default` | `calibrated` ise `data/models/mars_weights.json` içindeki `"active": true` kaldırılmalı |
| Ekran | 1440×900, tarayıcı %100 zoom | Projeksiyonda yazılar küçük kalır |
| Bildirimler | Kapalı (Odak Modu açık) | — |
| Ağ | Yedek olarak açık | Bağlantı yoksa Parquet önbelleği kullanılır, bu yüzden demo yine çalışır |

> **Yedek plan:** İnternet ya da canlı veri çökerse sistem `data/raw` Parquet
> önbelleğinden çalışır. Demo sırasında bunu söylemek, güveni artıran bir cümledir:
> *"Ağ olmasa da çalışıyor, çünkü önbellek kapsam-farkındalıklı."*

---

## 1. Açılış — Şüpheli Hisseler (0:00 – 1:10)

**Tıkla:** sol menü → 🔍 **Şüpheli Hisseler**

**Söyle:**
> "52 hisse, tek tıkla. Bu tablo tek bir göstergeye değil, on bir sinyalin
> ağırlıklı birleşimine göre sıralanıyor. Koyu amber rozet, tahtanın likidite
> sınıfını gösteriyor — puan üretmez, ayardır."

**Gösterilecek 3 şey:**
1. **Sıralama** — en yüksek skorlu hisse en üstte.
2. **Tahta rozeti** — "çok likit" olan bir hissede hacim sinyali kısılmış.
3. **CSV indir** — "Bu tablo dışa aktarılabilir; yani sistem bir ara yüz değil,
   bir veri ürünü."

**Kaçın:** uzun açıklama. Bu ekran 70 saniyeyi geçmemeli.

---

## 2. Hisse Analizi + Açıklanabilirlik (1:10 – 3:10)

**Tıkla:** tablodan **OZATD.IS** satırı → 📊 **Hisse Analizi**

**Söyle:**
> "Bu, 27 Kasım 2026. Skor 54,38. Şimdi asıl soru: **bu 54,38 nereden geliyor?**"

**Gösterilecek sıra (bu sıra önemli — soyuttan somuta):**

1. **Mum grafiği** — "Fiyat, hacim ve şüphe serisi aynı eksende senkron.
   Grafikte şüphe çizgisinin yükseldiği gün, mumun da hareket ettiği gün."

2. **Grafiğe tıkla** — başka bir güne geç. "Grafik bir süs değil: tıkladığım gün
   **aynı formülle yeniden hesaplanıyor**."

3. **Katkı şelalesi** — "Beş terim görüyorsunuz. Toplamları tam olarak skora eşit.
   Kalan, açıklanamayan bir bileşen **yok** — bu bir yaklaşım değil, özdeşlik."

4. **Şelaledeki maddeye tıkla** — açılır. İçinde üç katman var:
   - *Ne demek:* "Endeksten kopma — hisse genel piyasadan ayrıştı mı?"
   - *O gün ne oldu:* gerçek sayı, örn. "Endeks −%2.39 iken hisse +%9.48;
     beklenen −%2.35 → **%+11.83 fazla getiri**."
   - *Kaç puan:* "+12.48 puan."

   **Bu, sunumun en güçlü anı.** Burada dur, sessizlik bırak.

5. **Tahta bağlamı satırına işaret et** — "'Puan üretmez, ayar' etiketiyle
   ayrılmış. Bu şeffaflık: hangi bilgi puan üretiyor, hangisi sadece bağlam."

**Söyle (kapanış cümlesi):**
> "Matematik bilmeyen biri bu ekranı okuyabilir. Ama ölçümün arkasında
> medyan-MAD, MCD ve piyasa modeli var — ve istatistik bilen biri
> bunları kodda tek tek doğrulayabilir."

---

## 3. Yeni Sinyaller — EVT ve BOCPD (3:10 – 3:50)

**Tıkla:** aynı sayfada, şelalede **"Rejim kırılması (BOCPD)"** maddesi

**Söyle:**
> "Bu sinyal **ara sunumda yoktu**. Skorda 4,37 puan üretti. Neden önemli?
> Çünkü tek günlük sıçramaya bakan bir model bunu **tamamen kaçırırdı** —
> bu bir olay değil, kalıcı bir davranış değişimi."

**Tıkla:** ⚙️ **Parametreler**

**Söyle:**
> "On bir ağırlık canlı ayarlanabilir. EVT ve BOCPD burada, 0.04 ağırlıkla.
> Ağırlıkları değiştirip aynı günü yeniden hesaplayabiliriz — skor anında
> güncellenir, çünkü skor tanım gereği doğrusal."

**Kaçın:** ağırlığı gerçekten değiştirme (canlı demoda sürpriz risk).
Sadece **göster**.

---

## 4. Haber Akışı (3:50 – 4:20)

**Tıkla:** 📰 **Haber Akışı**

**Söyle:**
> "BloombergHT ve CNN Türk Ekonomi canlı çekiliyor. Ama magazin/spor haberleri
> filtreleniyor — yalnızca piyasa ve şirket haberleri girer. Her kartta
> **polarite** ve **güvenilirlik** rozeti var."

**Gösterilecek:**
1. Bir haberde kategori rozeti ("hisse" / "piyasa").
2. Güvenilirlik rozeti.
3. **Söyle:** "Doğrulanmış ve hareketle aynı yönde bir haber şüpheyi **%18'e kadar
   düşürür**. Ama bu bir veto değil — sınırlı bir çarpan."

---

## 5. LLM Açıklama (4:20 – 4:45)

**Tıkla:** 🤖 **LLM Açıklama** → gün seç → **Açıkla**

**Söyle:**
> "Her şey sunucu tarafında da açıklanabiliyor. LLM yoksa kural-tabanlı
> gerekçeler devreye girer — yani sistem LLM'e **bağımlı değil**.
> Bu ekran, aynı matematiksel terimleri başka bir okuyucu kitlesi için
> yeniden ifade ediyor."

> ⏱️ **Süre kontrolü:** LLM yanıtı 10 saniyeyi geçerse bekleme. "Model
> düşünüyor" de, 4. slayta dön. Demoda beklemek, sunumu öldürür.

---

## 6. Kapanış cümlesi (4:45 – 5:00)

**Söyle:**
> "Beş dakikada gösterdiğimiz şey: bir skor, on bir sinyal, ve **her puanın
> nereden geldiğinin tam kanıtı**. Skor bir olasılık değil, göreli bir şüphe
> endeksi — ve karar her zaman insanda."

---

## Kriz anı senaryoları

| Durum | Ne yap | Ne söyle |
|---|---|---|
| API yanıt vermiyor | Terminalde backend'i yeniden başlat (5 sn) | "Servisi yeniden başlatıyorum, bu arada formülü anlatayım" |
| Canlı veri çekilemiyor | Panik yok, önbellek devrede | "Önbelleğe düştü — tasarım gereği, ağ olmadan da çalışır" |
| LLM zaman aşımı | Sekmeyi kapat, LLM slaytına dön | "LLM opsiyonel bir katman; kural-tabanlı gerekçeler her zaman var" |
| Grafik boş | Başka bir hisse seç (THYAO.IS) | "Bu hissede veri kapsamı kısa, THYAO'ya geçiyorum" |
| Skor beklediğinden farklı | **Panik yapma** | "Skor veriye göre değişir; bugünkü çıktı bu" — sayıyı savunma |

---

## Demo sonrası

Sunumun **19. slaytı** (Değerlendirme) ile devam. Orada demo'da gördükleri
şelale ile %95 güven aralığı tablosu birbirine bağlanır:

> "Demoda gördüğünüz tek bir günün açıklamasıydı. Şimdi 10 seed üzerinden
> ölçülmüş ayrım gücüne bakıyoruz."
