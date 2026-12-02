#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""MARS tanitim videosu — kare-kare (frame-accurate) render motoru.

NEDEN ffmpeg FİLTRE GRAFIĞI DEĞİL?
--------------------------------------------------
Önceki sürüm `zoompan` kullanıyordu ve görüntü "titreyerek büyüyordu". Sebep
matematiksel: `zoompan` her karede kırpma penceresini TAM SAYI piksele
yuvarlar. 1.06x zoom'da kaynak 1920 px -> 2035 px; fark 115 px, 5460 kareye
yayılınca kare başına 0.02 px düşer. 0.02 px'lik bir kayma 1 px'e yuvarlandığı
için görüntü ~50 karede bir ANİDEN 1 px zıplar. İnsan gözü bunu "titreme"
olarak algılar. Ayrıca `crop` önce kırpıp sonra `zoompan` yeniden örneklediği
için çift yeniden örnekleme (soft/alias) oluşur.

Bu motor:
  1. Her kaynağı BİR KEZ 2560x1440'a LANCZOS ile büyütür (kalite kaybı yok).
  2. Her kare için kırpma penceresini KAYAN NOKTA olarak hesaplar ve tek
     seferde BICUBIC ile 1920x1080'e indirir (sub-pixel, titreme yok).
  3. Hareketi ease-in-out eğrisiyle yumuşatır (sabit hız mekanik durur).
  4. Geçişleri piksel düzeyinde çapraz erimeyle yapar (ffmpeg xfade yerine).

Çıktı doğrudan ffmpeg'e ham rgb24 olarak boru ile verilir.

Kullanim:
    .venv/bin/python scripts/render_video.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
STAGE = Path(os.environ.get(
    "MARS_VIDEO_STAGE",
    "/private/var/folders/v_/vcr_n0s153d9mxt1fgnb2fyw0000gn/T/mars-video",
))
ASSETS = Path(os.environ.get("MARS_VIDEO_ASSETS", STAGE / "assets"))
# Mastarlanmis ses (loudnorm -16 LUFS) varsa onu kullan; yoksa ham mp3.
AUDIO = next((p for p in (STAGE / "ses_master.wav", STAGE / "ses.mp3") if p.exists()),
             STAGE / "ses.mp3")
SRT = ROOT / "docs" / "video" / "MARS_tanitim.srt"
SCENES_JSON = ROOT / "docs" / "video" / "sahneler.json"
OUT = STAGE / "MARS_tanitim.mp4"

W, H = 1920, 1080
FPS = 30
UP_W, UP_H = 2560, 1440          # tek seferlik büyütme hedefi
MAX_ZOOM = 1.085                 # abartısız, kurumsal bir hareket

# Sahne -> görsel dizisi. Bir sahnede 2 görsel varsa aralarında yumuşak
# geçiş yapılır; sahneler arasında daha uzun erime.
SCENE_VISUALS: list[list[str]] = [
    ["card-title", "01-screener"],
    ["card-threshold"],
    ["01-mimari", "02-analysis"],
    ["03-waterfall", "02-analysis"],
    ["fig-auc", "fig-ablation"],
    ["fig-kalibrasyon", "fig-sinyaller"],
    ["card-closing"],
]

DISSOLVE_INSIDE = 0.55     # sahne içi görsel değişimi
DISSOLVE_BETWEEN = 0.85    # sahneler arası
FADE_IN = 0.60             # siyahtan açılış
FADE_OUT = 0.90            # siyaha kapanış

# frame_at içinde toplam süreye erişim için modül düzeyi (main'de atanır)
total_dur = 0.0


# ================================================================ yardımcılar
def ease_in_out(t: float) -> float:
    """Kübik ease-in-out. t=0 -> 0, t=1 -> 1, türev uçlarda 0 (yumuşak duruş)."""
    t = max(0.0, min(1.0, t))
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


def load_source(name: str) -> Image.Image:
    """Kaynağı bir kez büyütüp RGB'ye çevirir (önbellekli)."""
    p = ASSETS / f"{name}.png"
    if not p.exists():
        raise SystemExit(f"Görsel yok: {p}")
    im = Image.open(p).convert("RGB")
    # En-boy oranı 16:9 değilse kırp (kenarlardan eşit), sonra büyüt.
    ar_src = im.width / im.height
    ar_dst = W / H
    if abs(ar_src - ar_dst) > 1e-6:
        if ar_src > ar_dst:      # fazla geniş -> yanlardan kırp
            new_w = int(round(im.height * ar_dst))
            off = (im.width - new_w) // 2
            im = im.crop((off, 0, off + new_w, im.height))
        else:                    # fazla uzun -> üst/alttan kırp
            new_h = int(round(im.width / ar_dst))
            off = (im.height - new_h) // 2
            im = im.crop((0, off, im.width, off + new_h))
    return im.resize((UP_W, UP_H), Image.LANCZOS)


def motion_view(name: str, t_norm: float, variant: int) -> Image.Image:
    """Sub-pixel kırpma + tek yeniden örnekleme ile 1920x1080 kare üretir.

    t_norm: 0..1 (shot içindeki konum). variant: hareketin yönünü belirler.
    """
    src = _CACHE[name]
    e = ease_in_out(t_norm)

    # Zoom: hafif içeri itiş, alternatif shot'larda geri çekilme.
    if variant % 2 == 0:
        z = 1.0 + (MAX_ZOOM - 1.0) * e
    else:
        z = MAX_ZOOM - (MAX_ZOOM - 1.0) * e

    # Pan: normalize edilmiş merkez kayması (küçük, abartısız).
    # Yönler sırayla değişir -> monotonluk kırılır.
    dirs = [(0.0, -1.0), (1.0, 0.0), (0.0, 1.0), (-1.0, 0.0)]
    dx, dy = dirs[variant % 4]
    amp = 0.020                       # kaynak genişliğinin %2'si kadar kayma
    cx = 0.5 + dx * amp * (e - 0.5) * 2
    cy = 0.5 + dy * amp * (e - 0.5) * 2

    vw = UP_W / z
    vh = UP_H / z
    x0 = cx * UP_W - vw / 2
    y0 = cy * UP_H - vh / 2
    # Kaynak dışına taşmayı engelle
    x0 = max(0.0, min(UP_W - vw, x0))
    y0 = max(0.0, min(UP_H - vh, y0))

    return src.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + vw, y0 + vh))


_CACHE: dict[str, Image.Image] = {}


# ================================================================ altyazı
FONT_DIR = Path("/System/Library/Fonts")
AVENIR = FONT_DIR / "Avenir Next.ttc"


def sub_font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(str(AVENIR), size, index=5)   # Medium
    except Exception:  # noqa: BLE001
        return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", size)


def read_srt(path: Path) -> list[tuple[float, float, str]]:
    out = []
    for block in path.read_text(encoding="utf-8").strip().split("\n\n"):
        lines = block.strip().splitlines()
        if len(lines) < 3:
            continue
        a, _, b = lines[1].partition(" --> ")

        def sec(s: str) -> float:
            hh, mm, rest = s.strip().replace(",", ".").split(":")
            return int(hh) * 3600 + int(mm) * 60 + float(rest)

        out.append((sec(a), sec(b), " ".join(lines[2:]).strip()))
    return out


def build_sub_strips(cues: list[tuple[float, float, str]]) -> list[Image.Image]:
    """Her altyazı için şeffaf RGBA şerit üretir (tek seferlik)."""
    font = sub_font(41)
    strips: list[Image.Image] = []
    probe = ImageDraw.Draw(Image.new("RGBA", (8, 8)))
    max_w = W - 260

    for _, _, text in cues:
        words = text.split()
        lines: list[str] = []
        cur = ""
        for w_ in words:
            trial = (cur + " " + w_).strip()
            if probe.textbbox((0, 0), trial, font=font)[2] <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w_
        if cur:
            lines.append(cur)
        if len(lines) > 2:                     # en fazla iki satır
            lines = [lines[0], " ".join(lines[1:])]

        lh = 62
        widths = [probe.textbbox((0, 0), ln, font=font)[2] for ln in lines]
        box_w = min(W - 100, max(widths) + 96)
        box_h = lh * len(lines) + 52

        strip = Image.new("RGBA", (W, box_h + 28), (0, 0, 0, 0))
        d = ImageDraw.Draw(strip)
        x0 = (W - box_w) // 2
        y0 = 14
        d.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=18,
                            fill=(26, 31, 41, 246),
                            outline=(64, 74, 92, 255), width=2)
        for i, ln in enumerate(lines):
            wtxt = probe.textbbox((0, 0), ln, font=font)[2]
            d.text(((W - wtxt) // 2, y0 + 26 + i * lh), ln, font=font,
                   fill=(232, 235, 242, 255))
        strips.append(strip)
    return strips


# ================================================================ zaman çizelgesi
def build_timeline():
    """(başlangıç, bitiş, görsel_adı, shot_index, sahne_index) listesi."""
    meta = json.loads(SCENES_JSON.read_text(encoding="utf-8"))
    scenes = meta["scenes"]
    if len(scenes) != len(SCENE_VISUALS):
        raise SystemExit(f"{len(scenes)} sahne var, {len(SCENE_VISUALS)} görsel grubu tanımlı")

    shots = []
    for si, (scene, group) in enumerate(zip(scenes, SCENE_VISUALS)):
        s0, s1 = scene["start"], scene["end"]
        dur = (s1 - s0) / len(group)
        for gi, name in enumerate(group):
            a = s0 + gi * dur
            b = a + dur
            shots.append((a, b, name, si * 10 + gi, si))
    return shots, meta["total"]


def frame_at(t: float, shots, strips, cues) -> Image.Image:
    """t anındaki tam kareyi üretir (hareket + çapraz erime + altyazı)."""
    # Bu ana denk gelen shot(lar)
    cur = None
    for i, (a, b, name, var, si) in enumerate(shots):
        if a <= t < b:
            cur = i
            break
    if cur is None:
        cur = len(shots) - 1

    a, b, name, var, si = shots[cur]
    tnorm = (t - a) / max(1e-6, (b - a))
    base = motion_view(name, tnorm, var)

    # --- çapraz erime: shot'un sonuna yaklaşınca sonrakiyle karıştır
    nxt = cur + 1
    if nxt < len(shots):
        na, nb, nname, nvar, nsi = shots[nxt]
        is_between_scenes = nsi != si
        d = DISSOLVE_BETWEEN if is_between_scenes else DISSOLVE_INSIDE
        # erime shot sonunun d saniyesinde başlar (zaman kayması olmadan)
        start_blend = b - d / 2
        if t >= start_blend:
            k = (t - start_blend) / max(1e-6, d / 2)
            k = ease_in_out(min(1.0, k))
            ntnorm = (t - na) / max(1e-6, (nb - na))
            # Sonraki görselin ilk anını erken hesapla; hareket sıfırdan başlar
            nframe = motion_view(nname, max(0.0, ntnorm), nvar)
            base = Image.blend(base, nframe, k)
            # Sinematik incelik: erimenin tepe noktasında çok hafif blur.
            # Saf lineer erime "yapıştırma" gibi durur; hafif blur iki görüntüyü
            # optik olarak kaynaştırır (film geçişlerinde standart bir numara).
            peak = 1.0 - abs(2 * k - 1.0)      # k=0.5'te 1.0
            if peak > 0.05:
                r = 1.15 * peak
                base = base.filter(ImageFilter.GaussianBlur(radius=r))

    # --- giriş/çıkış karartması (fade from/to black)
    if t < FADE_IN:
        f = t / FADE_IN
        base = Image.blend(Image.new("RGB", base.size, (0, 0, 0)), base,
                           ease_in_out(f))
    elif t > total_dur - FADE_OUT:
        f = (total_dur - t) / FADE_OUT
        base = Image.blend(Image.new("RGB", base.size, (0, 0, 0)), base,
                           ease_in_out(max(0.0, f)))

    # --- altyazı
    # TUZAK: strip.convert("RGB") alfa kanalını ATAR. Kutu dolgusu (8,10,14)
    # zemine (10,12,17) neredeyse eşit olduğu için kutu görünmez olur.
    # Doğrusu: RGBA tuval üzerinde alpha_composite, sonra RGB'ye dön.
    for i, (c0, c1, _text) in enumerate(cues):
        if c0 <= t < c1:
            strip = strips[i]
            y = H - strip.height - 108
            rgba = base.convert("RGBA")
            rgba.alpha_composite(strip, (0, y))
            base = rgba.convert("RGB")
            break

    return base


# ================================================================ ana akış
def main() -> int:
    if not AUDIO.exists():
        raise SystemExit(f"Ses dosyası yok: {AUDIO}")

    global total_dur
    shots, total = build_timeline()
    total_dur = total
    cues = read_srt(SRT)
    strips = build_sub_strips(cues)

    # Kaynakları önceden yükle/büyüt (ilk karede gecikme olmasın)
    for group in SCENE_VISUALS:
        for n in group:
            _CACHE[n] = load_source(n)
    print(f"Kaynak {len(_CACHE)} görsel hazır ({UP_W}x{UP_H})")

    n_frames = int(round(total * FPS))
    print(f"Render: {n_frames} kare · {total:.1f} sn · {FPS} fps")

    out_tmp = STAGE / "_video_sessiz.mp4"
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19",
         "-pix_fmt", "yuv420p", str(out_tmp)],
        stdin=subprocess.PIPE,
    )

    step = max(1, n_frames // 20)
    for i in range(n_frames):
        t = i / FPS
        fr = frame_at(t, shots, strips, cues)
        ff.stdin.write(fr.tobytes())
        if i % step == 0:
            pct = 100 * i / n_frames
            print(f"  %{pct:5.1f}  ({i}/{n_frames})", flush=True)

    ff.stdin.close()
    rc = ff.wait()
    if rc != 0:
        raise SystemExit(f"ffmpeg hata kodu: {rc}")
    print("  görüntü tamam")

    # Ses ekle
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(out_tmp), "-i", str(AUDIO),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", str(OUT),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2000:])
        raise SystemExit(1)
    out_tmp.unlink(missing_ok=True)

    dur = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(OUT)], capture_output=True, text=True).stdout.strip())
    print(f"\n  çıktı : {OUT}")
    print(f"  süre  : {dur:.1f} sn ({int(dur // 60)}:{int(dur % 60):02d})")
    print(f"  boyut : {OUT.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
