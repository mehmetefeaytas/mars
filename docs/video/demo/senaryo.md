# MARS canlı demo — sahne senaryosu

*Bu dosya `scripts/build_demo_script.py` tarafından üretilir.*

**Toplam 445 kelime · 3:03 · ölçülen 2.56 kelime/sn**

| # | Sahne | Medya | Eylem | Süre | Ses başlangıcı |
|---|---|---|---|---|---|
| 1 | Kanca | title | `idle` | 8.1 sn | 0.7 sn |
| 2 | Eşiğin matematiği | threshold | `prepare_screener` | 14.2 sn | 9.5 sn |
| 3 | Eşiğin bedeli | app | `table_scan` | 10.9 sn | 24.4 sn |
| 4 | Sepet taraması | app | `screener_tour` | 21.1 sn | 35.8 sn |
| 5 | Satırı seç | app | `click_top_row` | 9.9 sn | 57.6 sn |
| 6 | Gerekçe | app | `spot_kpis` | 17.0 sn | 68.3 sn |
| 7 | Zaman içinde | app | `chart_click` | 13.6 sn | 85.9 sn |
| 8 | Sinyal katkısı | app | `signals_click` | 15.6 sn | 100.2 sn |
| 9 | Sade dil | app | `explain_llm` | 13.6 sn | 116.5 sn |
| 10 | Denetlenebilir gerekçe | app | `explain_reasons` | 14.0 sn | 130.8 sn |
| 11 | Haber katmanı | app | `news_browse` | 15.4 sn | 145.5 sn |
| 12 | Şeffaflık | app | `settings_spot` | 13.1 sn | 161.6 sn |
| 13 | Kapanış | closing | `idle` | 7.7 sn | 175.4 sn |

---

### 1. Kanca

> Bir hisse senedi bir günde yüzde dokuz buçuk yükseldi. Bu bir haber midir, sığ bir tahtanın tesadüfü müdür, yoksa fiyatı birileri mi yönlendiriyor?

### 2. Eşiğin matematiği

> Aynı gözlem, üç tamamen farklı hikâye; ve üçü aynı müdahaleyi gerektirmez. Klasik yaklaşım tek bir eşiğe bakar: hacim sınırı geçtiyse alarm ver. Ama getiriler kalın kuyrukludur: Gauss varsayımıyla binde bir görülen bir hareket, gerçek dağılımda yüzde ikide görülür.

### 3. Eşiğin bedeli

> Yirmi sekiz bin gözlemde bu, otuz dokuz uyarı yerine beş yüz yetmiş altı uyarı demek. Yani analistin inceleyemeyeceği kadar çok yanlış pozitif. Ve yanlış pozitif doğrudan operasyonel maliyettir.

### 4. Sepet taraması

> Yanlış pozitif doğrudan operasyonel maliyettir. MARS bu yüzden tek eşikle değil, on bir sinyalin kanıt birleştirmesiyle çalışıyor. On bir sinyal, dört aile: sağlam istatistik, geometri, finansal model ve öğrenme. Karşınızda canlı tarama: elli iki hisse, son işlem günü için tek tek puanlandı ve şüphe skoruna göre sıralandı. Her satır, on bir sinyalin o günkü birleşimi.

### 5. Satırı seç

> En üstteki satır, yüzde dokuz buçuk yükselen IEYHO. Skoru yetmiş üç; yüksek. Tahta bağlamı sığ, likidite önseli yetmiş altı. Satıra tıklıyorum.

### 6. Gerekçe

> Sistem bizi doğrudan gerekçeye götürüyor. Şüphe skoru yetmiş üç, veri güveni yüzde yüz. Günlük getiri yüzde dokuz buçuk; endekse göre fazlası artı yüzde on virgül altı. Yani hareket piyasadan değil, doğrudan hissenin kendisinden geliyor. Haber etkisi birden; skoru düşüren bir açıklama yok.

### 7. Zaman içinde

> Altında dokuz yüz yetmiş beş günlük fiyat geçmişi var; turuncu seri, gün gün şüphe skoru. Kesikli çizgiler otuz beş ve altmış beş eşikleri: orta ve yüksek. Grafikte başka bir güne tıkladığımda o günün bütün hesabı açılıyor: skor, bileşenler ve gerekçe.

### 8. Sinyal katkısı

> Skoru en çok artıranlar tek tek listeleniyor. Her çubuk, o sinyalin skora kaç puan eklediğini söylüyor; kalan, açıklanamayan bir kısım yok. İşlem hacmine tıklıyorum: bugünkü hacim, son altmış günün normalinin on dokuz virgül sekiz adım üstünde. Bu bir tahmin değil, ölçüm.

### 9. Sade dil

> Aynı günü sade Türkçeyle de okuyabilirsiniz. Yapay zekâ yorumu, istatistik bilmeyen biri için yazılıyor; ama sayıların hepsi aynı hesaptan geliyor. Yorum değişse bile gerekçeler aynı kurallarla üretiliyor; model kapalıysa kural motoru devreye giriyor.

### 10. Denetlenebilir gerekçe

> Aşağıda her sinyal için üç şey yazıyor: neyi ölçtüğü, o gün tam olarak ne olduğu ve skora kaç puan eklediği. Hangi sinyalin kaç puan verdiği tek bir toplama denklemiyle kapanıyor. Bunu istatistik bilmeyen biri okuyabilir; bilen biri koddan satır satır doğrulayabilir.

### 11. Haber katmanı

> Haber akışı ayrı bir katman. Yalnızca borsa ve ekonomi haberleri geçiyor; magazin, spor ve genel siyaset eleniyor. Skoru açıklayan doğrulanmış bir haber varsa skor düşürülür; açıklayan haber yoksa belirsizlik skorda kalır. Sistem bu yüzden haberin kaynağını da tartıyor.

### 12. Şeffaflık

> Bütün ağırlıklar, eşikler ve pencereler açık. Hiçbir sayı sihirli değil: her parametre ekrandan değiştirilebilir, her hesap koddan satır satır doğrulanabilir. Açıklanabilirlik sonradan eklenen bir katman değil; skorun tanımının doğal sonucu.

### 13. Kapanış

> On bir sinyal. Tek skor, tam açıklama. MARS. Skor bir kanıt değil, bir şüphe endeksidir.
