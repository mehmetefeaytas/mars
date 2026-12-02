#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""MARS tanitim videosu icin 1920x1080 kartlar (Pillow, tasarim sistemi).

Uretilenler:
    card-title.png       acilis kartI
    card-threshold.png   esik matematigi (normal vs t4)
    card-closing.png     kapanis + katki selalesi

Neden Pillow? Kartlar video icinde 1-2 saniye gorunuyor; tipografi, hizalama
ve bosluklar Matplotlib'in eksen varsayilanlarindan degil, bu dosyadaki
token'lardan gelmeli. Egri/alan grafigi de scipy ile hesaplanip Pillow
poligonu olarak ciziliyor.

Cikti dizini: MARS_VIDEO_ASSETS (yoksa <repo>/video/assets).
iCloud yazma gecikmesi icin testte gecici dizin kullanin:
    MARS_VIDEO_ASSETS=/private/var/.../mars-video/assets \\
        .venv/bin/python scripts/make_video_cards.py

Tasarim dili uygulama arayuzuyla ayni: koyu zemin, amber vurgu, ince
ayiricilar, yuvarlatilmis paneller ve yumusak golge.
"""

from __future__ import annotations

import json
import os
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from scipy import stats

# --------------------------------------------------------------------------- #
# Yollar
# --------------------------------------------------------------------------- #

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("MARS_VIDEO_ASSETS", ROOT / "video" / "assets"))
CASE_JSON = ROOT / "docs" / "figures" / "case.json"

# --------------------------------------------------------------------------- #
# Tasarim token'lari
# --------------------------------------------------------------------------- #

W, H = 1920, 1080


class C:
    """Renk paleti (uygulama arayuzuyle birebir)."""

    BG = "#0A0C11"
    PANEL = "#12151C"
    AMBER = "#F7941D"
    TEXT = "#E8EBF2"
    MUTED = "#8A97B0"
    FAINT = "#3A4250"
    GHOST = "#2A3140"
    GRID = "#1E2430"
    GREEN = "#3FB68B"
    RED = "#EF5350"
    BLUE = "#3B82F6"
    PURPLE = "#8B7BE8"


# Izgara: 12 kolon, 24 px oluk, 96 px kenar boslugu.
MARGIN = 96
GUTTER = 24
NCOLS = 12
TOP_SAFE = 72
BOTTOM_SAFE = 200
COL_W = (W - 2 * MARGIN - (NCOLS - 1) * GUTTER) // NCOLS  # 122
CONTENT_RIGHT = W - MARGIN
CONTENT_BOTTOM = H - BOTTOM_SAFE

# Tipografi: Avenir Next, agirliga gore TTC indeksleri.
FONT_PATH = Path("/System/Library/Fonts/Avenir Next.ttc")
FONT_INDEX = {"bold": 0, "demi": 2, "medium": 5, "regular": 7}

Z = 3.0          # esik (standart sapma)
DF = 4           # t dagilimi serbestlik derecesi
OBS = 28_800     # gozlem sayisi


def col_x(i: int) -> int:
    """i. kolonun sol kenari (0 tabanli)."""
    return MARGIN + i * (COL_W + GUTTER)


def col_span(i: int, n: int) -> tuple[int, int]:
    """i. kolondan n kolonluk alan: (x, genislik)."""
    return col_x(i), n * COL_W + (n - 1) * GUTTER


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def mix(fg: str, bg: str, alpha: float) -> tuple[int, int, int]:
    """bg uzerine fg'yi alpha oraninda karistirir (saydamlik yerine duz renk)."""
    f, b = hex_rgb(fg), hex_rgb(bg)
    return tuple(round(b[i] + (f[i] - b[i]) * alpha) for i in range(3))


def fmt_tr(value: float, digits: int = 0) -> str:
    """Turkce sayi bicimi: 28800 -> 28.800, 14.77 -> 14,8."""
    text = f"{value:,.{digits}f}"
    return text.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


@lru_cache(maxsize=None)
def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    if not FONT_PATH.exists():
        raise SystemExit(f"Avenir Next bulunamadi: {FONT_PATH}")
    return ImageFont.truetype(str(FONT_PATH), size=size, index=FONT_INDEX[weight])


# --------------------------------------------------------------------------- #
# Cizim yardimcilari
# --------------------------------------------------------------------------- #

def new_canvas() -> Image.Image:
    return Image.new("RGBA", (W, H), C.BG)


def panel(
    base: Image.Image,
    box: tuple[int, int, int, int],
    *,
    radius: int = 20,
    fill: str = C.PANEL,
    outline: str = C.GHOST,
    shadow: bool = True,
) -> None:
    """Kose yaricapi yuksek panel + gercek (blur'lu, kaydirilmis) golge.

    Golge, alt guvenli alanin (200 px) altina tasmaz; altyazi seridi oraya
    binecek. Kenarlar 2x supersample ile anti-aliased cizilir.
    """
    x0, y0, x1, y1 = box

    if shadow:
        layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(layer)
        sd.rounded_rectangle(
            (x0, y0 + 16, x1, y1 + 16),
            radius=radius,
            fill=(0, 0, 0, 150),
        )
        layer = layer.filter(ImageFilter.GaussianBlur(28))
        # Guvenli alanin altini temizle.
        ImageDraw.Draw(layer).rectangle(
            (0, CONTENT_BOTTOM, W, H), fill=(0, 0, 0, 0)
        )
        base.alpha_composite(layer)

    bw, bh = x1 - x0, y1 - y0
    scale = 2
    layer = Image.new("RGBA", (bw * scale, bh * scale), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle(
        (0, 0, bw * scale - 1, bh * scale - 1),
        radius=radius * scale,
        fill=fill,
        outline=outline,
        width=scale,
    )
    base.alpha_composite(layer.resize((bw, bh), Image.LANCZOS), (x0, y0))


def rounded_bar(
    base: Image.Image,
    box: tuple[int, int, int, int],
    *,
    radius: int,
    fill: tuple[int, int, int] | str,
    outline: tuple[int, int, int] | str | None = None,
) -> None:
    """Kucuk yuvarlatilmis dikdortgen (bar / etiket) - anti-aliased."""
    x0, y0, x1, y1 = box
    w, h = max(1, x1 - x0), max(1, y1 - y0)
    scale = 2
    layer = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle(
        (0, 0, w * scale - 1, h * scale - 1),
        radius=min(radius, h // 2) * scale,
        fill=fill,
        outline=outline,
        width=scale if outline else 1,
    )
    base.alpha_composite(layer.resize((w, h), Image.LANCZOS), (x0, y0))


def dot(base: Image.Image, center: tuple[int, int], radius: int, color: str) -> None:
    """Renkli nokta + cok hafif hale."""
    cx, cy = center
    halo = mix(color, C.PANEL, 0.16)
    rounded_bar(
        base,
        (cx - radius - 4, cy - radius - 4, cx + radius + 4, cy + radius + 4),
        radius=radius + 4,
        fill=halo,
    )
    rounded_bar(
        base, (cx - radius, cy - radius, cx + radius, cy + radius),
        radius=radius, fill=color,
    )


def text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    s: str,
    f: ImageFont.FreeTypeFont,
    fill: str,
    anchor: str = "la",
) -> None:
    draw.text(xy, s, font=f, fill=fill, anchor=anchor)


def text_rotated(
    base: Image.Image,
    xy: tuple[int, int],
    s: str,
    f: ImageFont.FreeTypeFont,
    fill: str,
) -> None:
    """Sola yaslanmis dikey eksen etiketi (90 derece, saat yonu tersi)."""
    w = int(f.getlength(s)) + 8
    h = f.size + 10
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((4, 2), s, font=f, fill=fill)
    base.alpha_composite(layer.rotate(90, expand=True), xy)


def tracked_width(f: ImageFont.FreeTypeFont, s: str, tracking: float) -> float:
    return sum(f.getlength(ch) for ch in s) + tracking * max(0, len(s) - 1)


def tracked(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    s: str,
    f: ImageFont.FreeTypeFont,
    fill: str,
    tracking: float = 2.0,
    right: bool = False,
) -> None:
    """Harf araligi verilmis kucuk etiket (terminal hissi)."""
    x, y = xy
    if right:
        x -= tracked_width(f, s, tracking)
    for ch in s:
        draw.text((x, y), ch, font=f, fill=fill, anchor="la")
        x += f.getlength(ch) + tracking


def hairline(
    draw: ImageDraw.ImageDraw,
    x0: float,
    x1: float,
    y: float,
    color: str = C.GRID,
) -> None:
    draw.line((x0, y, x1, y), fill=color, width=1)


def eyebrow(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    label: str,
    color: str = C.AMBER,
) -> None:
    """Amber kisa cizgi + buyuk harfli bolum etiketi."""
    draw.rectangle((x, y + 10, x + 22, y + 12), fill=color)
    tracked(draw, (x + 36, y), label, font("demi", 14), C.MUTED, 1.9)


def mars_mark(draw: ImageDraw.ImageDraw) -> None:
    """Sag ustte cok soluk kurum isareti."""
    tracked(
        draw, (CONTENT_RIGHT, TOP_SAFE + 4), "MARS",
        font("demi", 20), C.FAINT, 4.2, right=True,
    )


def plot_layer(
    base: Image.Image,
    box: tuple[int, int, int, int],
    render,
) -> None:
    """Egri/alan grafigini 2x cizip kuculten yardimci (anti-aliasing)."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    scale = 2
    layer = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    render(ImageDraw.Draw(layer), w, h, scale)
    base.alpha_composite(layer.resize((w, h), Image.LANCZOS), (x0, y0))


# --------------------------------------------------------------------------- #
# 1. Kart - acilis
# --------------------------------------------------------------------------- #

def card_title() -> Image.Image:
    img = new_canvas()
    d = ImageDraw.Draw(img)
    mars_mark(d)

    left_w = col_span(0, 8)[1]           # 1144 px: metin bloku
    card_x, card_w = col_span(8, 4)      # 560 px: uc etiket karti

    eyebrow(d, MARGIN, 176, "BIST · PİYASA ANOMALİSİ")
    text(d, (MARGIN, 240), "Bir hisse %9 yükseldi.",
         font("demi", 96), C.TEXT)

    text(d, (MARGIN, 372), "Haber mi? Tahta mı? Manipülasyon mu?",
         font("medium", 56), C.AMBER)

    # Ince alt cizgi: baslik blogunu alttaki tek satirlik aciklamadan ayirir.
    rounded_bar(img, (MARGIN, 482, MARGIN + 96, 484), radius=1,
                fill=mix(C.AMBER, C.BG, 0.85))

    text(d, (MARGIN, 530),
         "Aynı gözlem · üç farklı hikâye · üç farklı müdahale",
         font("regular", 26), C.MUTED)

    # Sag taraf: ayni gozlemin uc okumasini renk kodlu etiketlerle goster.
    tracked(d, (card_x, 176), "ÜÇ FARKLI HİKÂYE",
            font("demi", 14), C.MUTED, 1.9)

    rows = [
        ("Meşru", "haber akışı", C.GREEN),
        ("Likidite", "tahta etkisi", C.BLUE),
        ("Şüpheli", "desen + hacim", C.RED),
    ]
    chip_h, gap, top = 112, 20, 210
    for i, (label, note, color) in enumerate(rows):
        y = top + i * (chip_h + gap)
        panel(
            img, (card_x, y, card_x + card_w, y + chip_h),
            radius=16,
            fill=mix(color, C.PANEL, 0.05),
            outline=mix(color, C.PANEL, 0.30),
            shadow=False,
        )
        dot(img, (card_x + 34, y + chip_h // 2), 6, color)
        text(d, (card_x + 60, y + chip_h // 2), label,
             font("medium", 30), C.TEXT, anchor="lm")
        text(d, (card_x + card_w - 26, y + chip_h // 2), note,
             font("regular", 17), C.MUTED, anchor="rm")

    return img


# --------------------------------------------------------------------------- #
# 2. Kart - esik matematigi
# --------------------------------------------------------------------------- #

def tail_stats() -> tuple[float, float, int, int]:
    """Kuyruk olasiliklari ve beklenen vaka sayilari.

    Notlar ekranda 4-5 ondaliga yuvarlanmis gosterildigi icin sayimlar da
    ayni degerlerden turetilir; boylece "0,0200 -> 576" tutarli kalir.
    """
    p_gauss = round(float(stats.norm.sf(Z)), 5)          # 0,00135
    p_t = round(float(stats.t.sf(Z, DF)), 4)             # 0,0200
    return p_gauss, p_t, round(p_gauss * OBS), round(p_t * OBS)


def card_threshold() -> Image.Image:
    img = new_canvas()
    d = ImageDraw.Draw(img)
    mars_mark(d)

    p_gauss, p_t, n_gauss, n_t = tail_stats()

    eyebrow(d, MARGIN, 150, "EŞİK MATEMATİĞİ")
    text(d, (MARGIN, 178), "Aynı eşik, iki farklı dünya",
         font("demi", 44), C.TEXT)
    text(d, (MARGIN, 240),
         f"z = {Z:g} kuralı · normal dağılım varsayımı ile kalın kuyruklu "
         "gerçek getiri",
         font("regular", 20), C.MUTED)

    # --- sol: egri paneli -------------------------------------------------- #
    px0, py0, px1, py1 = MARGIN, 300, col_x(8) - GUTTER, 790
    panel(img, (px0, py0, px1, py1), radius=20)

    # Panel ici grafik alani (sol tarafta dikey eksen etiketi icin pay birakir).
    plot = (212, 404, 1178, 720)
    xmin, xmax, ymax = -4.5, 4.5, 0.46

    def gx(z: float, w: float) -> float:
        return (z - xmin) / (xmax - xmin) * w

    def gy(v: float, h: float) -> float:
        return h - (v / ymax) * h

    # Egri ornekleri scipy ile hesaplanir; Matplotlib kullanilmaz.
    zs = [xmin + (xmax - xmin) * i / 400 for i in range(401)]
    normal = [(z, float(stats.norm.pdf(z))) for z in zs]
    t4 = [(z, float(stats.t.pdf(z, DF))) for z in zs]

    def render(ld: ImageDraw.ImageDraw, w: int, h: int, s: int) -> None:
        # Yatay izgara.
        for v in (0.1, 0.2, 0.3, 0.4):
            y = gy(v, h) * s
            ld.line((0, y, w * s, y), fill=C.GRID, width=s)
        # Dikey izgara (tam sayi z degerleri).
        for z in range(-4, 5):
            x = gx(z, w) * s
            ld.line((x, 0, x, h * s), fill=C.GRID, width=s)

        # Esik cizgisi (x konumu). Bolge tonlamasi YAPILMIYOR: tam yukseklikte
        # bir dikdortgen "vurgu kutusu" gibi duruyor ve istatistiksel anlami
        # yanlis aktariyor. Mesaji egri altindaki alan dolgusu ve bant veriyor.
        x_thr = gx(Z, w) * s

        # Kuyruk alanlari: once t4 (amber), sonra normal (soluk) ustune.
        # Gorunen fark = kalin kuyrugun urettigi fazladan yanlis pozitifler.
        def area(curve, color):
            pts = [(gx(z, w) * s, gy(v, h) * s) for z, v in curve if z >= Z]
            pts += [(gx(xmax, w) * s, gy(0, h) * s), (x_thr, gy(0, h) * s)]
            ld.polygon(pts, fill=color)

        # Kuyruk doldurma sirasi onemli: once t-4, sonra normal, en son fark.
        area(t4, mix(C.AMBER, C.PANEL, 0.50))
        area(normal, mix(C.MUTED, C.PANEL, 0.55))

        # Iki egri arasindaki fazla alan (t-4 eksi normal) en ustte kalir;
        # gorsel olarak "kalin kuyrugun urettigi fazladan yanlis pozitif".
        band = [(gx(z, w) * s, gy(v, h) * s) for z, v in t4 if z >= Z]
        band += [(gx(z, w) * s, gy(v, h) * s)
                 for z, v in reversed(normal) if z >= Z]
        ld.polygon(band, fill=mix(C.AMBER, C.PANEL, 0.85))

        # Egri cizgileri.
        for curve, color, width in ((normal, C.MUTED, 5), (t4, C.AMBER, 6)):
            pts = [(gx(z, w) * s, gy(v, h) * s) for z, v in curve]
            ld.line(pts, fill=color, width=width, joint="curve")

        # Esik: kesikli dikey cizgi.
        dash, gap, y = 10 * s, 7 * s, 0
        while y < h * s:
            ld.line((x_thr, y, x_thr, min(y + dash, h * s)),
                    fill=C.RED, width=2 * s)
            y += dash + gap
        # Esigin t4 egrisiyle kesisimi.
        r = 4 * s
        cy = gy(float(stats.t.pdf(Z, DF)), h) * s
        ld.ellipse((x_thr - r, cy - r, x_thr + r, cy + r), fill=C.RED)

    plot_layer(img, plot, render)

    # Eksen tabani + etiketler.
    hairline(d, plot[0], plot[2], plot[3], C.GHOST)
    for z in range(-4, 5):
        text(d, (plot[0] + gx(z, plot[2] - plot[0]), plot[3] + 12),
             str(z), font("regular", 14), C.FAINT, anchor="ma")
    for v in (0.1, 0.2, 0.3, 0.4):
        text(d, (plot[0] - 12, plot[1] + gy(v, plot[3] - plot[1])),
             fmt_tr(v, 1), font("regular", 12), C.FAINT, anchor="rm")
    text(d, (plot[2], plot[3] + 38), "standartlaştırılmış sapma (z)",
         font("regular", 13), C.FAINT, anchor="ra")
    text_rotated(img, (px0 + 24, (plot[1] + plot[3]) // 2 - 40),
                 "yoğunluk", font("regular", 13), C.FAINT)

    # Panelin ust bandi lejant icin ayrildi: egri adi + kuyruk olasiligi.
    lx, ly = px0 + 40, py0 + 34
    tracked(d, (lx, ly), "KUYRUK OLASILIĞI · z > 3",
            font("demi", 11), C.FAINT, 1.6)

    def legend_row(x: int, color: str, name: str, value: str) -> int:
        d.line((x, ly + 34, x + 22, ly + 34), fill=color, width=3)
        text(d, (x + 34, ly + 24), name, font("regular", 16), color)
        w = font("regular", 16).getlength(name)
        text(d, (x + 34 + w + 14, ly + 24), value,
             font("medium", 16), color)
        return int(x + 34 + w + 14 + font("medium", 16).getlength(value))

    nxt = legend_row(lx, C.MUTED, "Normal dağılım", fmt_tr(p_gauss, 5))
    legend_row(nxt + 56, C.AMBER, "t-4 · kalın kuyruk", fmt_tr(p_t, 4))

    # Esik etiketi (cizginin solunda).
    d.text((plot[0] + gx(Z, plot[2] - plot[0]) - 12, plot[1] + 6),
           f"eşik z = {Z:g}", font=font("demi", 15), fill=C.RED, anchor="rs")

    # --- kuyruk yakinlastirmasi -------------------------------------------- #
    # z = 3'te iki yogunluk da kucuk oldugu icin ana grafikte fark goze
    # carpmaz. Panelin bos kalan sag-ust kosesine, ayni verinin kuyruk
    # bolgesini 10x dikey olcekte gosteren bir ic grafik konur.
    ix0, iy0, ix1, iy1 = 812, 404, 1136, 556
    panel(img, (ix0, iy0, ix1, iy1), radius=12,
          fill=mix(C.PANEL, C.BG, 0.55), outline=C.GHOST, shadow=False)

    iz0, iz1, iymax = 2.5, 4.6, 0.023
    inner = (ix0 + 14, iy0 + 40, ix1 - 12, iy1 - 22)

    def igx(z: float, w: float) -> float:
        return (z - iz0) / (iz1 - iz0) * w

    def igy(v: float, h: float) -> float:
        return h - (v / iymax) * h

    def render_tail(ld: ImageDraw.ImageDraw, w: int, h: int, sc: int) -> None:
        thr = igx(Z, w) * sc

        def tail_area(curve, color):
            pts = [(igx(z, w) * sc, igy(v, h) * sc)
                   for z, v in curve if iz0 <= z <= iz1]
            pts += [(w * sc, h * sc), (thr, h * sc)]
            ld.polygon(pts, fill=color)

        tail_area(t4, mix(C.AMBER, C.PANEL, 0.60))
        tail_area(normal, mix(C.MUTED, C.PANEL, 0.60))

        # Fazla alan: t-4 eksi normal (yalnizca goze carpan fark).
        band = [(igx(z, w) * sc, igy(v, h) * sc)
                for z, v in t4 if z >= Z]
        band += [(igx(z, w) * sc, igy(v, h) * sc)
                 for z, v in reversed(normal) if z >= Z]
        ld.polygon(band, fill=mix(C.AMBER, C.PANEL, 0.90))

        for curve, color, width in ((normal, C.MUTED, 5), (t4, C.AMBER, 6)):
            pts = [(igx(z, w) * sc, igy(v, h) * sc)
                   for z, v in curve if iz0 <= z <= iz1]
            ld.line(pts, fill=color, width=width, joint="curve")

        dash, gap, y = 6 * sc, 5 * sc, 0
        while y < h * sc:
            ld.line((thr, y, thr, min(y + dash, h * sc)),
                    fill=C.RED, width=2 * sc)
            y += dash + gap

    plot_layer(img, inner, render_tail)

    tracked(d, (ix0 + 14, iy0 + 12), "KUYRUK · YAKINLAŞTIRMA",
            font("demi", 10), C.FAINT, 1.4)
    text(d, (ix1 - 12, iy0 + 12), f"z ∈ [{iz0:g}, {iz1:g}]",
         font("regular", 11), C.FAINT, anchor="ra")
    hairline(d, inner[0], inner[2], inner[3], C.GHOST)
    for z in (3, 4):
        text(d, (inner[0] + igx(z, inner[2] - inner[0]), inner[3] + 6),
             str(z), font("regular", 11), C.FAINT, anchor="ma")

    # --- sag: iki buyuk sayi ----------------------------------------------- #
    right = CONTENT_RIGHT

    def stat_block(top: int, caption: str, count: int,
                   prob: float, digits: int, dist: str, color: str) -> None:
        tracked(d, (col_x(8), top), caption, font("demi", 14), color, 1.9)
        baseline = top + 150
        d.text((right, baseline), str(count),
               font=font("demi", 132), fill=color, anchor="rs")
        text(d, (right, baseline + 34),
             f"uyarı · P({dist} > {Z:g}) = {fmt_tr(prob, digits)}"
             f" · {fmt_tr(OBS)} gözlem",
             font("regular", 16), C.MUTED, anchor="rs")

    stat_block(296, "GAUSS VARSAYIMI", n_gauss, p_gauss, 5, "z", C.MUTED)
    hairline(d, col_x(8), right, 540, C.GRID)
    stat_block(568, "KALIN KUYRUK · t4", n_t, p_t, 4, "t4", C.AMBER)

    # --- alt vurgu --------------------------------------------------------- #
    hairline(d, MARGIN, right, 812, C.GRID)
    ratio = n_t / n_gauss
    ratio_text = f"{fmt_tr(ratio, 1)}×"
    text(d, (MARGIN, 830), ratio_text, font("demi", 40), C.RED)
    rx = MARGIN + font("demi", 40).getlength(ratio_text)
    text(d, (rx + 14, 830), "daha fazla yanlış pozitif",
         font("demi", 40), C.TEXT)
    text(d, (right, 858), f"{fmt_tr(OBS)} gözlem · eşik z = {Z:g}",
         font("regular", 17), C.MUTED, anchor="rs")

    return img


# --------------------------------------------------------------------------- #
# 3. Kart - kapanis
# --------------------------------------------------------------------------- #

def load_waterfall() -> tuple[str, str, float, list[dict]]:
    """docs/figures/case.json -> (ticker, tarih, skor, katkilar)."""
    data = json.loads(CASE_JSON.read_text(encoding="utf-8"))
    rows = data.get("waterfall")
    if not rows:
        raise SystemExit(f"waterfall dizisi yok: {CASE_JSON}")
    return data["ticker"], data["date"], float(data["score"]), rows


def card_closing() -> Image.Image:
    img = new_canvas()
    d = ImageDraw.Draw(img)
    mars_mark(d)

    ticker, date, score, rows = load_waterfall()

    eyebrow(d, MARGIN, 208, "KAPANIŞ")

    lines = [
        ("On bir sinyal.", C.TEXT),
        ("Tek skor.", C.TEXT),
        ("Tam açıklama.", C.AMBER),
    ]
    for i, (line, color) in enumerate(lines):
        text(d, (MARGIN, 260 + i * 106), line, font("demi", 84), color)

    rounded_bar(img, (MARGIN, 596, MARGIN + 96, 598), radius=1,
                fill=mix(C.AMBER, C.BG, 0.85))

    text(d, (MARGIN, 636), "Anomali skoru ≠ manipülasyon kanıtı",
         font("medium", 30), C.MUTED)
    text(d, (MARGIN, 700),
         "BIST Piyasa Anomali ve Açıklanabilir Risk Skorlama Sistemi",
         font("regular", 17), C.FAINT)

    # --- sag: katki selalesi ---------------------------------------------- #
    # Veri docs/figures/case.json'dan gelir; burada hicbir puan elle yazilmaz.
    px0, py0, px1, py1 = col_x(6) + GUTTER, 200, CONTENT_RIGHT, 808
    panel(img, (px0, py0, px1, py1), radius=20)

    left, right = px0 + 40, px1 - 40
    tracked(d, (left, 240), "KATKI ŞELALESİ", font("demi", 14), C.AMBER, 1.9)
    tracked(d, (right, 240), "PUAN", font("demi", 14), C.MUTED, 1.9, right=True)
    hairline(d, left, right, 276, C.GRID)

    # Bar olcegi toplam skora gore: her katki, skorun hangi diliminde
    # oldugunu gosteren yuzuzlu cubuk olarak birikir.
    bar_x0, bar_w = 1256, 424
    bar_h, row_h, top = 18, 50, 306
    cursor = 0.0
    total_points = sum(float(r["points"]) for r in rows)

    def bar(start: float, end: float, cy: int, color: str) -> None:
        x0 = bar_x0 + start / score * bar_w
        x1 = bar_x0 + end / score * bar_w
        rounded_bar(img, (round(x0), cy - bar_h // 2,
                          round(x1), cy + bar_h // 2),
                    radius=6, fill=color)

    for i, row in enumerate(rows):
        cy = top + i * row_h + row_h // 2
        points = float(row["points"])
        start, end = cursor, cursor + points
        cursor = end

        # Bir onceki adimin bitisini bir sonrakine baglayan ince cizgi.
        if i < len(rows) - 1:
            x = bar_x0 + start / score * bar_w
            d.line((round(x), cy, round(x), cy + row_h), fill=C.GHOST, width=1)

        text(d, (left, cy), str(row["signal"]),
             font("regular", 16), C.MUTED, anchor="lm")
        bar(start, end, cy, C.AMBER)
        text(d, (right, cy), fmt_tr(points, 2),
             font("medium", 17), C.TEXT, anchor="rm")

    # Kalan puan: skorun ilk bes katkidan sonraki kismi (JSON'dan turetilir).
    rest = score - total_points
    rows_shown = len(rows)
    if rest > 0.001:
        cy = top + rows_shown * row_h + row_h // 2
        rows_shown += 1
        text(d, (left, cy), "Diğer sinyaller",
             font("regular", 16), C.MUTED, anchor="lm")
        bar(total_points, score, cy, mix(C.BLUE, C.PANEL, 0.80))
        text(d, (right, cy), fmt_tr(rest, 2),
             font("medium", 17), C.MUTED, anchor="rm")

    # Toplam satiri: butun katkilarin toplandigi tam cubuk.
    sep_y = top + rows_shown * row_h + 4
    hairline(d, left, right, sep_y, C.GHOST)
    cy = sep_y + 40
    text(d, (left, cy), "Toplam skor", font("medium", 20), C.TEXT, anchor="lm")
    # Toplam satirinda agir bir cubuk yerine ince amber kural kullanilir.
    d.line((bar_x0, cy, bar_x0 + bar_w, cy),
           fill=mix(C.AMBER, C.PANEL, 0.60), width=3)
    d.ellipse((bar_x0 + bar_w - 5, cy - 5, bar_x0 + bar_w + 5, cy + 5),
              fill=C.AMBER)
    text(d, (right, cy), fmt_tr(score, 2),
         font("demi", 30), C.AMBER, anchor="rm")

    text(d, (left, py1 - 42), f"{ticker} · {date}",
         font("regular", 15), C.FAINT)
    text(d, (right, py1 - 42), f"{len(rows)} katkı · 11 sinyalden",
         font("regular", 15), C.FAINT, anchor="rs")

    return img


# --------------------------------------------------------------------------- #
# Kalite kontrolu + kaydetme
# --------------------------------------------------------------------------- #

def check_bottom_clean(img: Image.Image) -> None:
    """Alt 200 px gercekten bos mu? (altyazi seridi oraya binecek)"""
    crop = img.crop((0, CONTENT_BOTTOM, W, H)).convert("RGB")
    ref = Image.new("RGB", crop.size, C.BG)
    if ImageChops.difference(crop, ref).getbbox() is not None:
        raise RuntimeError("alt guvenli alan (200 px) temiz degil")


def save(img: Image.Image, name: str) -> None:
    check_bottom_clean(img)
    path = OUT / f"{name}.png"
    img.convert("RGB").save(path, compress_level=6)
    print(f"  {path.name}  ({path.stat().st_size // 1024} KB)")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"Kartlar uretiliyor -> {OUT}")
    save(card_title(), "card-title")
    save(card_threshold(), "card-threshold")
    save(card_closing(), "card-closing")
    print("Bitti.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
