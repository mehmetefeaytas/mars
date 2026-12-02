#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""MARS tanitim videosunu birlestirir (1920x1080, 30 fps, H.264 + AAC).

Girdiler (hepsi tek kaynaktan uretilir):
  * docs/video/sahneler.json   -> sahne zaman cizelgesi (build_video_script.py)
  * video/ses.mp3              -> edge-tts seslendirmesi
  * docs/video/MARS_tanitim.srt-> altyazi (drawtext ile yakilir; libass gerekmez)
  * video/assets/*.png         -> gercek uygulama kareleri + uretilen kartlar

Neden ffmpeg filtre grafigi? Her sahne icin ayri ffmpeg cagrisi yapmak yerine
tek gecisde birlestiriyoruz: zoompan her sahneye Ken Burns hareketi veriyor,
sonra xfade ile sahneler arasi erime uygulaniyor. Altyazi filtre zincirinin
en sonunda yakiliyor ki gecislerden etkilenmesin.

Kullanim:
    .venv/bin/python scripts/build_video.py
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGE = Path(os.environ.get(
    "MARS_VIDEO_STAGE",
    "/private/var/folders/v_/vcr_n0s153d9mxt1fgnb2fyw0000gn/T/mars-video",
))
ASSETS = STAGE / "assets"
AUDIO = STAGE / "ses.mp3"
SRT = ROOT / "docs" / "video" / "MARS_tanitim.srt"
SCENES_JSON = ROOT / "docs" / "video" / "sahneler.json"
OUT = STAGE / "MARS_tanitim.mp4"

FPS = 30
W, H = 1920, 1080
XFADE = 0.45          # sahne gecisi (saniye)

# Sahne -> gorsel eslemesi. Her sahne bir veya iki kareden olusur.
SCENE_VISUALS: list[list[str]] = [
    ["card-title", "01-screener"],                  # 1 kanca
    ["card-threshold"],                             # 2 esik
    ["01-mimari", "02-analysis"],                   # 3 cozum
    ["03-waterfall", "02-analysis"],                # 4 aciklanabilirlik
    ["fig-auc", "fig-ablation"],                    # 5 sonuclar (koyu tema)
    ["fig-kalibrasyon", "fig-sinyaller"],           # 6 oz elestiri (koyu tema)
    ["card-closing"],                               # 7 kapanis
]

# Font: altyazi icin Arial (Turkce glifleri tam)
FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
]


def find_font() -> str:
    for c in FONT_CANDIDATES:
        if Path(c).exists():
            return c
    raise SystemExit("Arial fontu bulunamadi")


def run(cmd: list[str], label: str) -> None:
    print(f"  [{label}] ", end="", flush=True)
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        print("HATA")
        print(p.stderr[-4000:])
        raise SystemExit(1)
    print("ok")


def read_srt(path: Path) -> list[tuple[float, float, str]]:
    """SRT -> [(baslangic, bitis, metin)]"""
    blocks = path.read_text(encoding="utf-8").strip().split("\n\n")
    out = []
    for b in blocks:
        lines = b.strip().splitlines()
        if len(lines) < 3:
            continue
        ts = lines[1]
        a, _, c = ts.partition(" --> ")

        def sec(s: str) -> float:
            hh, mm, rest = s.strip().replace(",", ".").split(":")
            return int(hh) * 3600 + int(mm) * 60 + float(rest)

        text = " ".join(lines[2:]).strip()
        out.append((sec(a), sec(c), text))
    return out


def main() -> int:
    font = find_font()
    meta = json.loads(SCENES_JSON.read_text(encoding="utf-8"))
    scenes = meta["scenes"]
    total = meta["total"]

    if not AUDIO.exists():
        raise SystemExit(f"Ses dosyasi yok: {AUDIO}")
    for name in {n for group in SCENE_VISUALS for n in group}:
        if not (ASSETS / f"{name}.png").exists():
            raise SystemExit(f"Gorsel yok: {ASSETS / (name + '.png')}")

    n = len(scenes)
    assert len(SCENE_VISUALS) == n, f"{n} sahne var, {len(SCENE_VISUALS)} gorsel grubu tanimli"

    print(f"Video birlestiriliyor: {n} sahne · {total:.1f} sn · {W}x{H}@{FPS}")

    # ---------------------------------------------------------------- girdiler
    inputs: list[str] = []
    for group in SCENE_VISUALS:
        for name in group:
            inputs += ["-loop", "1", "-framerate", str(FPS),
                       "-t", f"{total + 5:.3f}", "-i", str(ASSETS / f"{name}.png")]
    inputs += ["-i", str(AUDIO)]

    # ---------------------------------------------------------------- sureler
    # Her gorselin suresi: sahne suresi gruba bolunur.
    dur_list: list[float] = []
    for scene, group in zip(scenes, SCENE_VISUALS):
        for _ in group:
            dur_list.append(scene["duration"] / len(group))

    # xfade her geciste XFADE kadar sure "yer", yani video sesten kisa kalir.
    # Kaybedilen sureyi kliplere esit dagitiyoruz; boylece video toplami tam
    # olarak ses suresine esit olur ve altyazi zamanlari DOGRUDAN kullanilir.
    lost = (len(dur_list) - 1) * XFADE
    pad = lost / len(dur_list)
    dur_list = [d + pad for d in dur_list]

    # ---------------------------------------------------------------- filtre
    # Her gorsel icin: olcekle/doldur -> Ken Burns (zoompan) -> trim
    chains: list[str] = []
    idx = 0
    clip_labels: list[str] = []
    for i, dur in enumerate(dur_list):
        # Ken Burns: yon degisimli hafif zoom (1.0 <-> 1.10)
        zdir = "min(zoom+0.00022,1.06)" if i % 2 == 0 else "max(zoom-0.00022,1.0)"
        frames = max(2, int(round(dur * FPS)))
        chains.append(
            f"[{idx}:v]scale={W}:{H}:force_original_aspect_ratio=increase,"
            f"crop={W}:{H},setsar=1,"
            f"zoompan=z='{zdir}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={frames}:s={W}x{H}:fps={FPS},"
            f"trim=duration={dur:.3f},setpts=PTS-STARTPTS,"
            f"format=yuv420p[v{idx}]"
        )
        clip_labels.append(f"[v{idx}]")
        idx += 1

    # ---------------------------------------------------------------- gecisler
    cur = clip_labels[0]
    acc = dur_list[0]
    for k in range(1, len(clip_labels)):
        out_label = f"[x{k}]"
        offset = acc - XFADE
        chains.append(
            f"{cur}{clip_labels[k]}xfade=transition=fade:duration={XFADE}:"
            f"offset={offset:.3f}{out_label}"
        )
        acc = offset + dur_list[k]
        cur = out_label
    video_total = acc

    # ---------------------------------------------------------------- altyazi
    # Bu ffmpeg derlemesinde `drawtext` YOK (freetype destegi kapali).
    # Bu yuzden altyazilari Pillow ile seffaf PNG katmanlari olarak uretip
    # `overlay` filtresiyle zamanlamali olarak bindiriyoruz. Esdeger sonuc,
    # hicbir harici filtre bagimliligi yok.
    from PIL import Image, ImageDraw, ImageFont

    subs = read_srt(SRT)
    subdir = STAGE / "subs"
    if subdir.exists():
        shutil.rmtree(subdir)
    subdir.mkdir(parents=True)

    STRIP_H = 168
    try:
        font_obj = ImageFont.truetype(font, 40)
    except Exception:  # noqa: BLE001
        font_obj = ImageFont.load_default()

    def wrap_two(text: str, max_w: int) -> list[str]:
        """Uzun altyaziyi en fazla iki satira boler (okunabilirlik)."""
        words = text.split()
        probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        measure = lambda s: probe.textbbox((0, 0), s, font=font_obj)[2]
        if measure(text) <= max_w:
            return [text]
        best, best_diff = None, 1e18
        for k in range(1, len(words)):
            l1 = " ".join(words[:k])
            l2 = " ".join(words[k:])
            w1, w2 = measure(l1), measure(l2)
            if w1 > max_w or w2 > max_w:
                continue
            diff = abs(w1 - w2)
            if diff < best_diff:
                best, best_diff = (l1, l2), diff
        if best is None:
            # ikisi de sigmiyor: en uzun ilk satiri kullan (tasarsa tasar)
            return [text]
        return list(best)

    MAX_TEXT_W = W - 200

    def make_strip(text: str) -> Path:
        lines = wrap_two(text, MAX_TEXT_W)
        img = Image.new("RGBA", (W, STRIP_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        widths = [probe.textbbox((0, 0), ln, font=font_obj)[2] for ln in lines]
        box_w = min(W - 80, max(widths) + 56)
        lh = 48
        box_h = lh * len(lines) + 34
        x0 = (W - box_w) // 2
        y0 = 10
        d.rounded_rectangle([x0, y0, x0 + box_w, y0 + box_h], radius=14,
                            fill=(0, 0, 0, 186))
        for i, ln in enumerate(lines):
            wtxt = probe.textbbox((0, 0), ln, font=font_obj)[2]
            d.text(((W - wtxt) // 2, y0 + 17 + i * lh), ln,
                   font=font_obj, fill=(255, 255, 255, 255))
        p = subdir / f"strip_{len(list(subdir.glob('strip_*.png'))):03d}.png"
        img.save(p)
        return p

    sub_inputs: list[str] = []
    sub_overlays: list[str] = []
    base_idx = idx + 1          # +1: ses dosyasi bir girdi slotu kapliyor
    for i, (a, b, text) in enumerate(subs):
        p = make_strip(text)
        dur = max(0.4, b - a)
        # Her altyazi yalnizca KENDI suresi kadar dongude tutulur ve PTS'i
        # baslangic anina kaydirilir. 45 adet tam uzunlukta katman decode
        # etmek yerine toplam ~182 sn'lik kucuk klipler kullanilir (bellek).
        sub_inputs += ["-loop", "1", "-framerate", str(FPS),
                       "-t", f"{dur:.3f}", "-i", str(p)]
        inp_idx = base_idx + i
        chains.append(
            f"[{inp_idx}:v]setpts=PTS-STARTPTS+{a:.3f}/TB[s{i}]"
        )
        prev = cur if i == 0 else f"[o{i-1}]"
        sub_overlays.append(
            f"{prev}[s{i}]overlay=0:H-h:enable='between(t,{a:.3f},{b:.3f})'[o{i}]"
        )
    chains.extend(sub_overlays)
    tail = f"[o{len(subs)-1}]" if subs else cur
    chains.append(f"{tail}format=yuv420p[vout]")
    inputs.extend(sub_inputs)

    filter_complex = ";".join(chains)

    # ---------------------------------------------------------------- calistir
    out_tmp = STAGE / "_video_sessiz.mp4"
    cmd = (
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
        + inputs
        + ["-filter_complex", filter_complex,
           "-map", "[vout]", "-an",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", "-r", str(FPS),
           str(out_tmp)]
    )
    run(cmd, "görüntü")

    # Ses + goruntu
    cmd2 = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(out_tmp), "-i", str(AUDIO),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        str(OUT),
    ]
    run(cmd2, "ses")

    out_tmp.unlink(missing_ok=True)

    # ---------------------------------------------------------------- rapor
    d = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(OUT)],
        capture_output=True, text=True).stdout.strip())
    size = OUT.stat().st_size / 1e6
    print(f"\n  cikti : {OUT}")
    print(f"  sure  : {d:.1f} sn ({int(d // 60)}:{int(d % 60):02d})")
    print(f"  boyut : {size:.1f} MB")
    print(f"  altyazi: {len(subs)} kunye")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
