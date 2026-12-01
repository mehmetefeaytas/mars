#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""Video seslendirme metni + SRT altyazisini TEK KAYNAKTAN uretir.

Neden betik? Onceki surumde metin 277 kelimeydi ama basligi "445 kelime, 2:58"
diyordu — elle yazilmis bir sayi, olculmemis bir iddiaydi. Bu betik:
  * metni tek kaynakta tutar,
  * kelime sayisini ve konusma suresini hesaplar,
  * SRT zamanlarini kelime sayisindan turetir (2.30 kelime/sn + duraklamalar),
  * boylece metin, sure ve altyazi bir daha ayrisamaz.

Kullanim:
    .venv/bin/python scripts/build_video_script.py
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_MD = ROOT / "docs" / "video" / "video-metni.md"
OUT_SRT = ROOT / "docs" / "video" / "MARS_tanitim.srt"
OUT_TXT = ROOT / "docs" / "video" / "seslendirme-metni.txt"

# Konusma hizi: teknik icerikte 2.30 kelime/sn rahat okunur.
WPS = 2.30
# Sahne sonu duraklamalari (saniye)
PAUSE = 0.75

# (sahne basligi, gorsel notu, [cumleler])
SCRIPT: list[tuple[str, str, list[str]]] = [
    ("Sahne 1 · Kanca", "OZATD.IS mum grafigi, yavas zoom", [
        "Bir hisse senedi bir günde yüzde dokuz yükseldiğinde,",
        "bu bir haber midir, sığ bir tahtanın tesadüfü müdür,",
        "yoksa birileri fiyatı mı yönlendiriyor?",
        "Aynı gözlem, üç tamamen farklı hikâye.",
        "Ve bu üç hikâye, aynı müdahaleyi gerektirmez:",
        "biri bilgi, biri likidite, biri inceleme konusu.",
    ]),
    ("Sahne 2 · Eşiğin matematiği", "Gauss vs t4 egrisi, alarm sayaci 39 → 576", [
        "Klasik yaklaşım tek bir göstergeye bakar:",
        "hacim şu eşiği geçtiyse alarm.",
        "Ama finansal getiriler kalın kuyrukludur.",
        "Gauss varsayımıyla binde bir görülmesi gereken bir hareket,",
        "gerçek dağılımda yüzde ikide görülür.",
        "Yirmi sekiz bin gözlemde bu, otuz dokuz uyarı yerine",
        "beş yüz yetmiş altı uyarı demektir.",
        "Analistin inceleyemeyeceği kadar çok.",
    ]),
    ("Sahne 3 · Çözüm", "Mimari semasi, ardindan terminal screener", [
        "MARS bu sorunu tek bir eşikle değil,",
        "on bir sinyalin kanıt birleştirmesiyle çözüyor.",
        "Medyan ve mutlak sapmayla sağlam normalizasyon.",
        "Kovaryansı uç değerlerden koruyan Minimum Kovaryans Determinantı.",
        "Piyasa modelinden arındırılmış anormal getiri ve yalıtım ormanı.",
        "Likidite ölçütü, kapanış konumu, çok günlük desen.",
        "Kuyruk aşım olasılığı, rejim kırılması,",
        "ve veriden öğrenen bir sınıflandırıcı.",
        "Hepsi sıfırla bir arasında ve hepsi aynı yönde:",
        "yüksek, daha anormal.",
        "Ortak sözleşme olmadan on bir farklı ölçek bir arada çalışamazdı.",
        "Dört matematik ailesi var: sağlam tek değişkenli istatistik,",
        "çok değişkenli geometri, finansal modeller,",
        "ve öğrenme ile birleştirme.",
    ]),
    ("Sahne 4 · Açıklanabilirlik", "Selale ekran kaydi, maddeye tiklanir", [
        "On bir sinyal tek bir skora dönüşüyor.",
        "Ama asıl fark burada: her puan tam olarak bir terime ait.",
        "Şelalede gördüğünüz beş çubuk, skorun tamamını oluşturuyor.",
        "Kalan, açıklanamayan bir kısım yok.",
        "Bir maddeye tıkladığınızda sistem üç şeyi söylüyor:",
        "neyi ölçtüğünü,",
        "o gün tam olarak ne olduğunu gerçek sayıyla,",
        "ve kaç puan eklediğini.",
        "Bunu istatistik bilmeyen biri okuyabilir.",
        "Ama arkasında medyan sapması, kovaryans geometrisi ve piyasa modeli var;",
        "istatistik bilen biri bunları kodda tek tek doğrulayabilir.",
    ]),
    ("Sahne 5 · Sonuçlar", "AUC tablosu, guven araliklari", [
        "Peki işe yarıyor mu?",
        "On farklı tohumla üretilen senaryolarda,",
        "ince ve sığ tahta koşullarında",
        "tek gösterge yüzde seksen yedide kalırken,",
        "çok boyutlu füzyon yüzde doksan yediye çıkıyor.",
        "Ve iki güven aralığı örtüşmüyor.",
        "Yani fark şansa değil, ölçüme dayanıyor.",
        "Güven aralığı olmadan, sekiz pozitif günle hesaplanan bir oran",
        "tek bir rastlantıyla yön değiştirebilirdi.",
        "Hangi sinyal ne kadar iş yapıyor diye de sorduk:",
        "hacim, kovaryans uzaklığı ve endeks ayrışması en yüksek katkıyı veriyor.",
        "Kuyruk ve rejim sinyalleri bağımsız bilgi taşıyor, çekirdeğin yerini almıyor.",
    ]),
    ("Sahne 6 · Öz eleştiri", "Kalibrasyon grafigi, sifir agirliklar vurgulanir", [
        "Ama dürüst olalım.",
        "Kısıtlı ağırlık kalibrasyonu, yanlış seçilmiş bir hedef fonksiyonuyla",
        "on bir ağırlığın yedisini sıfıra çökertti.",
        "Skor düşmedi, ama açıklanabilirlik çöktü.",
        "Bu bir yerel minimum değildi; problem dışbükeydi.",
        "Sorun, amaç fonksiyonunun kendisiydi.",
        "Bunu saptadık, önsele çekimle sınırladık ve raporladık.",
        "Çünkü mühendislik, çalıştığını söylemek değil,",
        "nerede çalışmadığını bilmektir.",
        "Aynı dürüstlük skor için de geçerli: bu bir olasılık değil, göreli bir şüphe endeksidir.",
    ]),
    ("Sahne 7 · Kapanış", "Logo + Skor != Kanit", [
        "On bir sinyal. Tek skor, tam açıklama.",
        "MARS.",
        "Skor bir kanıt değil, bir şüphe endeksidir.",
    ]),
]


def main() -> int:
    md: list[str] = []
    srt: list[str] = []
    t = 0.0
    idx = 1

    md.append("# MARS — Video Seslendirme Metni (otomatik üretildi)\n")
    md.append("> Bu dosya `scripts/build_video_script.py` tarafından üretilir.")
    md.append("> Metni buradan değiştirmeyin; betikteki `SCRIPT` listesini düzenleyip")
    md.append("> yeniden çalıştırın — süre ve altyazı birlikte güncellenir.\n")

    total_words = 0
    for title, visual, sentences in SCRIPT:
        words = sum(len(s.split()) for s in sentences)
        total_words += words
        dur = words / WPS
        start, end = t, t + dur
        md.append(f"## {title}")
        md.append(f"*Görüntü: {visual}*")
        md.append(f"`{_ts(start)} – {_ts(end)}` · {words} kelime\n")
        md.append("> " + " ".join(sentences) + "\n")

        # Altyazi: sahneyi ~6 sn'lik okunabilir kunyelere bol.
        # Zaman, kelime sayisina gore dogrusal dagitilir — boylece altyazi
        # ile seslendirme temposu tutarli kalir.
        for chunk, cw in _chunks(sentences, max_sec=6.0):
            c_dur = cw / WPS
            srt.append(str(idx))
            srt.append(f"{_srt(t)} --> {_srt(t + c_dur)}")
            srt.append(chunk)
            srt.append("")
            idx += 1
            t += c_dur
        t = end + PAUSE

    total = t - PAUSE
    md.insert(4, f"**Toplam: {total_words} kelime · {_ts(total)} · "
                 f"{WPS} kelime/sn + {PAUSE} sn sahne duraklaması**\n")
    md.append(f"\n**Altyazı künyesi: {idx - 1} adet** (her biri ≈6 sn)\n")

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    OUT_SRT.write_text("\n".join(srt).strip() + "\n", encoding="utf-8")
    # Videoya hazir DUZ METIN (TTS/edge-tts icin). Ayiklama betigi gerekmesin:
    # yalnizca seslendirilecek cumleler, sahne basliklari ve notlar olmadan.
    flat = " ".join(" ".join(sentences) for _, _, sentences in SCRIPT)
    OUT_TXT.write_text(flat + "\n", encoding="utf-8")

    print(f"kelime: {total_words}")
    print(f"sure: {_ts(total)} ({total:.1f} sn)")
    print(f"altyazi kunyesi: {idx - 1}")
    print(f"yazildi: {OUT_MD.name}, {OUT_SRT.name}, {OUT_TXT.name}")
    if not (170 <= total <= 186):
        print(f"UYARI: sure {total:.1f} sn — hedef 170-186 sn araligi disinda")
    return 0


def _chunks(sentences: list[str], max_sec: float = 6.0, width: int = 58):
    """Cumleleri ~max_sec'lik altyazi kunyelerine gruplar."""
    max_words = int(max_sec * WPS)
    out: list[tuple[str, int]] = []
    cur: list[str] = []
    cur_w = 0
    for s in sentences:
        w = len(s.split())
        too_long = cur and cur_w + w > max_words
        too_wide = cur and len(" ".join(cur)) + 1 + len(s) > width * 2
        if too_long or too_wide:
            out.append((" ".join(cur), cur_w))
            cur, cur_w = [], 0
        cur.append(s)
        cur_w += w
    if cur:
        out.append((" ".join(cur), cur_w))
    return out


def _ts(sec: float) -> str:
    m, s = divmod(int(round(sec)), 60)
    return f"{m}:{s:02d}"


def _srt(sec: float) -> str:
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"


def _wrap(sentences: list[str], width: int = 58) -> str:
    """Altyazi satirlarini ~58 karakterde sarar (okunabilirlik kurali)."""
    lines, cur = [], ""
    for s in sentences:
        if not cur:
            cur = s
        elif len(cur) + 1 + len(s) <= width:
            cur += " " + s
        else:
            lines.append(cur)
            cur = s
    if cur:
        lines.append(cur)
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
