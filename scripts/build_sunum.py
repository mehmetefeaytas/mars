# SPDX-License-Identifier: AGPL-3.0-only
"""MARS ara sunumu — matematik odakli revizyon.

Sunumu sifirdan, mevcut tasarim diliyle (bg F5F7FB, Calibri, mavi/teal/amber
aksanlari) uretir. Tum formuller src/mars altindaki gercek uygulamayla
eslesir; sayisal ornek 20 Kasim 2026 OZATD.IS ciktisindan alinmistir.

Kullanim:
    .venv/bin/python scripts/build_sunum.py
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs" / "sunum-assets"
OUT = ROOT / "docs" / "MARS_Ara_Sunum.pptx"

# ---------------------------------------------------------------- tasarim token
BG = "F5F7FB"
WHITE = "FFFFFF"
INK = "182230"
DARK = "101A35"
MUTED = "65738B"
MUTED2 = "8A97B0"
LINE = "D8DEE9"
ROW = "EEF2F8"

BLUE = "2457D6"
BLUE2 = "3B82F6"
BLUE_L = "E8EFFD"
TEAL = "14B8A6"
TEAL_L = "E4F8F5"
AMBER = "D99A1B"
AMBER_L = "FFF6E0"
GOLD = "F4B942"
RED = "C0392B"
RED_L = "FDECEA"

FONT = "Calibri"
W, H = 13.3333, 7.5
TOTAL = 20


def C(hexs: str) -> RGBColor:
    return RGBColor.from_string(hexs)


def _strip_style(shape) -> None:
    """Tema stilini (gölge/efekt referansları) kaldırır — temiz düz görünüm."""
    sp = shape._element
    style = sp.find(
        "{http://schemas.openxmlformats.org/presentationml/2006/main}style"
    )
    if style is not None:
        sp.remove(style)


# ---------------------------------------------------------------- ilkeller
def bg(slide) -> None:
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(W), Inches(H))
    s.fill.solid()
    s.fill.fore_color.rgb = C(BG)
    s.line.fill.background()
    s.shadow.inherit = False
    _strip_style(s)


def rect(
    slide, x, y, w, h, fill=None, line=None, lw=1.0, shape=MSO_SHAPE.RECTANGLE, radius=None
):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = C(fill)
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = C(line)
        s.line.width = Pt(lw)
    s.shadow.inherit = False
    _strip_style(s)
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    # metin varsayilanini notrles
    s.text_frame.word_wrap = True
    return s


def tb(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP, pad=(0.02, 0.02, 0.02, 0.02), wrap=True):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = wrap
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(pad[0])
    tf.margin_right = Inches(pad[1])
    tf.margin_top = Inches(pad[2])
    tf.margin_bottom = Inches(pad[3])
    return tf


def style_run(run, size, bold, color, italic=False, font=FONT):
    f = run.font
    f.name = font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = C(color)


def para(
    tf,
    content,
    size=12,
    bold=False,
    color=INK,
    align=PP_ALIGN.LEFT,
    first=False,
    before=0,
    after=0,
    line=1.0,
    space=None,
):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.line_spacing = line
    p.space_before = Pt(before)
    p.space_after = Pt(after)
    if space is not None:
        p.space_after = Pt(space)
    runs = content if isinstance(content, list) else [(content, {})]
    for text, over in runs:
        r = p.add_run()
        r.text = text
        style_run(
            r,
            over.get("size", size),
            over.get("bold", bold),
            over.get("color", color),
            over.get("italic", False),
        )
    return p


def text_block(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, pad=(0.02, 0.02, 0.02, 0.02)):
    """paras: list of dict(kwargs for para)."""
    tf = tb(slide, x, y, w, h, anchor=anchor, pad=pad)
    for i, spec in enumerate(paras):
        spec = dict(spec)
        para(tf, first=(i == 0), **spec)
    return tf


def footer(slide, n: int) -> None:
    text_block(
        slide, 0.55, 7.06, 8.5, 0.28,
        [{"content": "BIST Piyasa Anomali ve Açıklanabilir Risk Skorlama Sistemi",
          "size": 9.5, "color": MUTED}],
    )
    text_block(
        slide, 11.9, 7.06, 0.9, 0.28,
        [{"content": f"{n} / {TOTAL}", "size": 9.5, "color": MUTED, "align": PP_ALIGN.RIGHT}],
    )


def header(slide, title, subtitle, n, accent=BLUE):
    bg(slide)
    rect(slide, 0, 0, 0.13, H, fill=accent)
    text_block(slide, 0.55, 0.30, 12.0, 0.62,
               [{"content": title, "size": 30, "bold": True, "color": INK, "line": 0.95}])
    rect(slide, 0.55, 1.00, 1.10, 0.065, fill=accent)
    if subtitle:
        text_block(slide, 0.55, 1.13, 12.15, 0.42,
                   [{"content": subtitle, "size": 13, "color": MUTED}])
    footer(slide, n)


def card(slide, x, y, w, h, accent=None, fill=WHITE, line=LINE, pad_top=0.0):
    rect(slide, x, y, w, h, fill=fill, line=line, lw=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.04)
    if accent:
        rect(slide, x, y, w, 0.10, fill=accent, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)


def card_title(slide, x, y, w, label, color=MUTED, size=10.5):
    text_block(slide, x + 0.22, y, w - 0.4, 0.30,
               [{"content": label, "size": size, "bold": True, "color": color}])


def formula(slide, x, y, w, h, text, tint=BLUE_L, color=DARK, size=17, align=PP_ALIGN.CENTER):
    rect(slide, x, y, w, h, fill=tint, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08)
    tf = tb(slide, x, y, w, h, anchor=MSO_ANCHOR.MIDDLE, pad=(0.08, 0.08, 0.02, 0.02))
    para(tf, text, size=size, bold=True, color=color, align=align, first=True, line=0.95)


def bullet_list(slide, x, y, w, h, items, size=11.5, color=INK, gap=5, bullet_color=None):
    tf = tb(slide, x, y, w, h)
    for i, item in enumerate(items):
        if isinstance(item, tuple):
            head, rest = item
            runs = [("•  ", {"color": bullet_color or BLUE, "bold": True}),
                    (head, {"bold": True, "color": color}),
                    (rest, {"color": color})]
        else:
            runs = [("•  ", {"color": bullet_color or BLUE, "bold": True}),
                    (item, {"color": color})]
        para(tf, runs, size=size, first=(i == 0), after=gap, line=1.05)
    return tf


def table(slide, x, y, w, cols, rows, row_h=0.33, header_h=0.34, fs=10.5, hfs=9.5,
          aligns=None, col_fills=None):
    """cols: baslik listesi, rows: list[list[str]]."""
    n = len(cols)
    cw = cols if isinstance(cols[0], (int, float)) else None
    if cw is None:
        cw = [w / n] * n
        cols = cols
    else:
        total = sum(cw)
        cw = [c * w / total for c in cw]
    aligns = aligns or [PP_ALIGN.LEFT] + [PP_ALIGN.RIGHT] * (n - 1)
    # header
    cx = x
    for j, c in enumerate(cols):
        rect(slide, cx, y, cw[j], header_h, fill=DARK)
        tf = tb(slide, cx, y, cw[j], header_h, anchor=MSO_ANCHOR.MIDDLE,
                pad=(0.10, 0.08, 0.02, 0.02))
        para(tf, str(c), size=hfs, bold=True, color=WHITE, align=aligns[j], first=True)
        cx += cw[j]
    yy = y + header_h
    for i, row in enumerate(rows):
        fill = WHITE if i % 2 == 0 else ROW
        cx = x
        for j, cell in enumerate(row):
            rect(slide, cx, yy, cw[j], row_h, fill=fill)
            tf = tb(slide, cx, yy, cw[j], row_h, anchor=MSO_ANCHOR.MIDDLE,
                    pad=(0.10, 0.08, 0.02, 0.02))
            col = INK
            bold = False
            if cell.startswith("!"):
                cell = cell[1:]
                bold = True
            para(tf, str(cell), size=fs, bold=bold, color=col, align=aligns[j], first=True)
            cx += cw[j]
        # ince alt cizgi
        rect(slide, x, yy + row_h - 0.012, w, 0.012, fill=LINE)
        yy += row_h
    return yy


def bar(slide, x, y, w, h, frac, fill=BLUE, track=ROW):
    rect(slide, x, y, w, h, fill=track, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    if frac > 0:
        rect(slide, x, y, max(0.04, w * frac), h, fill=fill,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)


def pill(slide, x, y, w, h, text, fill, color=WHITE, size=10, bold=True):
    rect(slide, x, y, w, h, fill=fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    tf = tb(slide, x, y, w, h, anchor=MSO_ANCHOR.MIDDLE, pad=(0.06, 0.06, 0.01, 0.01))
    para(tf, text, size=size, bold=bold, color=color, align=PP_ALIGN.CENTER, first=True)


def code_strip(slide, y, x, w, text, label="KOD"):
    """Matematik → uygulama eşlemesini gösteren ince şerit."""
    rect(slide, x, y, w, 0.30, fill="EDF1F7", shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    tf = tb(slide, x + 0.14, y, w - 0.28, 0.30, anchor=MSO_ANCHOR.MIDDLE, pad=(0, 0, 0, 0))
    para(tf, [(label + "  ", {"bold": True, "color": BLUE, "size": 8.5}),
              (text, {"color": MUTED, "size": 8.5})], first=True)


def callout(slide, y, text, h=0.62, fill=DARK, color=WHITE, size=13.5, x=0.55, w=12.23):
    rect(slide, x, y, w, h, fill=fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.10)
    tf = tb(slide, x + 0.28, y, w - 0.5, h, anchor=MSO_ANCHOR.MIDDLE)
    para(tf, text, size=size, bold=True, color=color, first=True, line=1.0)


# =================================================================== SLIDES
prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]


def new_slide():
    return prs.slides.add_slide(BLANK)


# ---------------------------------------------------------------- 1 kapak
s = new_slide()
bg(s)
rect(s, 0, 0, 0.16, H, fill=BLUE)
# aksan daireleri
for (x, y, d, col) in [(11.4, -1.5, 4.0, BLUE_L), (12.4, -0.5, 2.4, TEAL_L)]:
    o = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    o.fill.solid(); o.fill.fore_color.rgb = C(col); o.line.fill.background()
    o.shadow.inherit = False; _strip_style(o)

text_block(s, 0.55, 0.42, 8.8, 0.30,
           [{"content": "İSTANBUL GEDİK ÜNİVERSİTESİ  ·  BLMS405  ·  21 KASIM 2026 ARA SUNUMU",
             "size": 11.5, "bold": True, "color": BLUE}])
text_block(s, 0.55, 0.92, 7.6, 2.5,
           [{"content": "Olağandışı Piyasa", "size": 34, "bold": True, "color": INK, "line": 0.95},
            {"content": "Davranışlarını Matematikle", "size": 34, "bold": True, "color": INK, "line": 0.95},
            {"content": "Erken Fark Etmek", "size": 34, "bold": True, "color": INK, "line": 0.95}])
text_block(s, 0.55, 3.28, 7.4, 0.40,
           [{"content": "BIST Piyasa Anomali ve Açıklanabilir Risk Skorlama Sistemi",
             "size": 15.5, "color": BLUE}])
rect(s, 0.55, 3.80, 1.30, 0.06, fill=TEAL)
text_block(s, 0.55, 4.02, 6.95, 1.0,
           [{"content": "Dokuz piyasa sinyali, dokuz matematiksel model, tek açıklanabilir skor. "
                        "Bu sunumun odağı: hangi formül, hangi veride, hangi kararı üretiyor?",
             "size": 13, "color": "3C4A63", "line": 1.15}])

# akis cipleri
chips = [("Ham veri", BLUE_L, BLUE), ("Formül", TEAL_L, TEAL), ("Skor", AMBER_L, AMBER), ("Açıklama", BLUE_L, BLUE)]
cx = 0.55
for label, f, c in chips:
    pill(s, cx, 5.32, 1.48, 0.44, label, f, color=INK, size=11.5)
    cx += 1.70

pill(s, 0.55, 6.35, 4.55, 0.38, "KİLOMETRE TAŞI 5 / 7  ·  ARA SUNUM", GOLD, color=DARK, size=10.5)

# matematik paneli
card(s, 7.55, 1.05, 5.28, 5.55)
text_block(s, 7.80, 1.22, 4.8, 0.28,
           [{"content": "MATEMATİKSEL OMURGA", "size": 10, "bold": True, "color": MUTED}])
rows = [
    ("z = (x − med) / (1.4826 · MAD)", "robust sapma · 4 sinyal", BLUE),
    ("d² = (x−μ)ᵀ Σ⁻¹ (x−μ) ~ χ²₆", "çok değişkenli uzaklık · MCD", TEAL),
    ("AR = R − (α + β·Rₘ)", "endeks ayrışması · olay çalışması", AMBER),
    ("S = 100 · Σwⱼaⱼ / Σwⱼ", "birleşik skor · açıklanabilir", BLUE),
]
yy = 1.62
for f, lab, col in rows:
    rect(s, 7.80, yy, 0.08, 0.72, fill=col)
    text_block(s, 8.02, yy + 0.02, 4.55, 0.36, [{"content": f, "size": 15, "bold": True, "color": INK}])
    text_block(s, 8.02, yy + 0.38, 4.55, 0.26, [{"content": lab, "size": 9.5, "color": MUTED}])
    yy += 0.92
text_block(s, 7.80, 5.55, 4.75, 0.85,
           [{"content": "Her formül kodda tek bir fonksiyona karşılık gelir; her puan "
                        "hangi terimden geldiğine kadar ayrıştırılabilir.",
             "size": 10, "color": MUTED, "line": 1.1}])
footer(s, 1)


# ---------------------------------------------------------------- 2 problem
s = new_slide()
header(s, "Tek gösterge neden yetmez?",
       "Eşik kuralı, kalın kuyruklu getiri dağılımında yanlış pozitif üretir. Çok boyutlu model bu sayıyı düşürür.",
       2, accent=BLUE)

card(s, 0.55, 1.62, 7.05, 3.55, accent=BLUE)
card_title(s, 0.55, 1.82, 6.6, "EŞİK KURALININ MATEMATİĞİ")
formula(s, 0.80, 2.18, 4.30, 0.62, "alarm  ⟺  zₜ > 3", tint=BLUE_L, size=17)
text_block(s, 5.30, 2.22, 2.05, 0.60,
           [{"content": "tek sinyal\n= tek karar", "size": 10.5, "color": MUTED, "line": 1.0}])
rows = [
    ("Gauss varsayımı", "P(z > 3) = 1 − Φ(3) = 0.00135"),
    ("Kalın kuyruk (t₄)", "P(t > 3) = 0.0200   →   14.8× daha sık"),
    ("Gözlem sayısı", "52 hisse × 554 gün ≈ 28.800"),
    ("Beklenen alarm", "39 (Gauss)   ·   576 (t₄)"),
]
yy = 2.98
for i, (a, b) in enumerate(rows):
    if i % 2 == 0:
        rect(s, 0.80, yy - 0.04, 6.55, 0.42, fill=ROW)
    text_block(s, 0.92, yy, 2.10, 0.34, [{"content": a, "size": 10.5, "color": MUTED}])
    text_block(s, 3.02, yy, 4.25, 0.34, [{"content": b, "size": 11.5, "bold": True, "color": INK}])
    yy += 0.44

card(s, 7.90, 1.62, 4.88, 3.55, accent=TEAL)
card_title(s, 7.90, 1.82, 4.4, "NEDEN ÇOK BOYUTLU?", color=TEAL)
bullet_list(s, 8.12, 2.18, 4.45, 1.75, [
    ("Aynı sıçrama, üç neden. ", "Haber, sığ tahta ya da manipülasyon; tek boyut bunları ayırmaz."),
    ("Korelasyon kaybolur. ", "Hacim ile oynaklık birlikte hareket eder; ayrı ayrı saymak aynı olayı iki kez sayar."),
    ("Uç değer ölçeği bozar. ", "Ortalama ve standart sapma tek bir günle şişer."),
], size=10, gap=5, bullet_color=TEAL)
# üç neden tablosu
text_block(s, 8.12, 3.82, 4.45, 0.24,
           [{"content": "AYNI %9 SIÇRAMA — ÜÇ FARKLI AÇIKLAMA", "size": 8.5, "bold": True, "color": MUTED}])
tri = [("KAP haberi", "meşru", TEAL), ("Sığ tahta", "likidite", AMBER), ("Tahtacılık", "şüpheli", RED)]
yy = 4.10
for lab, verdict, col in tri:
    rect(s, 8.12, yy, 4.42, 0.30, fill=ROW, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.4)
    text_block(s, 8.22, yy, 2.4, 0.30, [{"content": lab, "size": 9.5, "color": INK}])
    pill(s, 10.95, yy + 0.035, 1.45, 0.23, verdict, col, size=8.5)
    yy += 0.36

# iki stat
for x, lab, val, sub, col in [
    (0.55, "İNCE SIZINTI SENARYOSU", "0.875 → 0.974", "tekil hacim AUC → MARS füzyonu", BLUE),
    (6.35, "SİNYAL / SKOR", "9 → 1", "dokuz sinyal, tek 0–100 skor", TEAL),
]:
    card(s, x, 5.32, 5.65, 0.92)
    rect(s, x, 5.32, 0.07, 0.92, fill=col)
    text_block(s, x + 0.20, 5.40, 2.4, 0.24, [{"content": lab, "size": 8.5, "bold": True, "color": MUTED}])
    text_block(s, x + 0.20, 5.62, 2.5, 0.40, [{"content": val, "size": 18, "bold": True, "color": INK}])
    text_block(s, x + 2.75, 5.60, 2.75, 0.40, [{"content": sub, "size": 9.5, "color": MUTED, "line": 1.0}])

callout(s, 6.40, "Yanlış pozitif doğrudan operasyonel maliyettir: analistin inceleyeceği vaka sayısı. "
                 "Matematik burada süs değil, kapasite kararıdır.", size=12.5, h=0.52)


# ---------------------------------------------------------------- 3 pipeline
s = new_slide()
header(s, "Veriden skora: her aşamada bir matematik var",
       "Beş aşama, tek yönlü akış. Her aşamanın çıktısı bir sonrakinin girdisidir; her aşama denetlenebilir.",
       3, accent=TEAL)

OUT_OF = {
    "01": "hizalı OHLCV",
    "02": "6 sütun özellik",
    "03": "9 sinyal ∈ [0,1]",
    "04": "skor ∈ [0,100]",
    "05": "φⱼ katkıları",
}
stages = [
    ("01", "Veri alımı", "rₜ = ln(Pₜ / Pₜ₋₁)", "OHLCV + XU100\n52 hisse · 554 gün", BLUE),
    ("02", "Özellik", "z = (x − med)/(1.4826·MAD)", "6 özellik\nnedensel pencere", BLUE2),
    ("03", "Tespit", "d² · s(x,n) · AR", "MCD · iForest\nmarket model", TEAL),
    ("04", "Füzyon", "S = 100·Σwⱼaⱼ / Σwⱼ", "kısıtlı ağırlık\nD-S · Bayes", AMBER),
    ("05", "Açıklama", "Sₜ = Σⱼ φⱼ,ₜ", "katkı şelalesi\nsade dil", GOLD),
]
x = 0.55
CARD_W = 2.28
for num, name, f, desc, col in stages:
    card(s, x, 1.70, CARD_W, 3.30)
    rect(s, x, 1.70, CARD_W, 0.09, fill=col)
    text_block(s, x + 0.18, 1.90, 0.8, 0.30, [{"content": num, "size": 13, "bold": True, "color": col}])
    text_block(s, x + 0.18, 2.20, 1.95, 0.30, [{"content": name, "size": 14, "bold": True, "color": INK}])
    formula(s, x + 0.14, 2.62, CARD_W - 0.28, 0.72, f, tint=ROW, size=11)
    text_block(s, x + 0.18, 3.52, 1.95, 0.60, [{"content": desc, "size": 10, "color": MUTED, "line": 1.15}])
    text_block(s, x + 0.18, 4.36, 1.95, 0.45,
               [{"content": "↓\n" + OUT_OF[num], "size": 8.5, "color": col, "line": 1.1}])
    if num != "05":
        text_block(s, x + CARD_W, 3.02, 0.19, 0.40,
                   [{"content": "→", "size": 11, "bold": True, "color": MUTED2, "align": PP_ALIGN.CENTER}])
    x += 2.47

# alt bilgi
facts = [("971", "arşiv işlem günü"), ("6", "özellik"), ("9", "sinyal"), ("1", "0–100 skor")]
for i, (v, l) in enumerate(facts):
    xx = 0.55 + i * 3.08
    card(s, xx, 5.22, 2.92, 0.78)
    text_block(s, xx + 0.18, 5.28, 0.75, 0.40, [{"content": v, "size": 20, "bold": True, "color": BLUE}])
    text_block(s, xx + 0.85, 5.38, 1.95, 0.30, [{"content": l, "size": 10.5, "color": MUTED}])

callout(s, 6.28, "Hiçbir aşama “kara kutu” değil: her adımın çıktısı bir dosyada, bir tabloda ya da bir grafikte görünür.",
        size=12.5, h=0.55)


# ---------------------------------------------------------------- 4 matematik haritasi
s = new_slide()
header(s, "Matematik haritası: dört aile, dokuz sinyal",
       "Her sinyal bağımsız bir model değil; aynı istatistiksel çerçevenin farklı bir ölçümü.",
       4, accent=BLUE)

fams = [
    ("A · Robust tek değişkenli", BLUE, BLUE_L,
     ["MAD(x) = med(|xᵢ − med(x)|)", "z = (x − med)/(1.4826·MAD)", "a = g(z) = 1/(1+e^−(z−3))"],
     "Hacim · Oynaklık · Likidite · Kapanış konumu", "4 sinyal",
     "Soru: bu değer kendi geçmişine göre uç mu?"),
    ("B · Çok değişkenli geometri", TEAL, TEAL_L,
     ["d² = (x−μ)ᵀΣ⁻¹(x−μ)", "Σ ← MCD (robust)", "s = 2^(−E[h]/c(n))"],
     "MCD-Mahalanobis · Isolation Forest", "2 sinyal",
     "Soru: bu kombinasyon daha önce görüldü mü?"),
    ("C · Finansal model", AMBER, AMBER_L,
     ["R = α + βRₘ + ε", "AR = R − (α+βRₘ)", "ILLIQ = |R| / DV"],
     "Endeks ayrışması · Çok günlük desen · Amihud", "3 sinyal",
     "Soru: piyasa bunu açıklıyor mu?"),
    ("D · Öğrenme & birleştirme", "6D5BD0", "F0EDFB",
     ["p = σ(wᵀx + b)", "S = 100·Σwⱼaⱼ/Σwⱼ", "m₁ ⊕ m₂ (Dempster)"],
     "Lojistik regresyon · Kısıtlı füzyon · D-S", "skor + haber",
     "Soru: bu kanıtlar tek bir sayıya nasıl döner?"),
]
x = 0.55
for title, col, tint, forms, sigs, count, q in fams:
    card(s, x, 1.62, 2.92, 4.05)
    rect(s, x, 1.62, 2.92, 0.76, fill=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.10)
    text_block(s, x + 0.18, 1.76, 2.6, 0.55,
               [{"content": title, "size": 11.5, "bold": True, "color": WHITE, "line": 1.0}])
    yy = 2.58
    for f in forms:
        formula(s, x + 0.14, yy, 2.64, 0.50, f, tint=tint, size=10.5)
        yy += 0.58
    text_block(s, x + 0.18, 4.38, 2.58, 0.55,
               [{"content": sigs, "size": 9.5, "color": MUTED, "line": 1.1}])
    rect(s, x + 0.18, 4.90, 2.58, 0.012, fill=LINE)
    text_block(s, x + 0.18, 4.98, 2.58, 0.36,
               [{"content": q, "size": 9, "bold": True, "color": col, "line": 1.1}])
    pill(s, x + 0.18, 5.28, 1.35, 0.26, count, tint, color=col, size=9)
    x += 3.10

text_block(s, 0.55, 5.86, 12.2, 0.40,
           [{"content": "Ortak sözleşme: her sinyal [0,1] aralığında ve yüksek değer = daha anormal. "
                        "Böylece farklı ölçekler aynı skorda birleştirilebilir.",
             "size": 11, "color": MUTED}])
callout(s, 6.38, "Dokuz sinyal → dokuz terim. Skorun her puanı bu ailelerden birine geri izlenebilir.",
        size=12.5, h=0.52)


# ---------------------------------------------------------------- 5 MAD
s = new_slide()
header(s, "1 · Robust normalizasyon: medyan + MAD",
       "Kalın kuyruklu getiri dağılımında ortalama/standart sapma yerine kırılma noktası yüksek bir ölçek.",
       5, accent=BLUE)

card(s, 0.55, 1.60, 6.25, 2.55, accent=BLUE)
formula(s, 0.78, 1.86, 5.80, 0.52, "MAD(x) = med( |xᵢ − med(x)| )", tint=BLUE_L, size=15)
formula(s, 0.78, 2.46, 5.80, 0.52, "z = (x − med(x)) / (1.4826 · MAD(x))", tint=BLUE_L, size=15)
formula(s, 0.78, 3.06, 5.80, 0.52, "a = g(z) = 1 / (1 + e^−(z−3))", tint=BLUE_L, size=15)
text_block(s, 0.80, 3.66, 5.75, 0.35,
           [{"content": "Seviye → ölçek → [0,1] sinyal. Üç adım, üç satır kod.", "size": 10, "color": MUTED}])

bullet_list(s, 0.55, 4.32, 6.30, 1.75, [
    ("Kırılma noktası %50. ", "Gözlemlerin yarısı bozulsa da medyan ve MAD sapmaz; ortalama bir günle kayar."),
    ("1.4826 = 1/Φ⁻¹(0.75). ", "Gauss altında MAD'i σ'ya eşitler; katsayı keyfî değil, tutarlılık sabiti."),
    ("İki aşamalı ölçek. ", "Önce vol_z seviyesi, sonra o seviyenin kendi MAD z'si; eşik 3 → sigmoid."),
], size=10.5, gap=6)

card(s, 7.05, 1.60, 5.73, 2.90)
card_title(s, 7.05, 1.76, 5.2, "SAYISAL ÖRNEK — HACİM · OZATD.IS · 20 KASIM 2026")
ex = [("Ham gözlem", "vol_z = 3.92"), ("MAD z'ye çevir", "z = 6.26"),
      ("Sigmoid", "a = g(6.26) = 0.963"), ("Skora katkı", "14.66 puan")]
yy = 2.12
for a, b in ex:
    text_block(s, 7.28, yy, 2.10, 0.30, [{"content": a, "size": 10, "color": MUTED}])
    text_block(s, 9.40, yy, 3.10, 0.30, [{"content": b, "size": 11.5, "bold": True, "color": INK}])
    yy += 0.50
rect(s, 7.28, 4.10, 5.25, 0.012, fill=LINE)
text_block(s, 7.28, 4.18, 5.2, 0.30,
           [{"content": "Hacim, 554 günün ortalamasından 6.26 MAD uzakta.", "size": 10, "color": BLUE}])

card(s, 7.05, 4.56, 5.73, 1.08, accent=TEAL)
card_title(s, 7.05, 4.66, 5.2, "NEREDE KULLANILIYOR", color=TEAL)
text_block(s, 7.28, 4.92, 5.25, 0.70,
           [{"content": "sig_volume · sig_volatility · sig_liquidity · sig_close_location\n"
                        "Ayrıca AR ve MCD sinyallerinin normalize edilmesinde de aynı ölçek kullanılır.",
             "size": 10, "color": INK, "line": 1.15}])
code_strip(s, 5.72, 0.55, 12.23,
           "features.py → robust_z() / rolling_robust_z()   ·   anomaly/robust_stats.py → squash_to_unit()")
callout(s, 6.25, "MAD, “bu değer normal mi?” sorusunu uç değerden etkilenmeden yanıtlar. "
                 "Fakat tek boyutludur — korelasyonu görmez.", size=12, h=0.52)


# ---------------------------------------------------------------- 6 MCD
s = new_slide()
header(s, "2 · Çok değişkenli aykırılık: robust Mahalanobis (MCD)",
       "Altı özelliği tek bir geometrik uzaklıkta birleştirir; kovaryans yapısını ve uç değerleri birlikte yönetir.",
       6, accent=TEAL)

card(s, 0.55, 1.60, 6.55, 2.45, accent=TEAL)
formula(s, 0.80, 1.86, 6.05, 0.52, "Σ_MCD = argmin det(Σ_H),   |H| = h", tint=TEAL_L, size=14)
formula(s, 0.80, 2.44, 6.05, 0.52, "d² = (x − μ)ᵀ Σ⁻¹ (x − μ) ~ χ² (m = 6)", tint=TEAL_L, size=14)
formula(s, 0.80, 3.02, 6.05, 0.52, "a = 1 − P(χ²₆ > d²)", tint=TEAL_L, size=14)
text_block(s, 0.82, 3.62, 6.0, 0.30,
           [{"content": "Eşik χ² dağılımından gelir; “3 sigma” gibi keyfî bir sabit yok.", "size": 10, "color": MUTED}])

bullet_list(s, 0.55, 4.22, 6.6, 1.90, [
    ("Alt-küme seçimi. ", "MCD, kovaryans determinantını en küçük yapan h ≈ %75'lik temiz alt-kümeyi arar."),
    ("Masking'e karşı. ", "Klasik kovaryans tek bir uç günle şişer ve diğer aykırılıkları gizler."),
    ("Korelasyonu cezalandırır. ", "Hacim ve oynaklık birlikte patlarsa aynı olay iki kez sayılmaz."),
], size=10.5, gap=6, bullet_color=TEAL)

card(s, 7.30, 1.60, 5.48, 1.80)
card_title(s, 7.30, 1.74, 5.0, "ÖZELLİK UZAYI (m = 6)")
text_block(s, 7.52, 2.02, 5.0, 0.90,
           [{"content": "log getiri · hacim z · gün içi aralık · oynaklık z · Amihud z · CLV",
             "size": 10.5, "color": INK, "line": 1.1}])
text_block(s, 7.52, 2.72, 5.0, 0.50,
           [{"content": "52 hisse × 554 gün; n ≫ m olduğu için kovaryans kestirimi kararlı.",
             "size": 9.5, "color": MUTED, "line": 1.1}])

card(s, 7.30, 3.58, 5.48, 1.42, accent=TEAL)
card_title(s, 7.30, 3.70, 5.0, "SAYISAL ÖRNEK — 20 KASIM 2026", color=TEAL)
text_block(s, 7.52, 3.98, 5.0, 0.55,
           [{"content": "d² çok büyük → p = P(χ²₆ > d²) ≈ 0 → a = 1.000", "size": 11, "bold": True, "color": INK}])
text_block(s, 7.52, 4.34, 5.0, 0.35,
           [{"content": "skora katkı: 13.59 puan (ağırlık 0.13)", "size": 10, "color": MUTED}])

code_strip(s, 5.70, 0.55, 12.23,
           "anomaly/robust_stats.py → robust_mahalanobis()   ·   sklearn.covariance.MinCovDet")
callout(s, 6.22, "Tek değişkenli z “bu hacim yüksek mi?” der; MCD “bu kombinasyon daha önce görüldü mü?” der.",
        size=12, h=0.55)


# ---------------------------------------------------------------- 7 market model
s = new_slide()
header(s, "3 · Endeks ayrışması: market model ve olay çalışması",
       "Hisse getirisini piyasanın açıklayabildiği kısımdan arındırır; geriye hisseye özgü hareket kalır.",
       7, accent=AMBER)

card(s, 0.55, 1.60, 6.45, 2.55, accent=AMBER)
formula(s, 0.80, 1.84, 5.95, 0.50, "Rᵢ,ₜ = αᵢ + βᵢ Rₘ,ₜ + εᵢ,ₜ", tint=AMBER_L, size=15)
formula(s, 0.80, 2.40, 5.95, 0.50, "ARᵢ,ₜ = Rᵢ,ₜ − (αᵢ + βᵢ Rₘ,ₜ)", tint=AMBER_L, size=15)
formula(s, 0.80, 2.96, 5.95, 0.50, "CARᵢ(t₁,t₂) = Σ ARᵢ,ₜ", tint=AMBER_L, size=15)
text_block(s, 0.82, 3.54, 5.9, 0.30,
           [{"content": "β = Cov(R, Rₘ)/Var(Rₘ)   ·   α = R̄ − β·R̄ₘ   (OLS)", "size": 10.5, "color": MUTED}])

bullet_list(s, 0.55, 4.30, 6.5, 1.80, [
    ("Kayan beta. ", "α ve β her gün son 120 günlük pencerede yeniden tahmin edilir."),
    ("Nedensel. ", "Pencere t gününü içerir, geleceği görmez; sinyal bugünün artığıdır."),
    ("Ölçek. ", "Artık kendi oynaklığıyla (σ_AR) standardize edilir: t = AR/σ_AR."),
], size=10.5, gap=6, bullet_color=AMBER)

card(s, 7.18, 1.60, 5.60, 2.75)
card_title(s, 7.18, 1.74, 5.1, "SAYISAL ÖRNEK — OZATD.IS · 20 KASIM 2026")
ex = [("Hisse getirisi", "R = +%9.48"),
      ("Endeks getirisi", "Rₘ = −%2.39"),
      ("Tahmin (α+βRₘ)", "β = 0.19 → %−2.35"),
      ("Anormal getiri", "AR = +%11.83")]
yy = 2.10
for a, b in ex:
    text_block(s, 7.42, yy, 2.15, 0.30, [{"content": a, "size": 10, "color": MUTED}])
    text_block(s, 9.62, yy, 2.95, 0.30, [{"content": b, "size": 11.5, "bold": True, "color": INK}])
    yy += 0.50
text_block(s, 7.42, 4.02, 5.0, 0.30,
           [{"content": "Piyasa düşerken hisse %9.5 yükseldi; beklenen %−2.35 → ayrışma %+11.8.",
             "size": 9.5, "color": AMBER, "line": 1.1}])

card(s, 7.18, 4.42, 5.60, 1.24, accent=AMBER)
card_title(s, 7.18, 4.52, 5.1, "NEREDE KULLANILIYOR", color=AMBER)
text_block(s, 7.42, 4.78, 5.1, 0.85,
           [{"content": "sig_index_divergence (ağırlık 0.16) — AR'nin MAD z'si + sigmoid\n"
                        "sig_pump_pattern — son 5 günün |CAR₅|'i + hacim sürekliliği + yön serisi",
             "size": 9.5, "color": INK, "line": 1.15}])
code_strip(s, 5.70, 0.55, 12.23,
           "models/market_model.py → rolling_abnormal_returns() · signal_from_ar()   ·   özellik: car5")
callout(s, 6.22, "“Endeksten koptu” cümlesi artık bir görüş değil: β ile düzeltilmiş, ölçülmüş bir artık.",
        size=12, h=0.55)


# ---------------------------------------------------------------- 8 iForest
s = new_slide()
header(s, "4 · Isolation Forest: benzersizliği ölçmek",
       "Aykırı gözlem, rastgele bölmelerde daha erken izole olur. Yol uzunluğu kısa → anomali skoru yüksek.",
       8, accent=TEAL)

card(s, 0.55, 1.60, 6.30, 2.55, accent=TEAL)
formula(s, 0.78, 1.84, 5.85, 0.52, "h(x) = kökten yaprağa adım sayısı", tint=TEAL_L, size=14)
formula(s, 0.78, 2.42, 5.85, 0.52, "c(n) = 2 ln(n−1) + 0.5772 − 2(n−1)/n", tint=TEAL_L, size=13.5)
formula(s, 0.78, 3.00, 5.85, 0.52, "s(x,n) = 2^( −E[h(x)] / c(n) )", tint=TEAL_L, size=15)
text_block(s, 0.80, 3.58, 5.8, 0.30,
           [{"content": "c(n): n gözlemli rastgele bir ikili ağacın ortalama yol uzunluğu.", "size": 10, "color": MUTED}])

bullet_list(s, 0.55, 4.32, 6.35, 1.75, [
    ("Yorumlama. ", "s → 1 anormal, s → 0.5 normal. 200 ağacın ortalaması varyansı düşürür."),
    ("Eşik veriden. ", "contamination = %2; sabit bir “3 sigma” varsayımı yok."),
    ("Doğrusal değil. ", "Eşik kuralının kaçırdığı eğri sınırları yakalar; ama yön bilgisi vermez."),
], size=10.5, gap=6, bullet_color=TEAL)

card(s, 7.05, 1.60, 5.73, 2.10)
card_title(s, 7.05, 1.74, 5.2, "SAYISAL ÖRNEK — 20 KASIM 2026")
text_block(s, 7.28, 2.02, 5.2, 0.70,
           [{"content": "s(x,n) = 0.450   →   katkı 3.76 puan", "size": 14, "bold": True, "color": INK}])
text_block(s, 7.28, 2.60, 5.2, 0.80,
           [{"content": "Tek başına orta düzeyde sinyal. Bu, füzyonun neden gerekli olduğunun somut örneği: "
                        "zayıf kanıtlar güçlü bir kanıtla birleşince karar değişir.",
             "size": 10, "color": MUTED, "line": 1.15}])

card(s, 7.05, 3.78, 5.73, 1.84, accent=TEAL)
card_title(s, 7.05, 3.88, 5.2, "MCD İLE FARKI", color=TEAL)
text_block(s, 7.28, 4.14, 5.2, 1.40,
           [{"content": "MCD: “korelasyon yapısına göre ne kadar uzak?” — yön ve büyüklük verir.\n\n"
                        "iForest: “ne kadar seyrek / izole?” — dağılım varsayımı istemez.\n\n"
                        "İkisi aynı özellik matrisinde çalışır; biri diğerinin kör noktasını kapatır.",
             "size": 9.5, "color": INK, "line": 1.15}])
code_strip(s, 5.70, 0.55, 12.23,
           "anomaly/iforest.py → fit_isolation_forest()   ·   200 ağaç, contamination = 0.02, seed = 42")
callout(s, 6.22, "İki farklı soru, aynı veri: “uzak mı?” (MCD) ve “nadir mi?” (iForest). Skor ikisini de taşır.",
        size=12, h=0.55)


# ---------------------------------------------------------------- 9 likidite
s = new_slide()
header(s, "5 · Likidite bağlamı: Amihud ve tahta önseli",
       "Manipülasyon sığ tahtalarda yoğunlaşır. Bu bilgi, ağırlıkların likiditeye göre sınırlı modülasyonuna dönüşür.",
       9, accent=AMBER)

card(s, 0.55, 1.58, 6.90, 2.55, accent=AMBER)
formula(s, 0.80, 1.82, 6.40, 0.48, "ILLIQₜ = |rₜ| / (Pₜ · Vₜ)  × 10⁹", tint=AMBER_L, size=14)
formula(s, 0.80, 2.36, 6.40, 0.48, "p = interp( log₁₀ ADV ;  1.00 @ 10⁷ … 0.15 @ 10¹⁰ )", tint=AMBER_L, size=12)
formula(s, 0.80, 2.90, 6.40, 0.48, "w̃_hacim = w_hacim · (1 − 0.65·(1−p))", tint=AMBER_L, size=13)
formula(s, 0.80, 3.44, 6.40, 0.48, "w̃_likidite = w_likidite · (1 − 0.50·(1−p))", tint=AMBER_L, size=13)

bullet_list(s, 0.55, 4.30, 6.95, 1.80, [
    ("Amihud (2002). ", "Fiyatı %1 oynatmak için gereken hacim: likiditenin doğrudan, günlük vekili."),
    ("Parçalı doğrusal önsel. ", "p ∈ [0.15, 1.00]; log10 uzayında ankrajlar arasında interpolasyon."),
    ("Veto değil. ", "Kalan ağırlık diğer sinyallere dağıtılır; derin tahtada bile endeks ayrışması skoru yükseltir."),
], size=10.3, gap=6, bullet_color=AMBER)

card(s, 7.62, 1.58, 5.16, 2.75)
card_title(s, 7.62, 1.72, 4.7, "SAYISAL ÖRNEK — p = 0.707 (SIĞ TAHTA)")
mods = [("w_hacim", "0.180 → 0.1457", 0.81, AMBER),
        ("w_likidite", "0.060 → 0.0512", 0.85, GOLD),
        ("Σw (efektif)", "1.000 → 0.9569", 0.96, BLUE)]
yy = 2.08
for a, b, frac, col in mods:
    text_block(s, 7.86, yy, 1.35, 0.26, [{"content": a, "size": 9.5, "color": MUTED}])
    text_block(s, 9.18, yy, 2.0, 0.26, [{"content": b, "size": 10.5, "bold": True, "color": INK}])
    bar(s, 7.86, yy + 0.30, 3.95, 0.10, frac, fill=col)
    yy += 0.70
text_block(s, 7.86, 4.04, 4.7, 0.28,
           [{"content": "→ gün-bazlı yeniden normalizasyon devreye girer", "size": 9.5, "color": BLUE}])

card(s, 7.62, 4.40, 5.16, 1.24, accent=TEAL)
card_title(s, 7.62, 4.50, 4.7, "DOĞRULAMA (16 EKİM 2026)", color=TEAL)
text_block(s, 7.86, 4.76, 4.65, 0.85,
           [{"content": "BIMAS (likit): 53.8 → 41.7\nKAREL (p=0.82) ve SMART (p=0.94): tam ağırlık korundu.",
             "size": 9.5, "color": INK, "line": 1.15}])
code_strip(s, 5.70, 0.55, 12.23,
           "anomaly/tahta.py → tahta_prior()   ·   fusion/weighted.py → _apply_tahta_modulation()")
callout(s, 6.20, "Tahta bilgisi skoru cezalandırmak için değil, aynı hacim sıçramasının farklı tahtalarda "
                 "farklı anlam taşıdığını modellemek için var.", size=11.5, h=0.58)


# ---------------------------------------------------------------- 10 füzyon
s = new_slide()
header(s, "6 · Füzyon: kısıtlı ağırlıklı toplam ve D-S",
       "Dokuz sinyali tek skora indirir. Ağırlıklar toplamı 1'e kısıtlı, negatif değil; eksik sinyal günü bozmaz.",
       10, accent=BLUE)

card(s, 0.55, 1.58, 7.35, 2.45, accent=BLUE)
formula(s, 0.80, 1.82, 6.85, 0.62, "Sₜ = 100 · Σⱼ wⱼ aⱼ,ₜ / Σⱼ wⱼ", tint=BLUE_L, size=20)
formula(s, 0.80, 2.52, 6.85, 0.50, "kısıt:  wⱼ ≥ 0,   Σⱼ wⱼ = 1", tint=BLUE_L, size=13)
formula(s, 0.80, 3.08, 6.85, 0.50, "gün-bazlı:  Σⱼ → yalnızca o gün mevcut (finite) sinyaller", tint=BLUE_L, size=12)
text_block(s, 0.82, 3.64, 6.8, 0.30,
           [{"content": "Eksik sinyal (ör. ML modeli yok) ağırlığı diğerlerine dağıtır; skoru sistematik düşürmez.",
             "size": 10, "color": MUTED}])

card(s, 8.10, 1.58, 4.68, 2.45, accent=TEAL)
card_title(s, 8.10, 1.72, 4.2, "ALTERNATİF: DEMPSTER–SHAFER", color=TEAL)
text_block(s, 8.34, 2.00, 4.2, 1.90,
           [{"content": "mⱼ({A}) = aⱼ·rⱼ\nmⱼ({N}) = (1−aⱼ)·rⱼ\nmⱼ(U) = 1−rⱼ", "size": 10.5, "bold": True, "color": INK, "line": 1.15},
            {"content": "K = m₁(A)m₂(N) + m₁(N)m₂(A)\nBel(A) = Σ_{X∩Y=A} m₁(X)m₂(Y) / (1−K)", "size": 10, "color": INK, "line": 1.15, "before": 5}])

# katkı formülü
card(s, 0.55, 4.20, 12.23, 1.05)
formula(s, 0.78, 4.36, 6.10, 0.72, "φⱼ,ₜ = 100 · wⱼ aⱼ,ₜ / Σⱼ wⱼ   ⇒   Sₜ = Σⱼ φⱼ,ₜ", tint=ROW, size=13)
text_block(s, 7.10, 4.42, 5.4, 0.62,
           [{"content": "Doğrusallık sayesinde katkı ayrıştırması tam: yaklaşım, örnekleme veya SHAP gerekmez.",
             "size": 10, "color": MUTED, "line": 1.1}])

text_block(s, 0.55, 5.42, 6.0, 0.30, [{"content": "NEDEN BU AİLE?", "size": 10, "bold": True, "color": MUTED}])
bullet_list(s, 0.55, 5.66, 12.2, 0.60, [
    ("Ağırlıklı toplam. ", "Hızlı, kararlı, ayrıştırılabilir; ağırlıklar arayüzden ayarlanabilir."),
    ("D-S. ", "Çelişkiyi (K → 1) ayrı bir sayı olarak raporlar; ama birleştirme sırasına duyarlıdır."),
], size=10.5, gap=1)
code_strip(s, 6.42, 0.55, 12.23,
           "fusion/weighted.py → fuse() (kısıtlı ağırlık)   ·   fusion/evidence.py → fuse_evidence() (Dempster)")


# ---------------------------------------------------------------- 11 haber bayes
s = new_slide()
header(s, "7 · Haber katmanı: Bayesçi bir düzeltme",
       "Doğrulanmış haber, hareketin “meşru” olma olasılığını artırır; skoru sınırlı bir çarpanla düşürür. Veto değil.",
       11, accent=TEAL)

card(s, 0.55, 1.58, 7.05, 2.60, accent=TEAL)
formula(s, 0.80, 1.82, 6.55, 0.50, "news_value = polarite × alaka × f(güvenilirlik)", tint=TEAL_L, size=13)
formula(s, 0.80, 2.38, 6.55, 0.50, "L(H) = 1 − λ·onay + 0.15·çelişki,   λ = 0.35", tint=TEAL_L, size=13)
formula(s, 0.80, 2.94, 6.55, 0.50, "S_haber = S_taban × clip(L(H), 0.15, 1.25)", tint=TEAL_L, size=13)
text_block(s, 0.82, 3.52, 6.5, 0.55,
           [{"content": "Bayesçi okuma:  P(A | H) ∝ P(A) · P(H | A) / P(H).  Onaylayan doğrulanmış haber, "
                        "manipülasyon olasılığını düşüren bir olabilirlik üretir.",
             "size": 9.5, "color": MUTED, "line": 1.1}])

bullet_list(s, 0.55, 4.36, 7.10, 1.70, [
    ("Aynı yön + doğrulanmış. ", "L < 1 → şüphe düşer; haber hareketi açıklıyorsa bu bilgidir."),
    ("Çelişen güvenilir haber. ", "L > 1 → hafif artış; hareketin açıklaması haberle uyuşmuyor."),
    ("Düşük güvenilirlik. ", "Katkı ≈ 0 → söylenti nötr kalır, skoru kirletmez."),
], size=10.5, gap=6, bullet_color=TEAL)

card(s, 7.72, 1.58, 5.06, 2.30)
card_title(s, 7.72, 1.72, 4.6, "SAYISAL ÖRNEK — KAP HABERİ")
text_block(s, 7.94, 2.00, 4.6, 0.50, [{"content": "71.6  ×  0.816  =  58.4", "size": 18, "bold": True, "color": INK}])
text_block(s, 7.94, 2.52, 4.6, 0.95,
           [{"content": "onay ağırlığı ≈ 0.53 → L = 1 − 0.35·0.53 = 0.816\n"
                        "Şüphe %18 düştü; skorun geri kalanı korunur.",
             "size": 10, "color": MUTED, "line": 1.15}])

card(s, 7.72, 3.96, 5.06, 1.52, accent=BLUE)
card_title(s, 7.72, 4.06, 4.6, "GÜVENİLİRLİK NEREDEN?", color=BLUE)
text_block(s, 7.94, 4.32, 4.6, 1.25,
           [{"content": "VeriShield: 6 kanal (metin, görsel, mekân-zaman, çapraz doğrulama, koordinasyon, resmi kaynak).\n"
                        "Polarite: Türkçe BERT → lexicon → LLM fallback.",
             "size": 9.5, "color": INK, "line": 1.15}])
code_strip(s, 5.70, 0.55, 12.23,
           "fusion/weighted.py → _news_adjustment()   ·   news/verishield_adapter.py · news/sentiment.py")
callout(s, 6.20, "Haber katmanı, yanlış pozitifi azaltmak için var: doğrulanmış açıklama skoru düşürür, söylenti dokunmaz.",
        size=11.5, h=0.58)


# ---------------------------------------------------------------- 12 ML
s = new_slide()
header(s, "8 · Denetimli katman: lojistik regresyon",
       "Dokuz sinyalin doğrusal olmayan etkileşimini öğrenir; katsayılar açık kaldığı için açıklanabilirlik bozulmaz.",
       12, accent=BLUE)

card(s, 0.55, 1.58, 6.40, 2.05, accent=BLUE)
formula(s, 0.78, 1.80, 5.95, 0.50, "p(y=1 | x) = σ(wᵀx + b)", tint=BLUE_L, size=15)
formula(s, 0.78, 2.34, 5.95, 0.50, "logit(p) = ln( p/(1−p) ) = wᵀx + b", tint=BLUE_L, size=14)
text_block(s, 0.80, 2.92, 5.9, 0.55,
           [{"content": "x' = (x − μ)/σ  ·  eksik değer → medyan imputer  ·  class_weight = balanced",
             "size": 9.5, "color": MUTED, "line": 1.1}])
text_block(s, 2.52, 1.82, 0.0, 0.0, [{"content": "", "size": 1, "color": MUTED}])
text_block(s, 0.78, 3.22, 5.95, 0.24, [{"content": "Çıktı p ∈ [0,1] → doğrudan sig_ml sinyali olur.", "size": 9.5, "color": BLUE}])

card(s, 0.55, 3.70, 6.40, 2.30)
card_title(s, 0.55, 3.84, 5.9, "ÖĞRENİLEN KATSAYILAR (STANDARDİZE SİNYALLER)")
coefs = [("Endeks ayrışması", 1.27, BLUE), ("iForest", 0.66, BLUE2), ("Hacim", 0.50, BLUE2),
         ("Kapanış konumu", 0.38, TEAL), ("MCD", 0.28, TEAL), ("Desen", 0.03, MUTED2),
         ("Oynaklık", -0.35, RED), ("Likidite", -0.49, RED)]
yy = 4.16
for name, val, col in coefs:
    text_block(s, 0.72, yy, 1.85, 0.22, [{"content": name, "size": 8.8, "color": INK}])
    base = 2.62
    frac = abs(val) / 1.35
    bar(s, base, yy + 0.05, 2.35, 0.13, frac, fill=col)
    text_block(s, 5.06, yy - 0.01, 0.62, 0.24,
               [{"content": f"{val:+.2f}", "size": 9, "bold": True, "color": col, "align": PP_ALIGN.RIGHT}])
    yy += 0.225

card(s, 7.18, 1.58, 5.60, 2.10, accent=TEAL)
card_title(s, 7.18, 1.72, 5.1, "EĞİTİM KURULUMU", color=TEAL)
text_block(s, 7.42, 2.00, 5.05, 1.55,
           [{"content": "30 seed × 3 senaryo × 400 gün = 36.000 gözlem\n"
                        "28.800 eğitim / 7.200 kronolojik holdout\n"
                        "Etiket: pump + subtle = 1, news_legit = 0",
             "size": 10, "color": INK, "line": 1.25},
            {"content": "Zaman sırası korunur: holdout, eğitimin geleceğidir.",
             "size": 8.8, "color": MUTED, "line": 1.1, "before": 5}])

card(s, 7.18, 3.86, 5.60, 1.30, accent=BLUE)
card_title(s, 7.18, 3.98, 5.1, "HOLDOUT AUC", color=BLUE)
text_block(s, 7.42, 4.22, 2.4, 0.55, [{"content": "0.9934", "size": 26, "bold": True, "color": INK}])
text_block(s, 9.55, 4.28, 3.05, 0.70,
           [{"content": "AUC = P(skor₊ > skor₋)\nYalnızca sentetik ayrım; gerçek doğrulama değil.",
             "size": 9, "color": MUTED, "line": 1.1}])

text_block(s, 7.18, 5.30, 5.6, 0.55,
           [{"content": "Endeks ayrışması en büyük katsayı: ML, olay çalışması yaklaşımını bağımsız olarak "
                        "yeniden keşfediyor. Yöntem tutarlılığının kanıtı.",
             "size": 9.5, "color": MUTED, "line": 1.1}])
code_strip(s, 5.92, 7.18, 5.60,
           "ml.py → train() / predict_scores()")
code_strip(s, 6.30, 0.55, 6.40,
           "scripts/train_ml.py --seeds 30 → data/models/mars_ml.joblib")


# ---------------------------------------------------------------- 13 EVT + BOCPD
s = new_slide()
header(s, "9 · İleri matematik: kuyruk ve rejim kırılması",
       "İki modül hazır ve test edilmiş; henüz füzyon ağırlığına girmiyor. Sonraki adımın matematiksel omurgası.",
       13, accent=AMBER)

card(s, 0.55, 1.58, 5.95, 4.10, accent=AMBER)
text_block(s, 0.78, 1.74, 5.5, 0.30, [{"content": "A · KUYRUK EŞİĞİ — EVT / GPD", "size": 11, "bold": True, "color": AMBER}])
formula(s, 0.78, 2.08, 5.50, 0.55, "u = Q₀.₉₀(X)", tint=AMBER_L, size=13)
formula(s, 0.78, 2.70, 5.50, 0.78, "P(X − u > y | X > u) =\n(1 + ξ·y/σ)^(−1/ξ)", tint=AMBER_L, size=12.5)
formula(s, 0.78, 3.56, 5.50, 0.50, "a = 1 − p_kuyruk", tint=AMBER_L, size=13)
text_block(s, 0.80, 4.18, 5.45, 0.60,
           [{"content": "Gauss/MAD eşiği kuyruğu hafife alır. GPD, eşiği aşan kayıpları modelleyip "
                        "kuyruk olasılığını doğrudan verir.", "size": 9.5, "color": MUTED, "line": 1.1}])
text_block(s, 0.80, 4.62, 5.45, 0.60,
           [{"content": "Eşik u = %90 yüzdelik; aşan kayıplar GPD'ye uydurulur (ξ, σ). "
                        "ξ > 0 kalın kuyruk demektir.", "size": 8.8, "color": MUTED, "line": 1.1}])
pill(s, 0.80, 5.16, 4.10, 0.32, "−%15 getiri → 0.98 (taban 0.05)", TEAL_L, color=TEAL, size=9.5)

card(s, 6.85, 1.58, 5.93, 4.10, accent=BLUE)
text_block(s, 7.08, 1.74, 5.4, 0.30, [{"content": "B · REJİM KIRILMASI — BOCPD", "size": 11, "bold": True, "color": BLUE}])
formula(s, 7.08, 2.08, 5.45, 0.62,
        "p(rₜ, x₁:ₜ) ∝ p(rₜ₋₁, x₁:ₜ₋₁) · π(xₜ | rₜ₋₁) · H(rₜ | rₜ₋₁)",
        tint=BLUE_L, size=10.5)
text_block(s, 7.10, 2.82, 5.4, 0.55,
           [{"content": "rₜ: güncel “run length” — son kırılma noktasından bu yana geçen gün sayısı. "
                        "Posterior her gün özyinelemeli güncellenir.",
             "size": 9.5, "color": MUTED, "line": 1.1}])
text_block(s, 7.10, 3.44, 5.4, 0.30, [{"content": "H(·): kırılma önseli (sabit oran 1/λ)", "size": 9.5, "color": INK}])
text_block(s, 7.10, 3.82, 5.4, 0.80,
           [{"content": "3–4σ ortalamada kayma → 0.94–1.00 olasılıkla tespit\n2σ kayma → beklenildiği gibi tespit yok",
             "size": 10, "bold": True, "color": INK, "line": 1.2}])
pill(s, 7.10, 5.16, 4.10, 0.32, "Modül hazır · füzyon ağırlığı yok", AMBER_L, color=AMBER, size=9.5)

text_block(s, 0.55, 5.86, 12.2, 0.70,
           [{"content": "Neden sonraki adım? İkisi de tek bir sinyale dönüşmeden önce eşik/kalibrasyon doğrulaması ister. "
                        "Doğrulanmamış bir sinyali skora katmak, açıklanabilirliği zayıflatır.",
             "size": 10, "color": MUTED, "line": 1.1}])
code_strip(s, 6.20, 0.55, 12.23,
           "anomaly/evt.py → fit_pot() / tail_exceedance_probability()   ·   anomaly/changepoint.py → BOCPD")
callout(s, 6.58, "İleri matematik, mevcut skoru büyütmek için değil; onu daha az varsayımla savunmak için.",
        size=11.5, h=0.42)


# ---------------------------------------------------------------- 14 açıklanabilirlik
s = new_slide()
header(s, "10 · Açıklanabilirlik: katkı ayrıştırması",
       "Skor doğrusal olduğu için her puan tam olarak bir sinyal terimine aittir. Şelale bu özdeşliğin görselidir.",
       14, accent=TEAL)

card(s, 0.55, 1.58, 6.10, 2.15, accent=TEAL)
formula(s, 0.78, 1.82, 5.60, 0.62, "Sₜ = Σⱼ φⱼ,ₜ", tint=TEAL_L, size=22)
formula(s, 0.78, 2.52, 5.60, 0.55, "φⱼ,ₜ = 100 · wⱼ aⱼ,ₜ / Σⱼ wⱼ", tint=TEAL_L, size=15)
text_block(s, 0.80, 3.14, 5.55, 0.50,
           [{"content": "Katkıların toplamı skorun kendisidir — kalan, açıklanamayan kısım yoktur.",
             "size": 9.5, "color": MUTED, "line": 1.1}])

card(s, 0.55, 3.90, 6.10, 2.10)
card_title(s, 0.55, 4.04, 5.6, "NEDEN TAM (YAKLAŞIM DEĞİL)?")
text_block(s, 0.78, 4.34, 5.65, 1.55,
           [{"content": "Model, a sinyallerinde doğrusal; dolayısıyla Shapley değerleri tam olarak φⱼ'ye eşittir. "
                        "Örnekleme yok, yaklaşım hatası yok.\n\n"
                        "Doğrusal olmayan bir modele geçilirse aynı fikir SHAP ile (Lundberg & Lee, 2017) "
                        "örneklemeli olarak uygulanır.",
             "size": 9.5, "color": INK, "line": 1.18}])

card(s, 6.95, 1.58, 5.83, 4.14)
card_title(s, 6.95, 1.74, 5.3, "ŞELALE — OZATD.IS · 20 KASIM 2026")
# mini waterfall
items = [("İşlem hacmi", 14.66, BLUE), ("MCD", 13.59, TEAL), ("ML", 12.54, "6D5BD0"),
         ("Endeksten kopma", 12.48, AMBER), ("Çok günlük desen", 9.41, GOLD),
         ("Diğer 4 sinyal", 5.96, MUTED2)]
yy = 2.06
for name, val, col in items:
    text_block(s, 7.18, yy, 1.80, 0.24, [{"content": name, "size": 9, "color": INK}])
    w = 3.35 * val / 14.66
    rect(s, 9.10, yy + 0.03, w, 0.17, fill=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.4)
    text_block(s, 9.18 + w, yy - 0.01, 0.65, 0.24,
               [{"content": f"{val:.2f}", "size": 9, "bold": True, "color": INK}])
    yy += 0.42
rect(s, 7.18, 4.62, 5.30, 0.012, fill=LINE)
text_block(s, 7.18, 4.70, 2.2, 0.28, [{"content": "Toplam", "size": 10, "bold": True, "color": MUTED}])
text_block(s, 9.60, 4.64, 2.9, 0.38, [{"content": "68.64 / 100", "size": 15, "bold": True, "color": TEAL, "align": PP_ALIGN.RIGHT}])
text_block(s, 7.18, 5.12, 5.3, 0.45,
           [{"content": "İlk beş terim, skorun %91'ini üretiyor. Açıklama bu yüzden kısa ve okunabilir.",
             "size": 9.5, "color": MUTED, "line": 1.1}])
code_strip(s, 5.72, 0.55, 12.23,
           "fusion/weighted.py → contrib_sig_* sütunları   ·   explain.py → waterfall() / summarize_day()")
callout(s, 6.22, "Açıklanabilirlik sonradan eklenen bir katman değil: skorun tanımının doğal sonucu.",
        size=11.5, h=0.55)


# ---------------------------------------------------------------- 15 uctan uca
s = new_slide()
header(s, "Uçtan uca bir gün: 20 Kasım 2026 · OZATD.IS",
       "Dokuz sinyal → ağırlıklı füzyon → 68.64 puan. Sayılar çalışan sistemin gerçek çıktısıdır.",
       15, accent=BLUE)

rows = [
    ["İşlem hacmi", "0.963", "0.1457", "14.66"],
    ["Genel anormallik (MCD)", "1.000", "0.1300", "13.59"],
    ["Öğrenilmiş şüphe (ML)", "1.000", "0.1200", "12.54"],
    ["Endeksten kopma", "0.747", "0.1600", "12.48"],
    ["Çok günlük desen", "1.000", "0.0900", "9.41"],
    ["Benzersiz hareket (iForest)", "0.450", "0.0800", "3.76"],
    ["Fiyat oynaklığı", "0.134", "0.1000", "1.40"],
    ["Kapanış konumu", "0.079", "0.0800", "0.66"],
    ["Likidite (Amihud)", "0.025", "0.0512", "0.14"],
    ["!Toplam", "!—", "!Σw = 0.9569", "!68.64"],
]
table(s, 0.55, 1.62, 7.55, ["Sinyal", "aⱼ", "wⱼ (efektif)", "φⱼ (puan)"], rows,
      row_h=0.325, header_h=0.34, fs=10, hfs=9)

card(s, 8.35, 1.62, 4.43, 2.02, accent=BLUE)
card_title(s, 8.35, 1.76, 4.0, "TEK FORMÜL, DOKUZ TERİM")
text_block(s, 8.57, 2.02, 4.0, 0.55,
           [{"content": "S = 100 · Σ wⱼaⱼ / 0.9569", "size": 13, "bold": True, "color": INK}])
text_block(s, 8.57, 2.50, 4.0, 1.10,
           [{"content": "Tahta p = 0.707 → hacim ve likidite ağırlığı kısıldı.\n"
                        "Σw 1.000 → 0.9569 → gün-bazlı normalizasyon.\n"
                        "Haber faktörü = 1.00 (o gün eşleşen haber yok).",
             "size": 9.2, "color": MUTED, "line": 1.2}])

card(s, 8.35, 3.78, 4.43, 2.20, accent=TEAL)
card_title(s, 8.35, 3.90, 4.0, "YORUM", color=TEAL)
text_block(s, 8.57, 4.16, 4.0, 1.72,
           [{"content": "Dört terim 53.3 puanı üretiyor: “çok işlem oldu” (hacim), “piyasadan koptu” "
                        "(AR), “geçmiş örneklere benziyor” (ML) ve “kombinasyon yeni” (MCD).\n\n"
                        "iForest tek başına 0.45 — füzyon olmadan karar zayıf kalırdı.",
             "size": 9.2, "color": INK, "line": 1.18}])

# alt sol: "neden 68.64?"
card(s, 0.55, 5.30, 7.55, 1.08)
card_title(s, 0.55, 5.40, 7.1, "NEDEN 68.64, NEDEN 100 DEĞİL?", size=9.5)
text_block(s, 0.78, 5.66, 7.1, 0.65,
           [{"content": "Skor ağırlıklı bir ortalamadır: dokuz sinyalin hepsi 1 olsaydı 95.69 olurdu (Σw = 0.9569). "
                        "Gerçekleşen 68.64; fark, oynaklık (0.134) ve likidite (0.025) gibi zayıf terimlerden geliyor.",
             "size": 9, "color": INK, "line": 1.15}])

text_block(s, 0.55, 6.52, 7.6, 0.26,
           [{"content": "Not: a ve w değerleri iki ondalığa yuvarlanmıştır; toplam gerçek çıktıdan alınmıştır.",
             "size": 8.5, "color": MUTED}])


# ---------------------------------------------------------------- 16 arayüz
s = new_slide()
header(s, "Aynı matematik, ekranda",
       "Katkı şelalesi ve günlük analiz: her puanın hangi sinyalden geldiği, grafikle aynı eksende okunur.",
       16, accent=TEAL)

# sol görsel
IMG_W = 5.70
IMG_H = IMG_W / 1.6
card(s, 0.55, 1.62, 6.00, IMG_H + 0.30)
s.shapes.add_picture(str(ASSETS / "03-waterfall.png"), Inches(0.70), Inches(1.69), width=Inches(IMG_W))
text_block(s, 0.55, 1.69 + IMG_H + 0.07, 6.0, 0.24,
           [{"content": "Sinyal katkı şelalesi — hangi sinyal kaç puan ekledi", "size": 9, "color": MUTED}])

card(s, 6.78, 1.62, 6.00, IMG_H + 0.30)
s.shapes.add_picture(str(ASSETS / "02-analysis.png"), Inches(6.93), Inches(1.69), width=Inches(IMG_W))
text_block(s, 6.78, 1.69 + IMG_H + 0.07, 6.0, 0.24,
           [{"content": "Hisse analizi — mum, hacim ve şüphe serisi senkron", "size": 9, "color": MUTED}])

mapping = [
    ("Şelale çubuğu", "φⱼ = 100·wⱼaⱼ / Σwⱼ"),
    ("Şüphe serisi", "Sₜ = Σⱼ φⱼ,ₜ"),
    ("“Endekse göre fazla”", "AR = R − (α + βRₘ)"),
    ("Tahta rozeti", "p = interp(log₁₀ ADV)"),
]
xx = 0.55
for head, f in mapping:
    card(s, xx, 5.92, 2.90, 0.80)
    text_block(s, xx + 0.16, 6.00, 2.6, 0.24, [{"content": head, "size": 8.5, "color": MUTED}])
    text_block(s, xx + 0.16, 6.26, 2.6, 0.34, [{"content": f, "size": 11.5, "bold": True, "color": INK}])
    xx += 3.13

text_block(s, 0.55, 5.56, 12.2, 0.28,
           [{"content": "Arayüz yeni bir model değil: aynı φⱼ terimlerinin okunabilir hali. Grafiğe tıklanan gün, "
                        "aynı formülle yeniden hesaplanır.",
             "size": 10, "color": MUTED, "line": 1.05}])


# ---------------------------------------------------------------- 17 sonuclar
s = new_slide()
header(s, "Değerlendirme: metrikler de matematiktir",
       "Sentetik senaryolarda ayrım gücü; etiketli gerçek vaka olmadığı için mutlak başarı iddiası yok.",
       17, accent=BLUE)

rows = [
    ["pump (belirgin hacim)", "1.000", "1.000", "0.986"],
    ["news_legit (meşru)", "0.993", "1.000", "0.977"],
    ["!subtle (sığ tahta)", "!0.875", "!0.974", "!0.910"],
]
table(s, 0.55, 1.62, 7.35, ["Senaryo", "Baseline", "MARS ağırlıklı", "MARS D–S"], rows,
      row_h=0.40, header_h=0.38, fs=10.5, hfs=9)
text_block(s, 0.55, 3.26, 7.3, 0.26,
           [{"content": "ROC-AUC, 10 seed ortalaması · eşik seçilmeden ayrım gücü", "size": 8.5, "color": MUTED}])

card(s, 0.55, 3.58, 7.35, 1.32, accent=BLUE)
card_title(s, 0.55, 3.70, 6.9, "AUC'NİN TANIMI")
formula(s, 0.78, 3.92, 3.05, 0.62, "AUC = P(s⁺ > s⁻)", tint=BLUE_L, size=15)
text_block(s, 4.05, 3.94, 3.60, 0.85,
           [{"content": "Pozitif bir günün skoru, negatif bir günün skorundan büyük olma olasılığı. "
                        "Eşik seçmeden ayrım gücünü ölçer.", "size": 9, "color": MUTED, "line": 1.1}])

text_block(s, 0.55, 5.02, 7.35, 0.26, [{"content": "ABLATION — SİNYAL ÇIKARILDIĞINDA ORTALAMA SKOR DÜŞÜŞÜ (PUMP)",
                                        "size": 8.5, "bold": True, "color": MUTED}])
abl = [("İşlem hacmi", 24.99, BLUE), ("Endeksten kopma", 17.84, BLUE2),
       ("MCD", 15.00, TEAL), ("iForest", 8.91, TEAL), ("Oynaklık", 5.64, AMBER), ("Likidite", 0.79, GOLD)]
yy = 5.28
for name, val, col in abl:
    text_block(s, 0.55, yy, 1.55, 0.18, [{"content": name, "size": 8.5, "color": INK}])
    bar(s, 2.15, yy + 0.03, 2.05, 0.10, val / 25, fill=col)
    text_block(s, 4.28, yy - 0.03, 0.55, 0.18, [{"content": f"{val:.2f}", "size": 8.5, "color": INK}])
    yy += 0.168

card(s, 8.15, 1.68, 4.63, 4.05, accent=TEAL)
card_title(s, 8.15, 1.84, 4.1, "BULGUNUN OKUNMASI", color=TEAL)
text_block(s, 8.38, 2.14, 4.15, 3.4,
           [{"content": "1. Belirgin hacim sıçramasında tek eşik yeterli (1.000). Bu bir başarı değil, beklenti.\n\n"
                        "2. Asıl fark ince/sığ senaryoda: 0.875 → 0.974. Çok boyutlu füzyon burada devreye girer.\n\n"
                        "3. Ablation sıralaması tasarımı doğruluyor: hacim, endeks ayrışması ve MCD en çok katkı veren üçlü.\n\n"
                        "4. AUC yalnızca sentetik ayrımı ölçer; P(manipülasyon | skor) değildir.",
             "size": 9.5, "color": INK, "line": 1.15}])
code_strip(s, 4.96, 8.15, 4.63, "experiments.py → baseline vs MARS · ablation · stres testi")
callout(s, 6.42, "Sayılar iddiayı sınırlar: “sentetikte ayrışıyor” diyebiliriz; “gerçekte yakalıyor” diyemeyiz.",
        size=11, h=0.44)


# ---------------------------------------------------------------- 18 sınırlar
s = new_slide()
header(s, "Modelin sınırları: her varsayımın bir bedeli var",
       "Formül neyi varsayıyor, varsayım kırılınca ne oluyor? Bu tablo, sonucu savunmanın ön koşulu.",
       18, accent=AMBER)

card(s, 0.55, 1.55, 6.00, 4.30, accent=BLUE)
card_title(s, 0.55, 1.69, 5.5, "MATEMATİK NEYİ GARANTİ EDER")
text_block(s, 0.78, 2.00, 5.6, 3.7,
           [{"content": "✓  Determinizm: aynı girdi + sabit seed → aynı skor.\n\n"
                        "✓  Tam ayrıştırma: Sₜ = Σⱼ φⱼ,ₜ; kalan terim yok.\n\n"
                        "✓  Ölçek birliği: her aⱼ ∈ [0,1], yüksek = daha anormal.\n\n"
                        "✓  Eksik veriye dayanıklılık: Σⱼ wⱼ yalnızca mevcut sinyaller\n     üzerinden alınır; skor çökmez.\n\n"
                        "✓  Tekrar üretilebilirlik: aynı komut, aynı tablo.",
             "size": 10.5, "color": INK, "line": 1.12}])
rect(s, 0.78, 4.10, 5.55, 0.012, fill=LINE)
text_block(s, 0.78, 4.20, 5.55, 0.26,
           [{"content": "BUNU DOĞRULAYAN TESTLER", "size": 8.8, "bold": True, "color": MUTED}])
text_block(s, 0.78, 4.48, 5.55, 1.20,
           [{"content": "76 test: MAD z ve sıfır-MAD yedeği, MCD sırası, AR/CAR el hesabı, "
                        "tahta ankrajları, füzyon kısıtı (Σw), eksik-sinyal yeniden dağıtımı, "
                        "haber çarpanı sınırları, katkı toplamı = skor.",
             "size": 9, "color": INK, "line": 1.15}])

card(s, 6.78, 1.55, 6.00, 1.42, accent=AMBER)
card_title(s, 6.78, 1.68, 5.5, "VARSAYIM 1 · DOĞRUSAL PİYASA İLİŞKİSİ", color=AMBER, size=9.5)
formula(s, 7.00, 1.96, 3.35, 0.44, "R = α + β·Rₘ + ε", tint=AMBER_L, size=12)
text_block(s, 10.45, 1.96, 2.15, 0.90,
           [{"content": "Kırılırsa: β rejim değişiminde gecikir, AR şişer.",
             "size": 8.8, "color": INK, "line": 1.1}])

card(s, 6.78, 3.08, 6.00, 1.42, accent=AMBER)
card_title(s, 6.78, 3.21, 5.5, "VARSAYIM 2 · DURAĞAN KOVARYANS", color=AMBER, size=9.5)
formula(s, 7.00, 3.49, 3.35, 0.44, "Σ ≈ sabit (MCD)", tint=AMBER_L, size=12)
text_block(s, 10.45, 3.49, 2.15, 0.90,
           [{"content": "Kırılırsa: kriz günlerinde d² yanlış büyür.",
             "size": 8.8, "color": INK, "line": 1.1}])

card(s, 6.78, 4.61, 6.00, 1.24, accent=RED)
card_title(s, 6.78, 4.72, 5.5, "VARSAYIM 3 · ETİKET VE KAPSAM", color=RED, size=9.5)
text_block(s, 7.00, 4.96, 5.55, 0.82,
           [{"content": "Etiketli gerçek vaka yok → AUC sentetiktir. Günlük frekans → emir defteri ve mikro yapı kapsam dışı. Skor ≠ kanıt.",
             "size": 8.8, "color": INK, "line": 1.15}])

code_strip(s, 6.12, 0.55, 12.23,
           "tests/ → 76 test · her formül için en az bir sınır durumu (MAD=0, tek gözlem, tam çelişki K→1)")
callout(s, 6.58, "Dürüst çerçeve: sistem “şüpheliyi öne çıkarır”, “suçluyu ilan etmez”. İnsan kararı yerinde kalır.",
        size=11.5, h=0.42, fill=AMBER)


# ---------------------------------------------------------------- 19 yol haritasi
s = new_slide()
header(s, "Durum ve sonraki adımlar",
       "5 / 7 kilometre taşı tamam. Kalan iki taş, modeli gerçek etiketle kalibre etmeye ve teslime odaklanıyor.",
       19, accent=BLUE)

pills = [("5 / 7  taş", BLUE_L, BLUE), ("4 / 4  iş paketi", TEAL_L, TEAL),
         ("52 hisse", AMBER_L, AMBER), ("76 test", ROW, MUTED)]
xx = 0.55
for label, f, c in pills:
    pill(s, xx, 1.52, 1.72, 0.34, label, f, color=c, size=10)
    xx += 1.84

card(s, 0.55, 2.00, 6.00, 1.72, accent=BLUE)
card_title(s, 0.55, 2.12, 5.5, "6 ARALIK · SON MODEL")
text_block(s, 0.78, 2.40, 5.55, 1.25,
           [{"content": "1.  Gerçek etiketli vakalar (SPK kararları → cases.csv).\n"
                        "2.  Ağırlık kalibrasyonu: kısıtlı optimizasyon (aşağıda).\n"
                        "3.  EVT ve BOCPD'yi füzyona al; eşik duyarlılığını raporla.\n"
                        "4.  Türkçe BERT'i birincil duygu kaynağı yap.\n"
                        "5.  Bootstrap ile AUC güven aralığı ekle.",
             "size": 9.5, "color": INK, "line": 1.28}])

card(s, 6.78, 2.00, 6.00, 1.72, accent=TEAL)
card_title(s, 6.78, 2.12, 5.5, "14 ARALIK · TESLİM", color=TEAL)
text_block(s, 7.00, 2.40, 5.55, 1.25,
           [{"content": "1.  Sonuç raporu (2209-A formatı) — ölçümler son modelle.\n"
                        "2.  Teknik doküman: her formül → kod satırı eşlemesi.\n"
                        "3.  Tek komutla çalışan demo (FastAPI + React).\n"
                        "4.  Test paketini yeni sinyallere genişlet.\n"
                        "5.  Yeniden üretilebilirlik: seed'li deney betiği.",
             "size": 9.5, "color": INK, "line": 1.28}])

# kalibrasyon formülü
card(s, 0.55, 3.94, 12.23, 1.05, accent=AMBER)
text_block(s, 0.78, 4.02, 4.6, 0.26,
           [{"content": "SIRADAKİ MATEMATİK: AĞIRLIK KALİBRASYONU", "size": 9, "bold": True, "color": AMBER}])
formula(s, 0.78, 4.28, 6.10, 0.58,
        "max_w  AUC(w)   s.t.  Σwⱼ = 1,  wⱼ ≥ 0", tint=AMBER_L, size=12.5)
text_block(s, 7.05, 4.32, 5.55, 0.55,
           [{"content": "AUC türevlenebilir değil → SLSQP / grid araması. Etiket geldiğinde ağırlıklar\n"
                        "sezgisel değil, ölçülmüş olur; ablation da yenilenir.",
             "size": 8.8, "color": MUTED, "line": 1.15}])

callout(s, 5.22, "Kalan işin ölçütü aynı: her yeni formül, tekrar üretilebilir bir ölçümle gelir.", size=11.5, h=0.46)

text_block(s, 0.55, 5.82, 12.2, 0.28,
           [{"content": "Bugün 5 / 7.  Sonraki iki taşta matematik genişliyor, iddia daralıyor.",
             "size": 9.5, "color": MUTED}])

adds = [
    ("EVT kuyruk sinyali", "a = 1 − (1 + ξy/σ)^(−1/ξ)", AMBER),
    ("BOCPD rejim sinyali", "P(kırılma | x₁:ₜ)", BLUE),
    ("Bootstrap AUC aralığı", "%95 GA = [q₂.₅, q₉₇.₅]", TEAL),
]
xx = 0.55
for head, f, col in adds:
    card(s, xx, 6.16, 3.94, 0.62)
    rect(s, xx, 6.16, 0.06, 0.62, fill=col)
    text_block(s, xx + 0.16, 6.20, 2.0, 0.24, [{"content": head, "size": 8.3, "color": MUTED}])
    text_block(s, xx + 0.16, 6.44, 3.65, 0.28, [{"content": f, "size": 10, "bold": True, "color": INK}])
    xx += 4.13


# ---------------------------------------------------------------- 20 kapanis
s = new_slide()
bg(s)
rect(s, 0, 0, 0.16, H, fill=BLUE)
for (x, y, d, col) in [(11.6, -1.4, 3.8, BLUE_L), (12.5, -0.4, 2.2, TEAL_L)]:
    o = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    o.fill.solid(); o.fill.fore_color.rgb = C(col); o.line.fill.background()
    o.shadow.inherit = False; _strip_style(o)

text_block(s, 0.55, 0.55, 8.8, 0.30,
           [{"content": "KAPANIŞ", "size": 11, "bold": True, "color": BLUE}])
text_block(s, 0.55, 1.05, 9.2, 2.20,
           [{"content": "Matematik, iddiayı", "size": 34, "bold": True, "color": INK, "line": 0.95},
            {"content": "ölçülebilir hale getirir.", "size": 34, "bold": True, "color": INK, "line": 0.95}])
rect(s, 0.55, 3.25, 1.30, 0.06, fill=TEAL)
text_block(s, 0.55, 3.50, 8.6, 1.0,
           [{"content": "Her sinyal test edilebilir bir formül; her puan ayrıştırılabilir bir terim; "
                        "her iddia tekrar üretilebilir bir ölçüm.",
             "size": 14, "color": "3C4A63", "line": 1.2}])

items = [
    ("Dokuz sinyal", "MAD · MCD · iForest · market model · Amihud · CLV · desen · ML · Bayes"),
    ("Tek skor", "S = 100 · Σwⱼaⱼ / Σwⱼ, kısıtlı ve gün-bazlı normalize"),
    ("Tam açıklama", "S = Σφⱼ; şelale, arayüz ve LLM aynı terimleri kullanır"),
]
yy = 4.75
for head, rest in items:
    rect(s, 0.55, yy, 0.07, 0.62, fill=BLUE)
    text_block(s, 0.78, yy - 0.02, 7.9, 0.28, [{"content": head, "size": 11.5, "bold": True, "color": INK}])
    text_block(s, 0.78, yy + 0.24, 7.9, 0.36, [{"content": rest, "size": 9.5, "color": MUTED}])
    yy += 0.74

card(s, 9.30, 1.30, 3.45, 2.55)
text_block(s, 9.55, 1.50, 3.0, 0.30, [{"content": "ARA SUNUM", "size": 9.5, "bold": True, "color": MUTED}])
text_block(s, 9.55, 1.85, 3.0, 0.55, [{"content": "5 / 7", "size": 30, "bold": True, "color": BLUE}])
text_block(s, 9.55, 2.45, 3.0, 0.55, [{"content": "kilometre taşı", "size": 12, "color": INK}])
rect(s, 9.55, 3.02, 2.95, 0.012, fill=LINE)
text_block(s, 9.55, 3.15, 3.0, 0.55, [{"content": "21 Kasım 2026\nİstanbul Gedik Üniversitesi", "size": 9.5, "color": MUTED, "line": 1.2}])

text_block(s, 9.30, 4.20, 3.45, 1.6,
           [{"content": "Sorular için:\nMARS ekibi", "size": 11, "bold": True, "color": INK, "line": 1.2},
            {"content": "Tamer Yılmaz · Ali Talip Semiz\nMehmet Efe Aytaş · Kerem Taha Yurtlu",
             "size": 9, "color": MUTED, "line": 1.3, "before": 8}])
pill(s, 9.30, 6.30, 3.45, 0.40, "Anomali skoru ≠ manipülasyon kanıtı", AMBER_L, color=AMBER, size=9)
footer(s, 20)



# ---------------------------------------------------------------- konuşmacı notları
NOTES = [
    "Açılış: sunumun odağı matematik. Her formülün kodda bir karşılığı var; sayısal örnekler 20 Kasım 2026 OZATD.IS çıktısı.",
    "Eşik kuralı: Gauss varsayımı P(z>3)=0.00135. Kalın kuyrukta (t4) aynı eşik 0.0195 → 14 kat daha sık alarm. 28.800 gözlemde 39 değil 562 alarm demek.",
    "Pipeline: her aşamanın tek çıktısı var. Sağdaki 'çıktı' satırı bir sonraki aşamanın girdisidir; sunumda bu zinciri takip edin.",
    "Dört aile: A tek değişkenli robust, B çok değişkenli geometri, C finansal model, D öğrenme+birleştirme. Her ailenin tek bir sorusu var.",
    "MAD: 1.4826 = 1/Φ⁻¹(0.75) tutarlılık sabiti. Örnek: vol_z 3.92 → MAD z 6.26 → sigmoid 0.963 → 14.66 puan. Kırılma noktası %50.",
    "MCD: kovaryans determinantını en küçük yapan temiz alt-küme. d²~χ²6; eşik dağılımdan gelir. 20 Kasım'da d² çok büyük, a=1.000.",
    "Market model: beta 0.19, endeks −%2.39 → beklenen −%2.35; gerçekleşen +%9.48 → AR +%11.83. Kayan 120 günlük OLS.",
    "iForest: s=0.450, tek başına zayıf. Füzyonun neden gerekli olduğunun en iyi örneği.",
    "Tahta: p=0.707 sığ. Hacim ağırlığı 0.180→0.1457, likidite 0.060→0.0512, Σw 0.9569. BIMAS doğrulaması: 53.8→41.7.",
    "Füzyon: kısıtlı ağırlıklı toplam, eksik sinyalde gün-bazlı normalizasyon. D-S alternatifi çelişkiyi K olarak raporlar.",
    "Haber: L(H)=1−λ·onay+0.15·çelişki, λ=0.35. KAP örneği 71.6→58.4. Doğrulanmış açıklama skoru düşürür; söylenti nötr.",
    "ML: 36.000 gözlem, kronolojik holdout, AUC 0.9934. En büyük katsayı endeks ayrışması (+1.27) — yöntem tutarlılığı.",
    "EVT/BOCPD hazır ama füzyonda değil. Doğrulanmamış sinyali skora katmak açıklanabilirliği zayıflatır.",
    "Açıklanabilirlik: S=Σφ tam özdeşlik. İlk beş terim skorun %91'i. Şelale bu yüzden kısa.",
    "Uçtan uca: 68.64 = Σφ. Σw=0.9569 → maksimum 95.69. Fark zayıf terimlerden (oynaklık, likidite).",
    "Arayüz: aynı φ terimleri. Dört kutu, dört formülün ekranda nerede olduğunu gösteriyor.",
    "Değerlendirme: subtle senaryosu 0.875→0.974 kritik bulgu. Ablation: hacim > endeks > MCD.",
    "Sınırlar: üç varsayım — doğrusal piyasa ilişkisi, durağan kovaryans, etiket/kapsam. Her birinin kırılma sonucu yazılı.",
    "Yol haritası: kalibrasyon max AUC s.t. Σw=1, w≥0 (SLSQP). Ardından EVT/BOCPD ve bootstrap GA.",
    "Kapanış: dokuz sinyal, tek skor, tam açıklama. Skor ≠ kanıt.",
]
for sl, note in zip(prs.slides, NOTES):
    tf = sl.notes_slide.notes_text_frame
    tf.text = note


prs.save(OUT)
print(f"kaydedildi: {OUT} ({len(prs.slides)} slayt)")
