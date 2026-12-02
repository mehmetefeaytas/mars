# MARS — Video Seslendirme Metni (otomatik üretildi)

> Bu dosya `scripts/build_video_script.py` tarafından üretilir.
> Metni buradan değiştirmeyin; betikteki `SCRIPT` listesini düzenleyip
> yeniden çalıştırın — süre ve altyazı birlikte güncellenir.

**Toplam: 464 kelime · 3:02 · ölçülen hız 2.48 kelime/sn (+40%)**

## Sahne 1 · Kanca
*Görüntü: Baslik karti, ardindan screener*
`0:00 – 0:21` · 54 kelime

> Bir hisse senedi bir günde yüzde dokuz yükseldiğinde, bu bir haber midir, sığ bir tahtanın tesadüfü müdür, yoksa birileri fiyatı mı yönlendiriyor? Aynı gözlem, üç tamamen farklı hikâye. Ve bu üç hikâye aynı müdahaleyi gerektirmez: biri bilgi, biri likidite, biri inceleme konusu. Ve piyasa düzenleyicisinin, analistin, yatırımcının ihtiyacı olan şey tam olarak bu ayrım.

## Sahne 2 · Eşiğin matematiği
*Görüntü: Gauss vs t4, alarm sayaci 39 -> 576*
`0:21 – 0:45` · 62 kelime

> Klasik yaklaşım tek bir göstergeye bakar: hacim şu eşiği geçtiyse alarm ver. Ama finansal getiriler kalın kuyrukludur. Gauss varsayımıyla binde bir görülmesi gereken bir hareket, gerçek dağılımda yüzde ikide görülür. Yirmi sekiz bin gözlemde bu, otuz dokuz uyarı yerine beş yüz yetmiş altı uyarı demektir. Yani analistin inceleyemeyeceği kadar çok yanlış pozitif. Ve yanlış pozitif doğrudan operasyonel maliyettir: analistin inceleyeceği vaka sayısıdır.

## Sahne 3 · Çözüm
*Görüntü: Mimari semasi, hisse analizi*
`0:45 – 1:23` · 95 kelime

> MARS bu sorunu tek bir eşikle değil, on bir sinyalin kanıt birleştirmesiyle çözüyor. Sağlam normalizasyon, kovaryans geometrisi, piyasa modeli artıkları, yalıtım ormanı, likidite ölçütü, kapanış konumu, çok günlük desen, kuyruk aşım olasılığı, rejim kırılması, ve veriden öğrenen bir sınıflandırıcı. Hepsi sıfırla bir arasında ve hepsi aynı yönde: yüksek, daha anormal. Dört aile: sağlam istatistik, geometri, finansal model ve öğrenme. Her sinyal aynı veriden farklı bir soru soruyor: bu değer kendi geçmişine göre uç mu, bu kombinasyon daha önce görüldü mü, piyasa bunu açıklıyor mu? Beş aşama, tek yönlü akış: her aşamanın çıktısı bir sonrakinin girdisi.

## Sahne 4 · Açıklanabilirlik
*Görüntü: Selale, hisse analizi*
`1:23 – 1:56` · 85 kelime

> On bir sinyal tek bir skora dönüşüyor. Ama asıl fark burada: her puan tam olarak bir terime ait. Şelalede gördüğünüz beş çubuk, skorun tamamını oluşturuyor. Kalan, açıklanamayan bir kısım yok. Bir maddeye tıkladığınızda sistem üç şeyi söylüyor: neyi ölçtüğünü, o gün tam olarak ne olduğunu gerçek sayıyla, ve kaç puan eklediğini. Bunu istatistik bilmeyen biri okuyabilir; bilen biri koddan satır satır doğrulayabilir. Açıklanabilirlik sonradan eklenen bir katman değil; skorun tanımının doğal sonucu. Ve bu, sistemi denetlenebilir kılan şey: her puanın hesabı açık, her itiraz izlenebilir.

## Sahne 5 · Sonuçlar
*Görüntü: AUC + guven araliklari, ablation*
`1:56 – 2:29` · 84 kelime

> Peki işe yarıyor mu? On farklı tohumla üretilen senaryolarda, ince ve sığ tahta koşullarında tek gösterge yüzde seksen yedide kalırken, çok boyutlu füzyon yüzde doksan yediye çıkıyor. Ve iki güven aralığı örtüşmüyor. Yani fark şansa değil, ölçüme dayanıyor. Güven aralığı olmadan, sekiz pozitif günle hesaplanan bir oran tek bir rastlantıyla yön değiştirebilirdi. Ablation da tasarımı doğruluyor: hacim, kovaryans uzaklığı ve endeks ayrışması en yüksek katkıyı veriyor. Bu, sinyal setinin tasarımını doğruluyor. Ve pratikte şu anlama geliyor: analist daha az vakaya bakar, daha isabetli bakar.

## Sahne 6 · Öz eleştiri
*Görüntü: Kalibrasyon, sinyal kontrasti*
`2:29 – 2:56` · 69 kelime

> Ama dürüst olalım. Kısıtlı ağırlık kalibrasyonu, yanlış seçilmiş bir hedef fonksiyonuyla on bir ağırlığın yedisini sıfıra çökertti. Skor düşmedi, ama açıklanabilirlik çöktü. Bu bir yerel minimum değildi; problem dışbükeydi. Sorun, amaç fonksiyonunun kendisiydi. Bunu saptadık, önsele çekimle sınırladık ve raporladık. Çünkü mühendislik, çalıştığını söylemek değil, nerede çalışmadığını bilmektir. Aynı dürüstlük skor için de geçerli: bu bir olasılık değil, göreli bir şüphe endeksidir. Sistem şüpheliyi öne çıkarır; suçluyu ilan etmez.

## Sahne 7 · Kapanış
*Görüntü: Kapanis karti*
`2:56 – 3:02` · 15 kelime

> On bir sinyal. Tek skor, tam açıklama. MARS. Skor bir kanıt değil, bir şüphe endeksidir.


**Altyazı künyesi: 43 adet** (her biri ≈4–6 sn)

**Ses dosyası:** `video/ses.mp3` · 181.8 sn
