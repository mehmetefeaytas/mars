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

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_MD = ROOT / "docs" / "video" / "video-metni.md"
OUT_SRT = ROOT / "docs" / "video" / "MARS_tanitim.srt"
OUT_TXT = ROOT / "docs" / "video" / "seslendirme-metni.txt"
OUT_JSON = ROOT / "docs" / "video" / "sahneler.json"

# Konusma hizi: edge-tts tr-TR-AhmetNeural, rate=-4% ile OLCULEN deger.
# Ilk denemede 411 kelime 238.75 sn surdu -> 1.7215 kelime/sn.
# Bu sayi tahmin degil, ffprobe ile olculmus gercek hizdir.
# OLCULEN hiz: edge-tts tr-TR-AhmetNeural, rate=+40% -> 2.48 kelime/sn.
# (+0%: 1.72 · +25%: 2.21 · +40%: 2.48 · +45%: 2.56 — hepsi ffprobe ile olculdu.)
# 2.48 kelime/sn dogal bir sunum temposudur (Turkce icin 2.5-2.7 araligi).
WPS = 2.48
RATE_ARG = "+40%"

# (sahne basligi, gorsel notu, [cumleler])
SCRIPT: list[tuple[str, str, list[str]]] = [
    ("Sahne 1 · Kanca", "Baslik karti, ardindan screener", [
        "Bir hisse senedi bir günde yüzde dokuz yükseldiğinde,",
        "bu bir haber midir, sığ bir tahtanın tesadüfü müdür,",
        "yoksa birileri fiyatı mı yönlendiriyor?",
        "Aynı gözlem, üç tamamen farklı hikâye.",
        "Ve bu üç hikâye aynı müdahaleyi gerektirmez:",
        "biri bilgi, biri likidite, biri inceleme konusu.",
        "Ve piyasa düzenleyicisinin, analistin, yatırımcının",
        "ihtiyacı olan şey tam olarak bu ayrım.",
    ]),
    ("Sahne 2 · Eşiğin matematiği", "Gauss vs t4, alarm sayaci 39 -> 576", [
        "Klasik yaklaşım tek bir göstergeye bakar:",
        "hacim şu eşiği geçtiyse alarm ver.",
        "Ama finansal getiriler kalın kuyrukludur.",
        "Gauss varsayımıyla binde bir görülmesi gereken bir hareket,",
        "gerçek dağılımda yüzde ikide görülür.",
        "Yirmi sekiz bin gözlemde bu, otuz dokuz uyarı yerine",
        "beş yüz yetmiş altı uyarı demektir.",
        "Yani analistin inceleyemeyeceği kadar çok yanlış pozitif.",
        "Ve yanlış pozitif doğrudan operasyonel maliyettir:",
        "analistin inceleyeceği vaka sayısıdır.",
    ]),
    ("Sahne 3 · Çözüm", "Mimari semasi, hisse analizi", [
        "MARS bu sorunu tek bir eşikle değil,",
        "on bir sinyalin kanıt birleştirmesiyle çözüyor.",
        "Sağlam normalizasyon, kovaryans geometrisi,",
        "piyasa modeli artıkları, yalıtım ormanı,",
        "likidite ölçütü, kapanış konumu, çok günlük desen,",
        "kuyruk aşım olasılığı, rejim kırılması,",
        "ve veriden öğrenen bir sınıflandırıcı.",
        "Hepsi sıfırla bir arasında ve hepsi aynı yönde:",
        "yüksek, daha anormal.",
        "Dört aile: sağlam istatistik, geometri,",
        "finansal model ve öğrenme.",
        "Her sinyal aynı veriden farklı bir soru soruyor:",
        "bu değer kendi geçmişine göre uç mu,",
        "bu kombinasyon daha önce görüldü mü,",
        "piyasa bunu açıklıyor mu?",
        "Beş aşama, tek yönlü akış:",
        "her aşamanın çıktısı bir sonrakinin girdisi.",
    ]),
    ("Sahne 4 · Açıklanabilirlik", "Selale, hisse analizi", [
        "On bir sinyal tek bir skora dönüşüyor.",
        "Ama asıl fark burada: her puan tam olarak bir terime ait.",
        "Şelalede gördüğünüz beş çubuk, skorun tamamını oluşturuyor.",
        "Kalan, açıklanamayan bir kısım yok.",
        "Bir maddeye tıkladığınızda sistem üç şeyi söylüyor:",
        "neyi ölçtüğünü,",
        "o gün tam olarak ne olduğunu gerçek sayıyla,",
        "ve kaç puan eklediğini.",
        "Bunu istatistik bilmeyen biri okuyabilir;",
        "bilen biri koddan satır satır doğrulayabilir.",
        "Açıklanabilirlik sonradan eklenen bir katman değil;",
        "skorun tanımının doğal sonucu.",
        "Ve bu, sistemi denetlenebilir kılan şey:",
        "her puanın hesabı açık, her itiraz izlenebilir.",
    ]),
    ("Sahne 5 · Sonuçlar", "AUC + guven araliklari, ablation", [
        "Peki işe yarıyor mu?",
        "On farklı tohumla üretilen senaryolarda,",
        "ince ve sığ tahta koşullarında",
        "tek gösterge yüzde seksen yedide kalırken,",
        "çok boyutlu füzyon yüzde doksan yediye çıkıyor.",
        "Ve iki güven aralığı örtüşmüyor.",
        "Yani fark şansa değil, ölçüme dayanıyor.",
        "Güven aralığı olmadan, sekiz pozitif günle hesaplanan bir oran",
        "tek bir rastlantıyla yön değiştirebilirdi.",
        "Ablation da tasarımı doğruluyor:",
        "hacim, kovaryans uzaklığı ve endeks ayrışması",
        "en yüksek katkıyı veriyor.",
        "Bu, sinyal setinin tasarımını doğruluyor.",
        "Ve pratikte şu anlama geliyor:",
        "analist daha az vakaya bakar, daha isabetli bakar.",
    ]),
    ("Sahne 6 · Öz eleştiri", "Kalibrasyon, sinyal kontrasti", [
        "Ama dürüst olalım.",
        "Kısıtlı ağırlık kalibrasyonu, yanlış seçilmiş bir hedef fonksiyonuyla",
        "on bir ağırlığın yedisini sıfıra çökertti.",
        "Skor düşmedi, ama açıklanabilirlik çöktü.",
        "Bu bir yerel minimum değildi; problem dışbükeydi.",
        "Sorun, amaç fonksiyonunun kendisiydi.",
        "Bunu saptadık, önsele çekimle sınırladık ve raporladık.",
        "Çünkü mühendislik, çalıştığını söylemek değil,",
        "nerede çalışmadığını bilmektir.",
        "Aynı dürüstlük skor için de geçerli:",
        "bu bir olasılık değil, göreli bir şüphe endeksidir.",
        "Sistem şüpheliyi öne çıkarır;",
        "suçluyu ilan etmez.",
    ]),
    ("Sahne 7 · Kapanış", "Kapanis karti", [
        "On bir sinyal. Tek skor, tam açıklama.",
        "MARS.",
        "Skor bir kanıt değil, bir şüphe endeksidir.",
    ]),
]


def main() -> int:
    import argparse
    import subprocess

    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", default="video/ses.mp3",
                    help="uretilmis ses dosyasi; varsa SRT gercek suresine olceklenir")
    args = ap.parse_args()

    md: list[str] = []
    srt: list[str] = []
    idx = 1

    # Ses dosyasi varsa GERCEK suresini olc; SRT zamanlari bu suree gore olceklenir.
    audio_dur = None
    audio_path = ROOT / args.audio
    if audio_path.exists():
        try:
            out = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "csv=p=0", str(audio_path)],
                capture_output=True, text=True, check=True).stdout.strip()
            audio_dur = float(out)
        except Exception:  # noqa: BLE001
            audio_dur = None

    md.append("# MARS — Video Seslendirme Metni (otomatik üretildi)\n")
    md.append("> Bu dosya `scripts/build_video_script.py` tarafından üretilir.")
    md.append("> Metni buradan değiştirmeyin; betikteki `SCRIPT` listesini düzenleyip")
    md.append("> yeniden çalıştırın — süre ve altyazı birlikte güncellenir.\n")

    scenes: list[dict] = []
    total_words = sum(sum(len(s.split()) for s in sents) for _, _, sents in SCRIPT)
    est_dur = total_words / WPS
    # Olcek: ses gercekten uretilmisse onun suresi, degilse tahmin.
    scale = (audio_dur / est_dur) if audio_dur else 1.0
    t = 0.0

    for title, visual, sentences in SCRIPT:
        words = sum(len(s.split()) for s in sentences)
        dur = (words / WPS) * scale
        start, end = t, t + dur
        md.append(f"## {title}")
        md.append(f"*Görüntü: {visual}*")
        md.append(f"`{_ts(start)} – {_ts(end)}` · {words} kelime\n")
        md.append("> " + " ".join(sentences) + "\n")
        scenes.append({"title": title, "visual": visual,
                       "start": round(start, 3), "end": round(end, 3),
                       "duration": round(end - start, 3), "words": words})

        # Altyazi: sahneyi ~6 sn'lik okunabilir kunyelere bol; zaman kelime
        # sayisina gore dogrusal dagitilir (ses temposuyla tutarli kalir).
        for chunk, cw in _chunks(sentences, max_sec=6.0):
            c_dur = (cw / WPS) * scale
            srt.append(str(idx))
            srt.append(f"{_srt(t)} --> {_srt(t + c_dur)}")
            srt.append(chunk)
            srt.append("")
            idx += 1
            t += c_dur

    total = t
    md.insert(4, f"**Toplam: {total_words} kelime · {_ts(total)} · "
                 f"ölçülen hız {WPS} kelime/sn ({RATE_ARG})**\n")
    md.append(f"\n**Altyazı künyesi: {idx - 1} adet** (her biri ≈4–6 sn)\n")
    if audio_dur:
        md.append(f"**Ses dosyası:** `{args.audio}` · {audio_dur:.1f} sn\n")

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    OUT_SRT.write_text("\n".join(srt).strip() + "\n", encoding="utf-8")
    flat = " ".join(" ".join(sentences) for _, _, sentences in SCRIPT)
    OUT_TXT.write_text(flat + "\n", encoding="utf-8")
    # Sahne zaman cizelgesi: video kurgusu bunu OKUR (tek kaynak).
    OUT_JSON.write_text(json.dumps(
        {"audio": args.audio, "audio_duration": audio_dur,
         "total": round(total, 3), "wps": WPS, "scenes": scenes},
        indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"kelime: {total_words}")
    print(f"sure: {_ts(total)} ({total:.1f} sn)" + (f" [ses: {audio_dur:.1f} sn]" if audio_dur else " [tahmin]"))
    print(f"altyazi kunyesi: {idx - 1}")
    print(f"yazildi: {OUT_MD.name}, {OUT_SRT.name}, {OUT_TXT.name}, {OUT_JSON.name}")
    if not (170 <= total <= 190):
        print(f"UYARI: sure {total:.1f} sn — hedef 170-190 sn araligi disinda")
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
