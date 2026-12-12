#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""Kullanicinin ses kaydini SAHNELERE boler.

Neden gerekli?
    Kayit tek parca geliyor (iki dosya). Video ise 13 sahne. Sahne sinirlarini
    elle tahmin etmek yerine, kayittaki kelimeleri KELIME DUZEYINDE zaman
    damgasiyla cikarip metinle hizaliyoruz.

Yontem
    1. faster-whisper ile kelime zaman damgalari.
    2. Bilinen senaryo metni (BEATS) ile transkript, difflib ile hizalanir.
       Boylece "kayitta soylenmemis" veya "fazladan soylenmis" kisimlar
       hizalamayi bozmaz.
    3. Her sahnenin ilk ve son kelimesinin zamani -> kesme noktasi.

Kullanim:
    .venv/bin/python scripts/align_user_audio.py \
        --files kayit_a.wav kayit_b.wav --out kayit/
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------------ yardimci
def read_wav_mono16(p: Path) -> np.ndarray:
    with wave.open(str(p), "rb") as w:
        assert w.getnchannels() == 1, f"mono olmali: {p}"
        assert w.getsampwidth() == 2, f"16-bit olmali: {p}"
        raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def to_wav(src: Path, dst: Path, sr: int) -> Path:
    """Herhangi bir ses dosyasini mono 16-bit PCM wav'a cevirir."""
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(src), "-ac", "1", "-ar", str(sr), str(dst)],
                   check=True)
    return dst


def write_wav_mono16(p: Path, x: np.ndarray) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    y = np.clip(x, -1.0, 1.0)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes((y * 32767).astype(np.int16).tobytes())


_TR = str.maketrans({"İ": "i", "I": "ı", "Ş": "ş", "Ğ": "ğ", "Ü": "ü",
                     "Ö": "ö", "Ç": "ç", "Â": "a", "Î": "i", "Û": "u"})


def _fold(text: str) -> str:
    """ASCII katlama: yalnizca ARAMA icin (ı->i, ş->s, ğ->g, ü->u, ö->o, ç->c)."""
    t = text.translate(_TR).lower()
    return (t.replace("ı", "i").replace("ş", "s").replace("ğ", "g")
             .replace("ü", "u").replace("ö", "o").replace("ç", "c")
             .replace("â", "a").replace("î", "i").replace("û", "u"))


def normalize(text: str) -> str:
    t = text.translate(_TR).lower()
    t = re.sub(r"[^a-zçğıöşü0-9]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def tokens(text: str) -> list[str]:
    """Kelimeler; SAYI ICERENLER atilir.

    Konusmaci sayilari cogu zaman rakamla soyler ("28.000", "975", "%9,5"),
    senaryo ise okunabilirlik icin yaziyla yazilmis ("yirmi sekiz bin").
    Bu kelimeler hizalamada hic eslesmez ve sahne basini asagi kaydirir —
    bir kesimde "Yirmi sekiz bin" tamamen kirpildi. Sayilari disarida
    birakmak hizalamayi saglamlastirir; sinirlar zaten sessizlige oturuyor.
    """
    out = []
    for w in normalize(text).split():
        if not w:
            continue
        if any(ch.isdigit() for ch in w):
            continue
        out.append(w)
    return out


# ------------------------------------------------------------------ transkript
def transcribe_words(wav: Path) -> list[dict]:
    from faster_whisper import WhisperModel

    model = WhisperModel("small", device="cpu", compute_type="int8")
    audio = read_wav_mono16(wav)
    segs, _ = model.transcribe(audio, language="tr", word_timestamps=True,
                               vad_filter=True, beam_size=5,
                               condition_on_previous_text=False)
    out = []
    for s in segs:
        for w in (s.words or []):
            t = w.word.strip()
            if not t:
                continue
            out.append({"start": float(w.start), "end": float(w.end),
                        "word": t, "norm": normalize(t)})
    return out


# ------------------------------------------------------------------ hizalama
def align(script_tokens: list[str], words: list[dict]) -> list[int]:
    """Her senaryo kelimesi icin transkriptteki indeks (-1 = eslesmedi)."""
    hyp = [w["norm"] for w in words]
    sm = difflib.SequenceMatcher(a=script_tokens, b=hyp, autojunk=False)
    mapping = [-1] * len(script_tokens)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            mapping[blk.a + k] = blk.b + k
    return mapping


def snap_to_silence(audio: np.ndarray, t: float, sr: int = 48000,
                    win: float = 2.2) -> float:
    """t anini, +-win saniye icindeki EN SESSIZ noktaya kaydirir.

    Hizalama kelime damgalarina dayanir; damgalar bazen sozcugun basini
    kacirir. Kirpma noktasini sessizlige oturtmak, kelime ortasindan kesme
    riskini kaldirir (kayitta kelime kesilirse duyulur ve amator durur).
    """
    a = max(0, int((t - win) * sr))
    b = min(len(audio), int((t + win) * sr))
    if b - a < sr * 0.08:
        return t
    seg = audio[a:b]
    hop = int(sr * 0.02)
    if len(seg) < hop * 2:
        return t
    n = (len(seg) // hop) * hop
    frames = seg[:n].reshape(-1, hop)
    rms = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
    # Sessizlik adayi: en dusuk enerjili kare. Ama tamamen sessizligi degil,
    # "yeterince sessiz" olan ilk yeri tercih et (uzun bosluga kaymasin).
    thr = rms.min() + (rms.max() - rms.min()) * 0.08
    cand = np.where(rms <= thr)[0]
    if len(cand) == 0:
        return t
    # t'ye en yakin adayi sec
    best = cand[np.argmin(np.abs(cand * 0.02 - (t - a / sr)))]
    return a / sr + best * 0.02


def snap_start(audio: np.ndarray, t: float, lo: float, sr: int = 48000,
               back: float = 2.4) -> float:
    """Sahne basini GERIYE dogru sessizlige oturtur.

    Eslesmeyen acilis sozcukleri (or. sayilar) varsa ilk eslesen kelime
    gercek baslangictan sonra gelir; sabit +-pencere bunu kurtarmaz.
    Bu yuzden t'den geriye dogru taranir ve son sessizlik anina donulur.
    """
    a = max(int(lo * sr), int((t - back) * sr), 0)
    b = int(t * sr)
    if b - a < sr * 0.1:
        return t
    hop = int(sr * 0.02)
    seg = audio[a:b]
    n = (len(seg) // hop) * hop
    frames = seg[:n].reshape(-1, hop)
    rms = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
    thr = rms.min() + (rms.max() - rms.min()) * 0.10
    cand = np.where(rms <= thr)[0]
    if len(cand) == 0:
        return t
    # En SON sessiz kare: konusmanin basladigi yer.
    k = int(cand[-1])
    return a / sr + k * 0.02


def snap_end(audio: np.ndarray, t: float, hi: float, sr: int = 48000,
             fwd: float = 1.6) -> float:
    """Sahne sonunu ILERIYE dogru sessizlige oturtur (eslesmeyen kuyruk)."""
    a = int(t * sr)
    b = min(len(audio), int((t + fwd) * sr), int(hi * sr))
    if b - a < sr * 0.1:
        return t
    hop = int(sr * 0.02)
    seg = audio[a:b]
    n = (len(seg) // hop) * hop
    frames = seg[:n].reshape(-1, hop)
    rms = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
    thr = rms.min() + (rms.max() - rms.min()) * 0.10
    cand = np.where(rms <= thr)[0]
    if len(cand) == 0:
        return t
    k = int(cand[0])
    return a / sr + k * 0.02


def silence_map(audio: np.ndarray, sr: int = 48000, hop: float = 0.01,
                win: float = 0.03) -> list[tuple[float, float]]:
    """Sessiz araliklarin listesi [(bas, son), ...] saniye cinsinden.

    Sabit esik yerine gurultu tabani kullanilir: kayitta nefes/hava sesi
    olabilir, mutlak esik yaniltir. Tabandan 8 dB yuksek olan kareler
    "konusma" sayilir.
    """
    h = int(sr * hop)
    w = int(sr * win)
    n = max(0, (len(audio) - w) // h)
    if n <= 0:
        return []
    # Vektorize RMS: her karenin enerjisi
    idx = np.arange(n)[:, None] * h + np.arange(w)[None, :]
    frames = audio[idx]
    rms = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-12)
    floor = np.percentile(db, 15)
    thr = floor + 8.0

    speech = db > thr
    # Kucuk bosluklari kapat (kelime aralari): <=120 ms
    min_gap = int(0.12 / hop)
    out: list[tuple[float, float]] = []
    i = 0
    while i < n:
        if speech[i]:
            i += 1
            continue
        j = i
        while j < n and not speech[j]:
            j += 1
        if j - i >= min_gap:
            out.append((i * hop, j * hop))
        i = j
    return out


def pick_boundary(sil: list[tuple[float, float]], t: float, lo: float, hi: float,
                  prefer: str = "start") -> float:
    """t yakinindaki en uygun sessizlik araliginin ortasini dondurur.

    prefer="start": t'den ONCEKI son sessizlik (sahne basi icin)
    prefer="end"  : t'den SONRAKI ilk sessizlik (sahne sonu icin)
    lo/hi komsu sahne sinirlari; onlarin disina cikilmaz.
    """
    cands = [((a + b) / 2, a, b) for a, b in sil if b >= lo and a <= hi]
    if not cands:
        return t
    if prefer == "start":
        before = [c for c in cands if c[0] <= t + 0.05]
        if before:
            c = max(before, key=lambda c: c[0])
            return min(max(c[0], lo), hi)
        c = min(cands, key=lambda c: abs(c[0] - t))
        return min(max(c[0], lo), hi)
    after = [c for c in cands if c[0] >= t - 0.05]
    if after:
        c = min(after, key=lambda c: c[0])
        return min(max(c[0], lo), hi)
    c = min(cands, key=lambda c: abs(c[0] - t))
    return min(max(c[0], lo), hi)


def pick_first_silence_after(sil: list[tuple[float, float]], after: float,
                             lo: float, hi: float) -> float:
    """`after` anindan SONRAKI ilk sessizligin ortasi (lo..hi araliginda)."""
    cands = sorted(((a + b) / 2, a, b) for a, b in sil if b > after and a < hi)
    if not cands:
        return max(lo, after)
    c = cands[0][0]
    return min(max(c, lo), hi)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", nargs="+", required=True, help="sirayla ses dosyalari")
    ap.add_argument("--out", default="kayit", help="kesilmis sahnelerin yazilacagi dizin")
    ap.add_argument("--rehearsal", default=None,
                    help="opsiyonel: zamanlamayi denemek icin sahte sure (sn)")
    args = ap.parse_args()

    from faster_whisper import WhisperModel  # noqa: F401  (erken hata)

    # --- senaryo metni (tek kaynak)
    sys.path.insert(0, str(ROOT / "scripts"))
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "bds", ROOT / "scripts" / "build_demo_script.py")
    bds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bds)
    beats = bds.BEATS

    # --- 1) her dosyayi 48k mono wav'a cevir, birlestir
    work = Path("/tmp/mars_voice")
    work.mkdir(parents=True, exist_ok=True)
    parts = []
    offset = 0.0
    all_words: list[dict] = []
    bounds = []

    for f in args.files:
        src = Path(f)
        # IKI kopya: 48 kHz kesme icin (kalite), 16 kHz transkript icin.
        # DIKKAT: Silero VAD 16 kHz bekler. 48 kHz verilirse faster-whisper
        # hic segment dondurmez (sessizce 0 segment) — bir kez bu oldu.
        wav = to_wav(src, work / f"{src.stem}_48k.wav", 48000)
        to_wav(src, work / f"{src.stem}_16k.wav", 16000)
        x = read_wav_mono16(wav)
        parts.append(x)
        dur = len(x) / 48000
        bounds.append((offset, offset + dur))
        offset += dur

    audio = np.concatenate(parts)
    print(f"toplam ses: {len(audio)/48000:.2f} sn ({len(parts)} dosya)")

    # --- 2) kelime damgalari (dosya basina, sonra ofsetle)
    pos = 0.0
    for i, f in enumerate(args.files):
        wav = work / f"{Path(f).stem}_16k.wav"
        print(f"  yaziya cevriliyor: {Path(f).name}")
        ws = transcribe_words(wav)
        for w in ws:
            w["start"] += pos
            w["end"] += pos
        all_words += ws
        # Sure 48 kHz kopyadan olculur. 16 kHz dosyanin ornek sayisini 48000'e
        # bolmek yanlistir (1/3'unu verir) — ikinci dosyanin tum damgalari
        # kayardi.
        pos += len(read_wav_mono16(work / f"{Path(f).stem}_48k.wav")) / 48000

    print(f"  toplam {len(all_words)} kelime damgasi")

    # --- 3) senaryo ile hizala
    script_tokens: list[str] = []
    scene_spans: list[tuple[int, int]] = []
    for bid, title, media, action, gap, sents in beats:
        start = len(script_tokens)
        text = " ".join(sents)
        script_tokens += tokens(text)
        scene_spans.append((start, len(script_tokens)))

    mapping = align(script_tokens, all_words)
    hit = sum(1 for m in mapping if m >= 0)
    print(f"  hizalama: {hit}/{len(script_tokens)} kelime eslesti")

    # --- 4) sahne sinirlari
    # Mantik: her sahnenin KONUSMA araligini hizalama verir. Iki sahne
    # arasindaki kesme noktasi, o iki konusma araliginin ARASINDA secilir.
    # Tek tek "en yakin sessizlik" aramak kirpma uretiyordu: konusmaci bir
    # sozcukten sonra uzun nefes alirsa ("Altında ... 975") aradaki bosluk
    # sinir saniliyor ve sozcuk kesiliyordu.
    sil = silence_map(audio)
    print(f"  sessizlik araligi: {len(sil)} adet")

    spans: list[dict] = []
    for (bid, title, media, action, gap, sents), (a, b) in zip(beats, scene_spans):
        idxs = [mapping[k] for k in range(a, b) if mapping[k] >= 0]
        if not idxs:
            print(f"  ! {bid}: hic kelime eslesmedi")
            continue
        spans.append({
            "id": bid,
            "speech_start": all_words[idxs[0]]["start"],
            "speech_end": all_words[idxs[-1]]["end"],
        })

    total_audio = len(audio) / 48000

    def cut_between(prev_end: float, next_start: float) -> float:
        """Iki konusma araligi arasinda dogal kesme noktasi."""
        lo, hi = prev_end - 0.02, next_start + 0.02
        if hi <= lo:
            return (prev_end + next_start) / 2
        # Bu araliga TAMAMEN sigan sessizlikler icinden en uzununu sec.
        inside = [(a, b) for a, b in sil if a >= lo and b <= hi]
        if inside:
            a, b = max(inside, key=lambda r: r[1] - r[0])
            return (a + b) / 2
        return (prev_end + next_start) / 2

    for i, sp in enumerate(spans):
        if i == 0:
            sp["start"] = max(0.0, sp["speech_start"] - 0.22)
        else:
            sp["start"] = cut_between(spans[i - 1]["speech_end"], sp["speech_start"])
        if i == len(spans) - 1:
            sp["end"] = total_audio
        else:
            sp["end"] = cut_between(sp["speech_end"], spans[i + 1]["speech_start"])

    # Monotonluk: kesimler ust uste binmesin.
    for i in range(1, len(spans)):
        spans[i]["start"] = max(spans[i]["start"], spans[i - 1]["start"] + 0.3)
        spans[i - 1]["end"] = min(spans[i - 1]["end"], spans[i]["start"])

    print("\nsahne sinirlari:")
    result = []
    for sp in spans:
        result.append({"id": sp["id"], "start": round(sp["start"], 3),
                       "end": round(sp["end"], 3),
                       "dur": round(sp["end"] - sp["start"], 3)})
        print(f"  {sp['id']:14s} {sp['start']:7.2f} → {sp['end']:7.2f}"
              f"  ({sp['end'] - sp['start']:6.2f} sn)")

    # --- 5) kes ve yaz
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    sr = 48000
    # Konusma basina kucuk pay birakilir: kelime zaman damgalari 20-50 ms
    # gec baslar, pay verilmezse ilk hece kirpilir ("Altında" -> "ltında").
    # Pay komsu sahnenin sinirini asmaz; iki taraf da sessizlikte oldugu
    # icin ust uste binen kisim duyulmaz.
    PAD_HEAD, PAD_TAIL = 0.32, 0.20
    print(f"\nkesiliyor → {out}")
    for i, r in enumerate(result):
        prev_end = result[i - 1]["end"] if i > 0 else 0.0
        next_start = result[i + 1]["start"] if i + 1 < len(result) else len(audio) / sr
        a = max(0.0, r["start"] - PAD_HEAD, prev_end - 0.05)
        b = min(len(audio) / sr, r["end"] + PAD_TAIL, next_start + 0.05)
        a, b = int(a * sr), int(b * sr)
        seg = audio[a:b].copy()

        # Kenar yumusatma: kirpma tiklamasi olmasin.
        n = min(len(seg), int(0.012 * sr))
        if n > 2:
            ramp = np.linspace(0.0, 1.0, n, dtype=np.float32)
            seg[:n] *= ramp
            seg[-n:] *= ramp[::-1]

        name = f"beat_{i:02d}_{r['id']}.wav"
        write_wav_mono16(out / name, seg)
        print(f"  {name:26s} {(b-a)/sr:6.2f} sn")

    # --- 6) isaret (cue) olcumu: hangi sahnede hangi sozcuk ne zaman soylendi
    # Ekran eylemi metne baglanir: "satira tikliyorum" dendigi ANDA tiklanir.
    # Sabit oran kullanmak, anlaticinin temposuna gore kayma demekti.
    # Anahtar: normalize edilmis ARAMA PARCASI (alt dizgi). "tıklıyorum",
    # "tıkladığımda", "etikladığında" gibi varyantlar tek parçayla yakalanir;
    # tam sozcuk eslestirmek, transkript hatasinda isareti kaciriyordu.
    CUES = {
        "sec": ["tikli", "tikla"],
        "grafik": ["tikla", "tikli"],
        "sinyal": ["tikli", "tikla"],
        "yorum": ["okuyabilir"],
    }
    # Gerekce sahnesinde 6 KPI sirasiyla anilir; vurgular o sozcuklere baglanir.
    KPI_WORDS = ["şüphe", "güveni", "getiri", "endekse", "haber", "tahta"]

    cues: dict[str, dict] = {}
    for i, r in enumerate(result):
        scene_words = [w for w in all_words
                       if r["start"] <= (w["start"] + w["end"]) / 2 <= r["end"]]
        dur = max(0.1, r["end"] - r["start"])
        info: dict = {"dur": round(dur, 3)}
        for key in CUES.get(r["id"], []):
            # Eslesme ASCII'ye katlanmis metinde yapilir: Whisper ayni sozcugu
            # kimi zaman "tıklıyorum" kimi "tikliyorum" yaziyor; noktali/noktasiz
            # i farki yuzunden tam arama isareti kaciriyordu.
            kk = _fold(key)
            hit = next((w for w in scene_words if kk in _fold(w["norm"])), None)
            if hit:
                info["cue"] = round((hit["start"] - r["start"]) / dur, 4)
                info["cue_word"] = hit["word"]
                break
        if r["id"] == "gerekce":
            marks = []
            for kw in KPI_WORDS:
                hit = next((w for w in scene_words if w["norm"].startswith(kw[:5])), None)
                if hit:
                    marks.append(round((hit["start"] - r["start"]) / dur, 4))
            if len(marks) >= 4:
                info["kpi_marks"] = marks
        cues[r["id"]] = info

    (out / "_cues.json").write_text(
        json.dumps(cues, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\nisaretler:")
    for k, v in cues.items():
        c = v.get("cue")
        m = v.get("kpi_marks")
        if c is not None:
            print(f"  {k:14s} cue={c:.2f}  ({v.get('cue_word')})")
        if m:
            print(f"  {k:14s} kpi={[round(x, 2) for x in m]}")

    meta = {"total": round(sum(r["dur"] for r in result), 2),
            "scenes": result, "words": len(all_words)}
    (out / "_hizalama.json").write_text(
        json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\ntoplam konusma: {meta['total']:.2f} sn")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
