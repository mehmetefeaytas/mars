#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""MARS tanitim videosu — CANLI DEMO metni ve zaman cizelgesi (tek kaynak).

Bu betik iki sey uretir:
  1) Her sahnenin seslendirme metni (edge-tts ile ayri ayri sentezlenir),
  2) Sahne zamanlamasi — GERCEK ses suresinden olculur, tahmin edilmez.

Neden sahne sahne ses? Cunku video artik canli ekran kaydi: her cumle ekranda
gerceklesen bir eyleme (tik, kaydirma, sayfa gecisi) karsilik geliyor. Tek parca
ses kullanilirsa eylem ile soz kayar. Sahne basina ayri ses ile soz ve eylem
ayni ana kilitlenir.

Zamanlama sozlesmesi (record_demo.py bunu aynen uygular):
  slot[i] = lead + sure[i] + bosluk[i]     (kayit saatinin ilerlemesi)
  start[i] = slot[0] + ... + slot[i-1] + lead   (seste baslama ani)
  i=0 icin slot[0] = lead0 + sure[0] + bosluk[0]

Kullanim:
    .venv/bin/python scripts/build_demo_script.py            # sesleri de uret
    .venv/bin/python scripts/build_demo_script.py --no-tts   # sadece zamanlama
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "video" / "demo"
BEATS_JSON = OUT_DIR / "beats.json"

VOICE = "tr-TR-AhmetNeural"
RATE = "+40%"
PITCH = "-1Hz"

LEAD0 = 0.70      # ilk sahne: karartmadan sonra sesin baslamasi
LEAD = 0.16       # sonraki sahneler: eylem basladiktan sonra ses

# (id, baslik, media, eylem, bosluk, [cumleler])
# media : "app" = canli ekran kaydi, "title"/"threshold"/"closing" = tam kare grafik.
#         Grafikler HAREKETSIZ gosterilir (ken-burns yok).
# eylem : record_demo.py icindeki ACTIONS sozlugunun anahtari.
BEATS: list[tuple[str, str, str, float, list[str]]] = [
    (
        "kanca", "Kanca", "title", "idle", 0.55,
        [
            "Bir hisse senedi bir günde yüzde dokuz buçuk yükseldi.",
            "Bu bir haber midir, sığ bir tahtanın tesadüfü müdür,",
            "yoksa fiyatı birileri mi yönlendiriyor?",
        ],
    ),
    (
        "esik-mat", "Eşiğin matematiği", "threshold", "prepare_screener", 0.45,
        [
            "Aynı gözlem, üç tamamen farklı hikâye;",
            "ve üçü aynı müdahaleyi gerektirmez.",
            "Klasik yaklaşım tek bir eşiğe bakar:",
            "hacim sınırı geçtiyse alarm ver.",
            "Ama getiriler kalın kuyrukludur:",
            "Gauss varsayımıyla binde bir görülen bir hareket,",
            "gerçek dağılımda yüzde ikide görülür.",
        ],
    ),
    (
        "esik-sonuc", "Eşiğin bedeli", "app", "table_scan", 0.40,
        [
            "Yirmi sekiz bin gözlemde bu,",
            "otuz dokuz uyarı yerine beş yüz yetmiş altı uyarı demek.",
            "Yani analistin inceleyemeyeceği kadar çok yanlış pozitif.",
            "Ve yanlış pozitif doğrudan operasyonel maliyettir.",
        ],
    ),
    (
        "tarama", "Sepet taraması", "app", "screener_tour", 0.50,
        [
            "MARS bu yüzden tek eşikle değil,",
            "on bir sinyalin kanıt birleştirmesiyle çalışıyor.",
            "On bir sinyal, dört aile:",
            "sağlam istatistik, geometri, finansal model ve öğrenme.",
            "Karşınızda canlı tarama:",
            "elli iki hisse, son işlem günü için tek tek puanlandı",
            "ve şüphe skoruna göre sıralandı.",
            "Her satır, on bir sinyalin o günkü birleşimi.",
        ],
    ),
    (
        "sec", "Satırı seç", "app", "click_top_row", 0.70,
        [
            "En üstteki satır, yüzde dokuz buçuk yükselen IEYHO.",
            "Skoru yetmiş üç; yüksek.",
            "Tahta bağlamı sığ, likidite önseli yetmiş altı.",
            "Satıra tıklıyorum.",
        ],
    ),
    (
        "gerekce", "Gerekçe", "app", "spot_kpis", 0.45,
        [
            "Sistem bizi doğrudan gerekçeye götürüyor.",
            "Şüphe skoru yetmiş üç, veri güveni yüzde yüz.",
            "Günlük getiri yüzde dokuz buçuk;",
            "endekse göre fazlası artı yüzde on virgül altı.",
            "Yani hareket piyasadan değil,",
            "doğrudan hissenin kendisinden geliyor.",
            "Haber etkisi birden; skoru düşüren bir açıklama yok.",
        ],
    ),
    (
        "grafik", "Zaman içinde", "app", "chart_click", 0.55,
        [
            "Altında dokuz yüz yetmiş beş günlük fiyat geçmişi var;",
            "turuncu seri, gün gün şüphe skoru.",
            "Kesikli çizgiler otuz beş ve altmış beş eşikleri:",
            "orta ve yüksek.",
            "Grafikte başka bir güne tıkladığımda",
            "o günün bütün hesabı açılıyor:",
            "skor, bileşenler ve gerekçe.",
        ],
    ),
    (
        "sinyal", "Sinyal katkısı", "app", "signals_click", 0.55,
        [
            "Skoru en çok artıranlar tek tek listeleniyor.",
            "Her çubuk, o sinyalin skora kaç puan eklediğini söylüyor;",
            "kalan, açıklanamayan bir kısım yok.",
            "İşlem hacmine tıklıyorum:",
            "bugünkü hacim, son altmış günün normalinin",
            "on dokuz virgül sekiz adım üstünde.",
            "Bu bir tahmin değil, ölçüm.",
        ],
    ),
    (
        "yorum", "Sade dil", "app", "explain_llm", 0.55,
        [
            "Aynı günü sade Türkçeyle de okuyabilirsiniz.",
            "Yapay zekâ yorumu, istatistik bilmeyen biri için yazılıyor;",
            "ama sayıların hepsi aynı hesaptan geliyor.",
            "Yorum değişse bile gerekçeler",
            "aynı kurallarla üretiliyor;",
            "model kapalıysa kural motoru devreye giriyor.",
        ],
    ),
    (
        "gerekceler", "Denetlenebilir gerekçe", "app", "explain_reasons", 0.50,
        [
            "Aşağıda her sinyal için üç şey yazıyor:",
            "neyi ölçtüğü, o gün tam olarak ne olduğu",
            "ve skora kaç puan eklediği.",
            "Hangi sinyalin kaç puan verdiği",
            "tek bir toplama denklemiyle kapanıyor.",
            "Bunu istatistik bilmeyen biri okuyabilir;",
            "bilen biri koddan satır satır doğrulayabilir.",
        ],
    ),
    (
        "haber", "Haber katmanı", "app", "news_browse", 0.55,
        [
            "Haber akışı ayrı bir katman.",
            "Yalnızca borsa ve ekonomi haberleri geçiyor;",
            "magazin, spor ve genel siyaset eleniyor.",
            "Skoru açıklayan doğrulanmış bir haber varsa skor düşürülür;",
            "açıklayan haber yoksa belirsizlik skorda kalır.",
            "Sistem bu yüzden haberin kaynağını da tartıyor.",
        ],
    ),
    (
        "ayar", "Şeffaflık", "app", "settings_spot", 0.55,
        [
            "Bütün ağırlıklar, eşikler ve pencereler açık.",
            "Hiçbir sayı sihirli değil:",
            "her parametre ekrandan değiştirilebilir,",
            "her hesap koddan satır satır doğrulanabilir.",
            "Açıklanabilirlik sonradan eklenen bir katman değil;",
            "skorun tanımının doğal sonucu.",
        ],
    ),
    (
        "kapanis", "Kapanış", "closing", "idle", 0.00,
        [
            "On bir sinyal. Tek skor, tam açıklama.",
            "MARS.",
            "Skor bir kanıt değil, bir şüphe endeksidir.",
        ],
    ),
]


_AUDIO_EXTS = (".wav", ".mp3", ".m4a", ".aiff", ".aif", ".flac")


def _audio_for(i: int, bid: str) -> Path:
    """Sahnenin ses dosyasini uzantidan bagimsiz bulur.

    Kendi kaydinizi wav olarak koyarsaniz eski kod yalnizca .mp3 aradigi icin
    dosyayi gormez ve yeniden TTS uretirdi. Artik var olan ilk uzanti kullanilir;
    hicbiri yoksa varsayilan .mp3 yolu doner (TTS oraya yazar).
    """
    for ext in _AUDIO_EXTS:
        p = OUT_DIR / f"beat_{i:02d}_{bid}{ext}"
        if p.exists() and not p.name.endswith(".part.mp3"):
            return p
    return OUT_DIR / f"beat_{i:02d}_{bid}.mp3"


def words(sentences: list[str]) -> int:
    return sum(len(s.split()) for s in sentences)


def _sha(text: str) -> str:
    return hashlib.sha256((VOICE + RATE + PITCH + text).encode()).hexdigest()[:16]


async def _tts(text: str, out: Path) -> None:
    """edge-tts yalnizca MP3 uretir. Hedef yol baska uzantiliysa (or. .wav)
    dosyayi MP3 icerigiyle doldurup bozuk bir "wav" birakirdi; bu yuzden
    hedef her zaman .mp3'e cevrilir."""
    import edge_tts

    out = out.with_suffix(".mp3")
    tmp = out.with_name(out.stem + ".part.mp3")
    com = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
    await com.save(str(tmp))
    tmp.replace(out)


def _dur(p: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(p)],
        capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def _srt_ts(sec: float) -> str:
    h, rem = divmod(max(0.0, sec), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"


def _srt_groups(sentences: list[str], max_sec: float = 7.0,
                max_chars: int = 95) -> list[tuple[str, int]]:
    """Cumleleri okunabilir altyazi kunyelerine gruplar.

    Kural: bir kunye en fazla 2 cumle, ~7 saniye ve ~95 karakter.
    Donus: [(metin, kelime)]. Kelime sayisi, kunyenin sahne icindeki sure
    payini hesaplamak icin kullanilir — TTS temposu sabit oldugu icin bu,
    ses ile birebir oturur.
    """
    max_words = int(max_sec * 2.56)
    out: list[tuple[str, int]] = []
    cur: list[str] = []
    cur_w = 0
    cur_len = 0

    def flush() -> None:
        nonlocal cur, cur_w, cur_len
        if cur:
            out.append((" ".join(cur), cur_w))
            cur, cur_w, cur_len = [], 0, 0

    for s in sentences:
        w = len(s.split())
        cand_len = cur_len + (1 if cur else 0) + len(s)
        if cur and (cur_w + w > max_words or len(cur) >= 2 or cand_len > max_chars):
            flush()
            cand_len = len(s)
        cur.append(s)
        cur_w += w
        cur_len = cand_len
    flush()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-tts", action="store_true", help="sesleri uretme, mevcutları kullan")
    ap.add_argument("--force", action="store_true", help="metin degismese de yeniden sentezle")
    ap.add_argument("--target", type=float, default=None,
                    help="Hedef toplam sure (sn). Kendi kaydiniz uzunsa ses hafifce "
                         "hizlandirilir (atempo, perde bozulmaz).")
    ap.add_argument(
        "--audio-dir", type=Path, default=None,
        help="Kendi seslendirmenizi koydugunuz dizin. Dosya adlari "
             "beat_00_kanca.wav gibi olmali (sahne no + id); wav/mp3/m4a/aiff/flac "
             "kabul edilir. Verilirse TTS calistirilmaz, sureler bu dosyalardan olculur.")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # --- Kendi seslendirmeniz: dosyalari yerine kopyala ve sha'yi metne esitle.
    # Boylece "taze" sayilir, TTS'e hic gidilmez; sureler de sizin sesinizden
    # olculur. Metin sonradan degisirse sha uyusmaz ve yeniden kayit gerekir.
    if args.audio_dir is not None:
        if not args.audio_dir.is_dir():
            raise SystemExit(f"dizin yok: {args.audio_dir}")
        exts = {".wav", ".mp3", ".m4a", ".aiff", ".aif", ".flac"}
        found: dict[int, Path] = {}
        for f in sorted(args.audio_dir.iterdir()):
            if f.suffix.lower() not in exts:
                continue
            stem = f.stem.lower()
            for i, (bid, *_rest) in enumerate(BEATS):
                key = f"{i:02d}_{bid}".lower()
                if stem in {key, f"beat_{key}"} or stem.endswith(key):
                    found[i] = f
        missing = [f"beat_{i:02d}_{bid}" for i, (bid, *_r) in enumerate(BEATS)
                   if i not in found]
        if missing:
            raise SystemExit(
                f"{args.audio_dir} icinde {len(missing)} sahnenin sesi yok:\n  "
                + "\n  ".join(missing)
                + "\n\nDosya adi: beat_<sahne no>_<id>.wav  (wav/mp3/m4a/aiff/flac)")
        for i, (bid, *_r) in enumerate(BEATS):
            src = found[i]
            dst = OUT_DIR / f"beat_{i:02d}_{bid}{src.suffix.lower()}"
            if dst.resolve() != src.resolve():
                dst.write_bytes(src.read_bytes())
        print(f"kendi sesiniz kullanilacak: {len(found)} dosya · {args.audio_dir}")

    # Isaretler (hangi sozcukte tiklama) — varsa plan'a tasinir.
    cue_map: dict[str, dict] = {}
    cue_file = OUT_DIR / "_cues.json"
    if cue_file.exists():
        cue_map = json.loads(cue_file.read_text(encoding="utf-8"))

    # --- Tekrar denetimi: ayni cumle iki sahnede gecmemeli.
    # Bir kez tam olarak bu oldu: "Ve yanlis pozitif dogrudan operasyonel
    # maliyettir." sahne 3'un kapanisi ve sahne 4'un acilisiydi; seslendirmede
    # arka arkaya iki kez duyuluyordu. Gozle fark edilmesi zor, kulakla degil.
    seen: dict[str, str] = {}
    dups: list[str] = []
    for _bid, _title, _media, _action, _gap, _sents in BEATS:
        for _s in _sents:
            _k = " ".join(_s.split()).lower()
            if _k in seen:
                dups.append(f"  «{_s}»\n    {seen[_k]} ↔ {_title}")
            else:
                seen[_k] = _title
    if dups:
        raise SystemExit("TEKRAR EDEN CUMLE(LER) — metni duzeltin:\n" + "\n".join(dups))

    rows: list[dict] = []
    total_words = 0

    async def synth_all(pending: list[tuple[int, str, Path]]) -> None:
        for _, text, path in pending:
            await _tts(text, path)

    pending: list[tuple[int, str, Path]] = []
    plan: list[dict] = []

    for i, (bid, title, media, action, gap, sents) in enumerate(BEATS):
        text = " ".join(sents)
        w = words(sents)
        total_words += w
        audio = _audio_for(i, bid)
        stamp = OUT_DIR / f"beat_{i:02d}_{bid}.sha"
        digest = _sha(text)
        fresh = (audio.exists() and stamp.exists()
                 and stamp.read_text().strip() == digest)
        # Kullanici kaydi varsa TTS'e ASLA gidilmez: aksi halde synth ayni
        # yola mp3 yazip kullanicinin wav'ini ezer (bir kez tam olarak bu oldu).
        if args.audio_dir is None and (not fresh or args.force):
            pending.append((i, text, audio))
        extra = cue_map.get(bid, {})
        plan.append({"i": i, "id": bid, "title": title, "media": media,
                     "action": action, "gap": gap, "text": text, "words": w,
                     "audio": audio, "sha": digest, "fresh": fresh,
                     "sentences": sents,
                     "cue_ratio": extra.get("cue"),
                     "kpi_marks": extra.get("kpi_marks")})

    if pending and not args.no_tts:
        asyncio.run(synth_all(pending))
        for _, _, path in pending:
            pass
    elif pending and args.no_tts:
        missing = [p["id"] for p in plan if not p["audio"].exists()]
        if missing:
            raise SystemExit(f"Ses yok ve --no-tts verildi: {missing}")

    for p in plan:
        p["audio"] = _audio_for(p["i"], p["id"])
    for p in plan:
        if not p["audio"].exists():
            raise SystemExit(f"Ses uretilemedi: {p['audio']}")
        (OUT_DIR / f"beat_{p['i']:02d}_{p['id']}.sha").write_text(p["sha"], encoding="utf-8")
        p["dur"] = round(_dur(p["audio"]), 3)

    # --- tempo: kullanici kaydi hedef sureden uzunsa hafifce hizlandir.
    # atempo perdeyi bozmaz (time-stretch). 1.12'nin uzeri duyulur sekilde
    # yapaylasir; o yuzden orada durulur ve sure oldugu gibi birakilir.
    if args.audio_dir is not None and args.target is not None:
        speech = sum(p["dur"] for p in plan)
        gaps = sum(p["gap"] for p in plan) + LEAD0 + LEAD * (len(plan) - 1)
        cur = speech + gaps
        if cur > args.target + 1.0:
            factor = min(1.12, cur / args.target)
            if factor > 1.01:
                print(f"tempo      : {factor:.3f}x (konusma {speech:.1f} sn -> {speech/factor:.1f} sn)")
                for p in plan:
                    src = p["audio"]
                    tmp = src.with_name(src.stem + ".tempo" + src.suffix)
                    subprocess.run(
                        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                         "-i", str(src), "-filter:a", f"atempo={factor:.4f}",
                         "-ar", "48000", "-ac", "1", str(tmp)], check=True)
                    tmp.replace(src)
                    p["dur"] = round(_dur(src), 3)

    # --- zamanlama (sozlesme: build_demo_script.py ust bilgi notuna bakin)
    t = 0.0
    for p in plan:
        lead = LEAD0 if p["i"] == 0 else LEAD
        p["lead"] = lead
        p["slot"] = round(lead + p["dur"] + p["gap"], 3)
        p["rec_start"] = round(t, 3)          # kayit saatinde eylem baslangici
        p["audio_start"] = round(t + lead, 3)  # video/ses saatinde konusma baslangici
        t += p["slot"]
    total = round(t, 3)

    # eylem ile soz uyumu icin kaba kontrol: kelime/sn
    wps = total_words / sum(p["dur"] for p in plan)

    payload = {
        "voice": VOICE, "rate": RATE, "pitch": PITCH,
        "total": total, "total_words": total_words, "wps": round(wps, 3),
        "beats": [{"audio_file": p["audio"].name,
                   **{k: v for k, v in p.items()
                      if k not in ("audio", "sha", "fresh")}}
                  for p in plan],
    }
    BEATS_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")

    # --- aksesuar dosyalar: duz metin + altyazi (videoya BASILMIYOR)
    flat = " ".join(p["text"] for p in plan)
    (ROOT / "docs" / "video" / "seslendirme-metni.txt").write_text(flat + "\n", encoding="utf-8")

    # --- SRT: sahne basina TEK kunye yerine cumle gruplari.
    # Sahne basina tek kunye 10-16 sn suruyor ve YouTube'da okunamaz.
    # Her kunye <= 2 cumle ve <= ~7 sn; zaman, kunyenin kelime sayisina
    # gore sahne icinde dogrusal dagitilir (TTS temposu sabit oldugu icin
    # bu, gercek sesle birebir oturur).
    srt: list[str] = []
    n = 1
    for p in plan:
        groups = _srt_groups(p["sentences"], max_sec=7.0)
        w_total = sum(g[1] for g in groups) or 1
        t0 = p["audio_start"]
        for text, w in groups:
            span = p["dur"] * (w / w_total)
            srt += [str(n), f"{_srt_ts(t0)} --> {_srt_ts(t0 + span)}", text, ""]
            n += 1
            t0 += span
    (ROOT / "docs" / "video" / "MARS_tanitim.srt").write_text(
        "\n".join(srt).strip() + "\n", encoding="utf-8")

    (OUT_DIR / "senaryo.md").write_text(
        "# MARS canlı demo — sahne senaryosu\n\n"
        f"*Bu dosya `scripts/build_demo_script.py` tarafından üretilir.*\n\n"
        f"**Toplam {total_words} kelime · {int(total // 60)}:{int(total % 60):02d} · "
        f"ölçülen {wps:.2f} kelime/sn**\n\n"
        "| # | Sahne | Medya | Eylem | Süre | Ses başlangıcı |\n"
        "|---|---|---|---|---|---|\n"
        + "\n".join(
            f"| {p['i'] + 1} | {p['title']} | {p['media']} | `{p['action']}` "
            f"| {p['dur']:.1f} sn | {p['audio_start']:.1f} sn |" for p in plan)
        + "\n\n---\n\n"
        + "\n\n".join(f"### {p['i'] + 1}. {p['title']}\n\n> {p['text']}" for p in plan)
        + "\n", encoding="utf-8")

    print(f"kelime    : {total_words}")
    print(f"ses hizi  : {wps:.2f} kelime/sn ({RATE})")
    print(f"sure      : {int(total // 60)}:{int(total % 60):02d} ({total:.1f} sn)")
    sc = json.loads((ROOT / "docs" / "video" / "sahneler.json").read_text(encoding="utf-8")) \
        if (ROOT / "docs" / "video" / "sahneler.json").exists() else None
    if sc:
        print("not       : sahneler.json eski kurguya ait (kullanilmiyor)")
    print(f"yazildi   : {BEATS_JSON.relative_to(ROOT)}")
    if args.audio_dir is not None:
        # Kullanici kaydinda sure kisinin kendi temposudur; "hedef" uyarisi
        # anlamsiz olur. Yalnizca TTS uretiminde bant kontrolu yapilir.
        print(f"not       : sure sizin kaydinizdan geldi ({total:.1f} sn)")
    elif not (168 <= total <= 195):
        print(f"UYARI: sure {total:.1f} sn — 168-195 sn hedefi disinda")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
