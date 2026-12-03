#!/usr/bin/env python
# SPDX-License-Identifier: AGPL-3.0-only
"""MARS SON SUNUM (14 Aralik) — 22 slayt, 15 dk sunum + 5 dk demo.

Tasarim dili ara sunumla ayni (F5F7FB zemin, Calibri, mavi/teal/amber aksan,
`card`/`formula`/`code_strip` ilkelleri). Tum sayilar CALISAN sistemden gelir:
docs/results.md, docs/figures/case.json, docs/hedef-analizi.md.

Kullanim:
    .venv/bin/python scripts/build_final_sunum.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs" / "sunum-assets"
FIG = ROOT / "docs" / "figures"
OUT = ROOT / "docs" / "MARS_Son_Sunum.pptx"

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
PURPLE = "6D5BD0"

FONT = "Calibri"
W, H = 13.3333, 7.5
TOTAL = 22


def C(hexs: str) -> RGBColor:
    return RGBColor.from_string(hexs)


def _strip_style(shape) -> None:
    sp = shape._element
    style = sp.find(
        "{http://schemas.openxmlformats.org/presentationml/2006/main}style"
    )
    if style is not None:
        sp.remove(style)


def bg(slide) -> None:
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(W), Inches(H))
    s.fill.solid()
    s.fill.fore_color.rgb = C(BG)
    s.line.fill.background()
    s.shadow.inherit = False
    _strip_style(s)


def rect(slide, x, y, w, h, fill=None, line=None, lw=1.0, shape=MSO_SHAPE.RECTANGLE, radius=None):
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


def para(tf, content, size=12, bold=False, color=INK, align=PP_ALIGN.LEFT,
         first=False, before=0, after=0, line=1.0):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.line_spacing = line
    p.space_before = Pt(before)
    p.space_after = Pt(after)
    runs = content if isinstance(content, list) else [(content, {})]
    for text, over in runs:
        r = p.add_run()
        r.text = text
        style_run(r, over.get("size", size), over.get("bold", bold),
                  over.get("color", color), over.get("italic", False))
    return p


def text_block(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, pad=(0.02, 0.02, 0.02, 0.02)):
    tf = tb(slide, x, y, w, h, anchor=anchor, pad=pad)
    for i, spec in enumerate(paras):
        spec = dict(spec)
        para(tf, first=(i == 0), **spec)
    return tf


def footer(slide, n: int) -> None:
    text_block(slide, 0.55, 7.06, 8.5, 0.28,
               [{"content": "BIST Piyasa Anomali ve Açıklanabilir Risk Skorlama Sistemi",
                 "size": 9.5, "color": MUTED}])
    text_block(slide, 11.9, 7.06, 0.9, 0.28,
               [{"content": f"{n} / {TOTAL}", "size": 9.5, "color": MUTED, "align": PP_ALIGN.RIGHT}])


def header(slide, title, subtitle, n, accent=BLUE):
    bg(slide)
    rect(slide, 0, 0, 0.13, H, fill=accent)
    text_block(slide, 0.55, 0.26, 12.1, 0.70,
               [{"content": title, "size": 27, "bold": True, "color": INK, "line": 0.92}])
    rect(slide, 0.55, 1.00, 1.10, 0.065, fill=accent)
    if subtitle:
        text_block(slide, 0.55, 1.12, 12.15, 0.42,
                   [{"content": subtitle, "size": 12.5, "color": MUTED}])
    footer(slide, n)


def card(slide, x, y, w, h, accent=None, fill=WHITE, line=LINE):
    rect(slide, x, y, w, h, fill=fill, line=line, lw=1.0,
         shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.04)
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
          aligns=None, widths=None):
    n = len(cols)
    if widths:
        total = sum(widths)
        cw = [c * w / total for c in widths]
    else:
        cw = [w / n] * n
    aligns = aligns or [PP_ALIGN.LEFT] + [PP_ALIGN.RIGHT] * (n - 1)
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
            bold = False
            if isinstance(cell, str) and cell.startswith("!"):
                cell = cell[1:]
                bold = True
            para(tf, str(cell), size=fs, bold=bold, color=INK, align=aligns[j], first=True)
            cx += cw[j]
        rect(slide, x, yy + row_h - 0.012, w, 0.012, fill=LINE)
        yy += row_h
    return yy


def bar(slide, x, y, w, h, frac, fill=BLUE, track=ROW):
    rect(slide, x, y, w, h, fill=track, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    if frac > 0:
        rect(slide, x, y, max(0.04, w * min(1.0, frac)), h, fill=fill,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)


def pill(slide, x, y, w, h, text, fill, color=WHITE, size=10, bold=True):
    rect(slide, x, y, w, h, fill=fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    tf = tb(slide, x, y, w, h, anchor=MSO_ANCHOR.MIDDLE, pad=(0.06, 0.06, 0.01, 0.01))
    para(tf, text, size=size, bold=bold, color=color, align=PP_ALIGN.CENTER, first=True)


def code_strip(slide, y, x, w, text, label="KOD"):
    rect(slide, x, y, w, 0.30, fill="EDF1F7", shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    tf = tb(slide, x + 0.14, y, w - 0.28, 0.30, anchor=MSO_ANCHOR.MIDDLE, pad=(0, 0, 0, 0))
    para(tf, [(label + "  ", {"bold": True, "color": BLUE, "size": 8.5}),
              (text, {"color": MUTED, "size": 8.5})], first=True)


def callout(slide, y, text, h=0.62, fill=DARK, color=WHITE, size=13.5, x=0.55, w=12.23):
    rect(slide, x, y, w, h, fill=fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.10)
    tf = tb(slide, x + 0.28, y, w - 0.5, h, anchor=MSO_ANCHOR.MIDDLE)
    para(tf, text, size=size, bold=True, color=color, first=True, line=1.0)


def picture(slide, name, x, y, width):
    slide.shapes.add_picture(str(FIG / f"{name}.png"), Inches(x), Inches(y), width=Inches(width))


# =================================================================== veriler
CASE = json.loads((FIG / "case.json").read_text(encoding="utf-8"))
AUC = json.loads((FIG / "auc-ci.json").read_text(encoding="utf-8"))
WEIGHTS_CAL = json.loads((ROOT / "data" / "models" / "mars_weights.json").read_text(encoding="utf-8"))
ML_META = json.loads((ROOT / "data" / "models" / "mars_ml.json").read_text(encoding="utf-8"))

prs = Presentation()
prs.slide_width = Inches(W)
prs.slide_height = Inches(H)
BLANK = prs.slide_layouts[6]


def new_slide():
    return prs.slides.add_slide(BLANK)


# =================================================================== 1 KAPAK
s = new_slide()
bg(s)
rect(s, 0, 0, 0.16, H, fill=BLUE)
for (x, y, d, col) in [(11.4, -1.5, 4.0, BLUE_L), (12.4, -0.5, 2.4, TEAL_L)]:
    o = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    o.fill.solid(); o.fill.fore_color.rgb = C(col); o.line.fill.background()
    o.shadow.inherit = False; _strip_style(o)

text_block(s, 0.55, 0.42, 9.5, 0.30,
           [{"content": "İSTANBUL GEDİK ÜNİVERSİTESİ  ·  BLMS405  ·  SON SUNUM  ·  14 ARALIK 2026",
             "size": 11.5, "bold": True, "color": BLUE}])
text_block(s, 0.55, 0.92, 7.9, 2.4,
           [{"content": "Teoriden Ürüne:", "size": 34, "bold": True, "color": INK, "line": 0.95},
            {"content": "On Bir Sinyal,", "size": 34, "bold": True, "color": INK, "line": 0.95},
            {"content": "Tek Açıklanabilir Skor", "size": 34, "bold": True, "color": INK, "line": 0.95}])
text_block(s, 0.55, 3.25, 7.5, 0.40,
           [{"content": "BIST Piyasa Anomali ve Açıklanabilir Risk Skorlama Sistemi",
             "size": 15.5, "color": BLUE}])
rect(s, 0.55, 3.78, 1.30, 0.06, fill=TEAL)
text_block(s, 0.55, 4.00, 7.15, 1.0,
           [{"content": "Ara sunumda söz verilen üç eksik kapatıldı; iddialar daraltıldı, "
                        "ölçümler güven aralıklarıyla güçlendirildi. Bu sunumun odağı: "
                        "hangi formül, hangi kısıt altında, hangi sayıyı üretiyor?",
             "size": 12.5, "color": "3C4A63", "line": 1.15}])

chips = [("11 sinyal", BLUE_L, BLUE), ("22 denklem", TEAL_L, TEAL),
         ("89 test", AMBER_L, AMBER), ("%86 hedef", ROW, MUTED)]
cx = 0.55
for label, f, c in chips:
    pill(s, cx, 5.32, 1.62, 0.44, label, f, color=INK, size=11.5)
    cx += 1.86

pill(s, 0.55, 6.35, 5.35, 0.38, "TESLİM PAKETİ  ·  SLAYTLAR + MAKALE + VİDEO",
     GOLD, color=DARK, size=10.5)

card(s, 7.95, 1.05, 4.88, 5.35)
text_block(s, 8.18, 1.22, 4.4, 0.28,
           [{"content": "BU SUNUMDA KANITLANACAK", "size": 10, "bold": True, "color": MUTED}])
rows = [
    ("Çözüm çalışıyor", "11 sinyal, gerçek BIST verisi, canlı demo"),
    ("Matematik açık", "MAD · MCD · market model · GPD · BOCPD"),
    ("Kısıtlar dürüst", "SLSQP + KKT, köşe çözüm uyarısı"),
    ("Hedefler ölçülü", "%86 gerçekleşme, kalem kalem"),
]
yy = 1.60
for head, rest in rows:
    rect(s, 8.18, yy, 0.07, 0.66, fill=BLUE if yy < 3.6 else (TEAL if yy < 4.6 else AMBER))
    text_block(s, 8.40, yy - 0.02, 4.2, 0.28,
               [{"content": head, "size": 11.5, "bold": True, "color": INK}])
    text_block(s, 8.40, yy + 0.24, 4.2, 0.40,
               [{"content": rest, "size": 9.5, "color": MUTED, "line": 1.05}])
    yy += 0.90

text_block(s, 8.18, 5.30, 4.4, 0.95,
           [{"content": "Skor bir olasılık değil, göreli şüphe endeksidir. "
                        "Anomali skoru ≠ manipülasyon kanıtı.",
             "size": 9.5, "color": MUTED, "line": 1.15}])
footer(s, 1)


# =================================================================== 2 NE DEĞİŞTİ
s = new_slide()
header(s, "Ara sunumdan bu yana: üç eksik, üç ölçüm",
       "21 Kasım'da vaat edilen üç teknik madde kapatıldı. Her biri ölçülebilir bir çıktıyla.",
       2, accent=BLUE)

items = [
    ("01", "EVT + BOCPD füzyonda", "9 → 11 sinyal",
     "Kuyruk aşımı ve rejim kırılması artık skorun içinde, ölçülebilir ağırlıkla (her biri 0.04). "
     "Gerçek veride ilk kez şelaleye girdiler.", TEAL),
    ("02", "Bootstrap güven aralığı", "[alt, üst]",
     "Tabakalı percentile bootstrap, B=1000. İnce senaryoda iki yöntemin aralıkları örtüşmüyor — "
     "fark artık istatistiksel.", BLUE),
    ("03", "Ağırlık kalibrasyonu", "SLSQP + KKT",
     "Kısıtlı en küçük kareler, Σw=1 ve w≥0. Önsele çekim olmadan köşe çözüme çöktüğü "
     "ölçüldü; bu bir bulgu olarak raporlandı.", AMBER),
]
x = 0.55
for num, title, tag, desc, col in items:
    card(s, x, 1.66, 3.92, 2.95)
    rect(s, x, 1.66, 3.92, 0.10, fill=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    text_block(s, x + 0.24, 1.86, 0.9, 0.34,
               [{"content": num, "size": 20, "bold": True, "color": col}])
    pill(s, x + 2.05, 1.90, 1.60, 0.30, tag, ROW, color=col, size=9)
    text_block(s, x + 0.24, 2.34, 3.44, 0.62,
               [{"content": title, "size": 14, "bold": True, "color": INK, "line": 1.0}])
    text_block(s, x + 0.24, 3.02, 3.44, 1.45,
               [{"content": desc, "size": 10, "color": MUTED, "line": 1.2}])
    x += 4.14

card(s, 0.55, 4.86, 12.23, 0.95, accent=DARK)
text_block(s, 0.80, 5.06, 11.7, 0.62,
           [{"content": [("Etki:  ", {"bold": True, "color": BLUE}),
                         ("hedef gerçekleşme oranı %60'tan %86'ya çıktı. Kalan iki kalem "
                          "(gerçek etiketli vaka, BERT birincil duygu) veri ve donanım kısıtı — "
                          "ikisi de Bölüm 7'de nedeniyle birlikte açıklanıyor.", {"color": INK})],
             "size": 11.5, "line": 1.15}])
footer(s, 2)


# =================================================================== 3 PROBLEM
s = new_slide()
header(s, "Tek gösterge neden yetmez? Eşiğin matematiği",
       "Aynı eşik, farklı dağılımda tamamen farklı yanlış pozitif üretir.",
       3, accent=BLUE)

card(s, 0.55, 1.62, 7.05, 3.30, accent=BLUE)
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

card(s, 7.90, 1.62, 4.88, 3.30, accent=TEAL)
card_title(s, 7.90, 1.82, 4.4, "NEDEN ÇOK BOYUTLU?", color=TEAL)
bullet_list(s, 8.12, 2.18, 4.45, 1.75, [
    ("Aynı sıçrama, üç neden. ", "Haber, sığ tahta ya da manipülasyon."),
    ("Korelasyon kaybolur. ", "Hacim ve oynaklık birlikte hareket eder."),
    ("Uç değer ölçeği bozar. ", "Ortalama tek bir günle şişer."),
], size=10, gap=5, bullet_color=TEAL)
tri = [("KAP haberi", "meşru", TEAL), ("Sığ tahta", "likidite", AMBER), ("Tahtacılık", "şüpheli", RED)]
yy = 3.62
for lab, verdict, col in tri:
    rect(s, 8.12, yy, 4.42, 0.30, fill=ROW, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.4)
    text_block(s, 8.22, yy, 2.4, 0.30, [{"content": lab, "size": 9.5, "color": INK}])
    pill(s, 10.95, yy + 0.035, 1.45, 0.23, verdict, col, size=8.5)
    yy += 0.36

for x, lab, val, sub, col in [
    (0.55, "İNCE SIZINTI SENARYOSU", "0.875 → 0.977", "tekil hacim AUC → MARS füzyonu", BLUE),
    (6.35, "SİNYAL / SKOR", "11 → 1", "on bir sinyal, tek 0–100 skor", TEAL),
]:
    card(s, x, 5.06, 5.65, 0.92)
    rect(s, x, 5.06, 0.07, 0.92, fill=col)
    text_block(s, x + 0.20, 5.14, 2.4, 0.24, [{"content": lab, "size": 8.5, "bold": True, "color": MUTED}])
    text_block(s, x + 0.20, 5.36, 2.5, 0.40, [{"content": val, "size": 18, "bold": True, "color": INK}])
    text_block(s, x + 2.75, 5.34, 2.75, 0.40, [{"content": sub, "size": 9.5, "color": MUTED, "line": 1.0}])

callout(s, 6.20, "Yanlış pozitif doğrudan operasyonel maliyettir: analistin inceleyeceği vaka sayısı. "
                 "Matematik burada süs değil, kapasite kararıdır.", size=12, h=0.52)
footer(s, 3)


# =================================================================== 4 MİMARİ
s = new_slide()
header(s, "Mimari: beş aşama, on bir sinyal",
       "Her aşamanın çıktısı bir sonrakinin girdisidir; her aşama tek tek denetlenebilir.",
       4, accent=TEAL)
picture(s, "01-mimari", 0.62, 1.55, 12.05)
text_block(s, 0.55, 3.95, 12.2, 0.34,
           [{"content": "Ortak sözleşme: her sinyal 0–1 aralığında ve yüksek değer = daha anormal. "
                        "Böylece farklı ölçekler aynı skorda birleştirilebilir.",
             "size": 11, "color": MUTED}])

stats = [("52", "hisse taranıyor"), ("11", "bağımsız sinyal"),
         ("94", "otomatik test"), ("1", "0–100 skor")]
xx = 0.55
for v, l in stats:
    card(s, xx, 4.44, 2.92, 0.80)
    text_block(s, xx + 0.20, 4.50, 0.80, 0.40, [{"content": v, "size": 21, "bold": True, "color": BLUE}])
    text_block(s, xx + 0.95, 4.62, 1.85, 0.32, [{"content": l, "size": 10.5, "color": MUTED}])
    xx += 3.08

card(s, 0.55, 5.44, 6.00, 1.10)
card_title(s, 0.55, 5.54, 5.5, "LİSANS VE BAĞIMSIZLIK")
text_block(s, 0.78, 5.80, 5.6, 0.66,
           [{"content": "AGPL-3.0-only. VeriShield gömülü bileşen. Harici API zorunlu değil: "
                        "LLM yoksa kural-tabanlı gerekçeler üretilir; BERT yoksa sözlük devreye girer.",
             "size": 9.5, "color": INK, "line": 1.15}])

card(s, 6.78, 5.44, 6.00, 1.10, accent=AMBER)
card_title(s, 6.78, 5.54, 5.5, "DEMO İÇİN HAZIR", color=AMBER)
text_block(s, 7.00, 5.80, 5.6, 0.66,
           [{"content": "PYTHONPATH=src uvicorn mars.api:app --port 8010 → React terminal arayüzü. "
                        "Canlı BIST verisi veya yerel Parquet önbelleği ile çalışır.",
             "size": 9.5, "color": INK, "line": 1.15}])
footer(s, 4)


# =================================================================== 5 MATEMATİK HARİTASI
s = new_slide()
header(s, "Matematik haritası: dört aile, on bir sinyal",
       "Her sinyal bağımsız bir model değil; aynı istatistiksel çerçevenin farklı bir ölçümü.",
       5, accent=BLUE)

fams = [
    ("A · Robust tek değişkenli", BLUE, BLUE_L,
     ["z = (x − med)/(1.4826·MAD)", "a = 1/(1+e^−(z−3))"],
     "Hacim · Oynaklık · Likidite · Kapanış konumu", "4 sinyal",
     "Soru: bu değer kendi geçmişine göre uç mu?"),
    ("B · Çok değişkenli", TEAL, TEAL_L,
     ["d² = (x−μ)ᵀ Σ^(-1) (x−μ)", "s = 2^(−E[h]/c(n))"],
     "MCD-Mahalanobis · Isolation Forest", "2 sinyal",
     "Soru: bu kombinasyon daha önce görüldü mü?"),
    ("C · Finansal model", AMBER, AMBER_L,
     ["AR = R − (α+βRₘ)", "P(X−u>y|X>u)"],
     "Endeks ayrışması · Desen · Amihud · EVT · BOCPD", "5 sinyal",
     "Soru: piyasa bunu açıklıyor mu, kuyrukta mı?"),
    ("D · Öğrenme & birleştirme", PURPLE, "F0EDFB",
     ["p = σ(wᵀx + b)", "S = 100·Σwⱼaⱼ/Σwⱼ"],
     "Lojistik regresyon · Kısıtlı füzyon · D–S", "skor + haber",
     "Soru: kanıtlar tek bir sayıya nasıl döner?"),
]
x = 0.55
for title, col, tint, forms, sigs, count, q in fams:
    card(s, x, 1.62, 2.92, 4.00)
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
    text_block(s, x + 0.18, 4.96, 2.58, 0.40,
               [{"content": q, "size": 8.8, "bold": True, "color": col, "line": 1.1}])
    pill(s, x + 0.18, 5.34, 1.40, 0.26, count, tint, color=col, size=9)
    x += 3.10

text_block(s, 0.55, 5.80, 12.2, 0.36,
           [{"content": "C ailesi ara sunumda 3 sinyaldi; EVT ve BOCPD eklendi. "
                        "Matematik genişledi, gösterge sayısı 11'e çıktı.",
             "size": 10.5, "color": MUTED}])
callout(s, 6.28, "On bir sinyal → on bir terim. Skorun her puanı bu ailelerden birine geri izlenebilir.",
        size=12.5, h=0.52)
footer(s, 5)


# =================================================================== 6 MAD
s = new_slide()
header(s, "1 · Robust normalizasyon: medyan + MAD",
       "Kalın kuyruklu getiri dağılımında ortalama/standart sapma yerine kırılma noktası yüksek bir ölçek.",
       6, accent=BLUE)

card(s, 0.55, 1.60, 6.25, 2.40, accent=BLUE)
formula(s, 0.78, 1.84, 5.80, 0.50, "MAD(x) = med( |xᵢ − med(x)| )", tint=BLUE_L, size=15)
formula(s, 0.78, 2.40, 5.80, 0.50, "z = (x − med(x)) / (1.4826 · MAD(x))", tint=BLUE_L, size=14)
formula(s, 0.78, 2.96, 5.80, 0.50, "a = g(z) = 1 / (1 + e^−(z−3))", tint=BLUE_L, size=15)
text_block(s, 0.80, 3.54, 5.75, 0.35,
           [{"content": "Seviye → ölçek → [0,1] sinyal. Üç adım, üç satır kod.", "size": 10, "color": MUTED}])

bullet_list(s, 0.55, 4.16, 6.30, 1.80, [
    ("Kırılma noktası %50. ", "Gözlemlerin yarısı bozulsa da medyan ve MAD sapmaz."),
    ("1.4826 = 1/Φ⁻¹(0.75). ", "Gauss altında MAD'i σ'ya eşitler; keyfî değil."),
    ("Sigmoid neden? ", "Sürekli ve türevlenebilir → eşik çevresinde ani sıçrama yok."),
], size=10.5, gap=6)

card(s, 7.05, 1.60, 5.73, 2.95)
card_title(s, 7.05, 1.76, 5.2, "SAYISAL ÖRNEK — HACİM · OZATD.IS · 20 KASIM 2026")
ex = [("Ham gözlem", "vol_z = 3.92"), ("MAD z'ye çevir", "z = 6.26"),
      ("Sigmoid", "a = g(6.16) = 0.959"), ("Skora katkı", "13.77 puan")]
yy = 2.12
for a, b in ex:
    text_block(s, 7.28, yy, 2.10, 0.30, [{"content": a, "size": 10, "color": MUTED}])
    text_block(s, 9.40, yy, 3.10, 0.30, [{"content": b, "size": 11.5, "bold": True, "color": INK}])
    yy += 0.50
rect(s, 7.28, 4.10, 5.25, 0.012, fill=LINE)
text_block(s, 7.28, 4.18, 5.2, 0.30,
           [{"content": "Aynı gün OZATD.IS 561 günlük geçmişin en yüksek hacimlerinden birini üretti.",
             "size": 9.5, "color": BLUE}])

card(s, 7.05, 4.66, 5.73, 1.05, accent=TEAL)
card_title(s, 7.05, 4.76, 5.2, "NEREDE KULLANILIYOR", color=TEAL)
text_block(s, 7.28, 5.02, 5.25, 0.62,
           [{"content": "sig_volume · sig_volatility · sig_liquidity · sig_close_location\n"
                        "Ayrıca AR ve MCD sinyallerinin normalize edilmesinde de aynı ölçek kullanılır.",
             "size": 9.5, "color": INK, "line": 1.15}])
code_strip(s, 5.90, 0.55, 12.23,
           "features.py → robust_z() / rolling_robust_z()   ·   anomaly/robust_stats.py → squash_to_unit()")
callout(s, 6.34, "MAD, “bu değer normal mi?” sorusunu uç değerden etkilenmeden yanıtlar. "
                 "Fakat tek boyutludur — korelasyonu görmez.", size=11.5, h=0.50)
footer(s, 6)


# =================================================================== 7 MCD
s = new_slide()
header(s, "2 · Çok değişkenli aykırılık: robust Mahalanobis (MCD)",
       "Altı özelliği tek bir geometrik uzaklıkta birleştirir; kovaryansı ve uç değerleri birlikte yönetir.",
       7, accent=TEAL)

card(s, 0.55, 1.60, 6.55, 2.45, accent=TEAL)
formula(s, 0.80, 1.86, 6.05, 0.50, "Σ_MCD = argmin det(Σ_H),   |H| = h", tint=TEAL_L, size=14)
formula(s, 0.80, 2.42, 6.05, 0.50, "d² = (x − μ)ᵀ Σ^(-1) (x − μ)  ~  χ²(m = 6)", tint=TEAL_L, size=13)
formula(s, 0.80, 2.98, 6.05, 0.50, "a = 1 − P(χ²₆ > d²)", tint=TEAL_L, size=14)
text_block(s, 0.82, 3.56, 6.0, 0.34,
           [{"content": "Eşik ki-kare dağılımından gelir; “3 sigma” gibi keyfî bir sabit yok.",
             "size": 10, "color": MUTED}])

bullet_list(s, 0.55, 4.20, 6.6, 1.90, [
    ("Alt-küme seçimi. ", "MCD, determinantı en küçük yapan h ≈ %75'lik temiz alt-kümeyi arar."),
    ("Masking'e karşı. ", "Klasik kovaryans tek uç günle şişer ve diğer aykırılıkları gizler."),
    ("Korelasyonu cezalandırır. ", "Hacim ve oynaklık birlikte patlarsa aynı olay iki kez sayılmaz."),
], size=10.5, gap=6, bullet_color=TEAL)

card(s, 7.30, 1.60, 5.48, 1.70)
card_title(s, 7.30, 1.74, 5.0, "ÖZELLİK UZAYI (m = 6)")
text_block(s, 7.52, 2.00, 5.0, 1.10,
           [{"content": "log getiri · hacim z · gün içi aralık · oynaklık z · Amihud z · CLV\n\n"
                        "52 hisse × 554 gün; n ≫ m olduğu için kovaryans kestirimi kararlı.",
             "size": 9.8, "color": INK, "line": 1.2}])

card(s, 7.30, 3.48, 5.48, 1.48, accent=TEAL)
card_title(s, 7.30, 3.58, 5.0, "SAYISAL ÖRNEK — 20 KASIM 2026", color=TEAL)
text_block(s, 7.52, 3.86, 5.0, 0.55,
           [{"content": "d² çok büyük → p = P(χ²₆ > d²) ≈ 0 → a = 1.000",
             "size": 10.5, "bold": True, "color": INK}])
text_block(s, 7.52, 4.24, 5.0, 0.35,
           [{"content": "skora katkı: 13.59 puan (ağırlık 0.13)", "size": 9.5, "color": MUTED}])

card(s, 7.30, 5.10, 5.48, 0.98, accent=AMBER)
card_title(s, 7.30, 5.18, 5.0, "VE KALİBRASYONDAKİ DERS", color=AMBER)
text_block(s, 7.52, 5.42, 5.05, 0.60,
           [{"content": "Önsele çekim olmadan kalibrasyon bu sinyale 0 ağırlık verdi. "
                        "Skor düşmedi ama açıklama çöktü → Bölüm 6.3.",
             "size": 9, "color": INK, "line": 1.15}])
code_strip(s, 6.18, 0.55, 12.23,
           "anomaly/robust_stats.py → robust_mahalanobis()   ·   sklearn.covariance.MinCovDet")
footer(s, 7)


# =================================================================== 8 MARKET MODEL
s = new_slide()
header(s, "3 · Endeks ayrışması: market model ve olay çalışması",
       "Hisse getirisini piyasanın açıklayabildiği kısımdan arındırır; geriye hisseye özgü hareket kalır.",
       8, accent=AMBER)

card(s, 0.55, 1.60, 6.45, 2.45, accent=AMBER)
formula(s, 0.80, 1.84, 5.95, 0.48, "Rᵢ,ₜ = αᵢ + βᵢ Rₘ,ₜ + εᵢ,ₜ", tint=AMBER_L, size=15)
formula(s, 0.80, 2.38, 5.95, 0.48, "ARᵢ,ₜ = Rᵢ,ₜ − (αᵢ + βᵢ Rₘ,ₜ)", tint=AMBER_L, size=14)
formula(s, 0.80, 2.92, 5.95, 0.48, "CARᵢ(t₁,t₂) = Σ ARᵢ,ₜ", tint=AMBER_L, size=15)
text_block(s, 0.82, 3.48, 5.9, 0.30,
           [{"content": "β = Cov(R, Rₘ)/Var(Rₘ)   ·   α = R̄ − β·R̄ₘ   (OLS)", "size": 10, "color": MUTED}])

bullet_list(s, 0.55, 4.18, 6.5, 1.85, [
    ("Kayan beta. ", "α ve β her gün son 120 günlük pencerede yeniden tahmin edilir."),
    ("Nedensel. ", "Pencere t gününü içerir, geleceği görmez."),
    ("Ölçek. ", "Artık kendi oynaklığıyla standardize edilir: t = AR/σ_AR."),
], size=10.5, gap=6, bullet_color=AMBER)

card(s, 7.18, 1.60, 5.60, 2.65)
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
text_block(s, 7.42, 3.92, 5.0, 0.30,
           [{"content": "Piyasa düşerken hisse %9.5 yükseldi; beklenen %−2.35 → ayrışma %+11.8.",
             "size": 9.3, "color": AMBER, "line": 1.1}])

card(s, 7.18, 4.36, 5.60, 1.20, accent=TEAL)
card_title(s, 7.18, 4.46, 5.1, "ML NE DİYOR? — YÖNTEM TUTARLILIĞI", color=TEAL)
text_block(s, 7.42, 4.72, 5.1, 0.75,
           [{"content": "Lojistik regresyonun en büyük katsayısı bu sinyalde: +1.61. "
                        "Model, olay çalışması yaklaşımını bağımsız olarak yeniden keşfediyor.",
             "size": 9.3, "color": INK, "line": 1.15}])
code_strip(s, 5.70, 0.55, 12.23,
           "models/market_model.py → rolling_abnormal_returns() · signal_from_ar()   ·   özellik: car5")
callout(s, 6.22, "“Endeksten koptu” cümlesi artık bir görüş değil: β ile düzeltilmiş, ölçülmüş bir artık.",
        size=11.5, h=0.50)
footer(s, 8)


# =================================================================== 9 iFOREST + LİKİDİTE
s = new_slide()
header(s, "4 · Benzersizlik ve likidite bağlamı",
       "İki farklı soru, aynı veri: “nadir mi?” ve “bu tahtada ne kadar kolay oynar?”",
       9, accent=TEAL)

card(s, 0.55, 1.60, 6.00, 2.55, accent=TEAL)
card_title(s, 0.55, 1.74, 5.5, "ISOLATION FOREST — BENZERSİZLİK", color=TEAL)
formula(s, 0.78, 2.04, 5.50, 0.46, "h(x) = kökten yaprağa adım sayısı", tint=TEAL_L, size=12)
formula(s, 0.78, 2.56, 5.50, 0.46, "c(n) = 2 ln(n−1) + 0.5772 − 2(n−1)/n", tint=TEAL_L, size=11.5)
formula(s, 0.78, 3.08, 5.50, 0.46, "s(x,n) = 2^(−E[h(x)] / c(n))", tint=TEAL_L, size=13)
text_block(s, 0.80, 3.62, 5.45, 0.45,
           [{"content": "s → 1 anormal, s → 0.5 normal. 200 ağacın ortalaması varyansı düşürür.",
             "size": 9.3, "color": MUTED, "line": 1.1}])

card(s, 0.55, 4.30, 6.00, 1.78)
card_title(s, 0.55, 4.40, 5.5, "MCD İLE FARKI")
text_block(s, 0.78, 4.66, 5.55, 1.35,
           [{"content": "MCD: “korelasyon yapısına göre ne kadar uzak?” — yön ve büyüklük verir.\n\n"
                        "iForest: “ne kadar izole / seyrek?” — dağılım varsayımı istemez.\n\n"
                        "İkisi aynı özellik matrisinde çalışır; biri diğerinin kör noktasını kapatır.",
             "size": 9.2, "color": INK, "line": 1.15}])

card(s, 6.78, 1.60, 6.00, 2.55, accent=AMBER)
card_title(s, 6.78, 1.74, 5.5, "LİKİDİTE — AMİHUD VE TAHTA ÖNSELİ", color=AMBER)
formula(s, 7.00, 2.04, 5.55, 0.44, "ILLIQₜ = |rₜ| / (Pₜ · Vₜ) × 10⁹", tint=AMBER_L, size=12)
formula(s, 7.00, 2.54, 5.55, 0.44, "p = interp(log₁₀ ADV; 1.00 @ 10⁷ … 0.15 @ 10¹⁰)", tint=AMBER_L, size=10.5)
formula(s, 7.00, 3.04, 5.55, 0.44, "w̃_hacim = w_hacim · (1 − 0.65·(1−p))", tint=AMBER_L, size=11.5)
text_block(s, 7.02, 3.58, 5.5, 0.45,
           [{"content": "Manipülasyon sığ tahtalarda yoğunlaşır (Aggarwal & Wu 2006). "
                        "Veto değil: kalan ağırlık diğerlerine dağıtılır.",
             "size": 9.3, "color": MUTED, "line": 1.1}])

card(s, 6.78, 4.30, 6.00, 1.78, accent=BLUE)
card_title(s, 6.78, 4.40, 5.5, "DOĞRULAMA (16 EKİM 2026)", color=BLUE)
text_block(s, 7.00, 4.66, 5.6, 1.35,
           [{"content": "BIMAS (mega likit): şüphe 53.8 → 41.7.\n"
                        "KAREL (p=0.82) ve SMART (p=0.94): tam ağırlık korundu.\n\n"
                        "Yani likidite bağlamı skoru cezalandırmıyor; aynı hacim sıçramasının "
                        "farklı tahtalarda farklı anlam taşıdığını modelliyor.",
             "size": 9.2, "color": INK, "line": 1.15}])
code_strip(s, 6.22, 0.55, 12.23,
           "anomaly/iforest.py → fit_isolation_forest()   ·   anomaly/tahta.py → tahta_prior()   ·   fusion/weighted.py → _apply_tahta_modulation()")
footer(s, 9)


# =================================================================== 10 EVT
s = new_slide()
header(s, "5 · Kuyruk eşiği: EVT / GPD — artık skorun içinde",
       "Gauss/MAD eşiği kuyruğu hafife alır. GPD, eşiği aşan kayıpları modelleyip olasılığı doğrudan verir.",
       10, accent=AMBER)

card(s, 0.55, 1.58, 6.55, 2.75, accent=AMBER)
card_title(s, 0.55, 1.72, 6.0, "EŞİK-ÜSTÜ YAKLAŞIMI (PEAKS OVER THRESHOLD)", color=AMBER)
formula(s, 0.78, 2.04, 6.05, 0.46, "u = Q₀.₉₀( |r| )", tint=AMBER_L, size=13)
formula(s, 0.78, 2.56, 6.05, 0.60,
        "P(X − u > y | X > u) = (1 + ξ y / σ)^(−1/ξ)", tint=AMBER_L, size=12.5)
formula(s, 0.78, 3.24, 6.05, 0.44, "a = 1 − p_kuyruk", tint=AMBER_L, size=13)
text_block(s, 0.80, 3.78, 6.0, 0.66,
           [{"content": "|r| kullanılır: yukarı sıçrama ve aşağı çöküş aynı kuyruk modeliyle temsil edilir. "
                        "Sağdaki şekilde eşik u = %90 yüzdelik; aşan kayıplar GPD'ye uydurulur (ξ, σ). "
                        "ξ > 0 kalın kuyruk demektir.",
             "size": 8.8, "color": MUTED, "line": 1.12}])

bullet_list(s, 0.55, 4.48, 6.6, 1.60, [
    ("Nedensel uyum. ", "Parametreler yalnızca geçmişle, 20 günde bir yeniden kestirilir."),
    ("Eşik altında tam 0. ", "Kuyruk dışı güne yapay şüphe eklenmez — sinyalin dürüstlük sözleşmesi."),
    ("Doğrulanmış. ", "|r| > q₉₀ olan günlerde ortalama 0.969, normal günlerde 0.031."),
], size=10.2, gap=6, bullet_color=AMBER)

picture(s, "06-evt-kuyruk", 7.62, 1.56, 4.95)

card(s, 0.55, 5.66, 12.23, 0.72, accent=TEAL)
text_block(s, 0.80, 5.84, 11.8, 0.45,
           [{"content": [("Test edilmiş sözleşme:  ", {"bold": True, "color": TEAL}),
                         ("eşik altında a = 0 · ısınma döneminde NaN · serinin sonu değişince "
                          "geçmiş değişmiyor (nedensellik testi geçiyor).", {"color": INK})],
             "size": 10.2}])
footer(s, 10)


# =================================================================== 11 BOCPD
s = new_slide()
header(s, "6 · Rejim kırılması: BOCPD — kalıcı değişimi gürültüden ayırmak",
       "Tek günlük sıçrama bir olaydır; rejim değişimi bir yapıdır. Skor ikisini de taşımalı.",
       11, accent=BLUE)

card(s, 0.55, 1.58, 6.30, 2.45, accent=BLUE)
card_title(s, 0.55, 1.72, 5.8, "BAYESÇİ ÇEVRİMİÇİ DEĞİŞİM NOKTASI", color=BLUE)
formula(s, 0.78, 2.04, 5.85, 0.98,
        "p(rₜ, x₁:ₜ) ∝ p(rₜ₋₁, x₁:ₜ₋₁) · π(xₜ | rₜ₋₁) · H(rₜ | rₜ₋₁)",
        tint=BLUE_L, size=10.5)
text_block(s, 0.80, 3.10, 5.8, 0.80,
           [{"content": "rₜ: güncel “koşu uzunluğu” — son kırılma noktasından bu yana geçen gün sayısı. "
                        "Posterior her gün özyinelemeli güncellenir.",
             "size": 9.5, "color": MUTED, "line": 1.15}])

bullet_list(s, 0.55, 4.18, 6.35, 1.85, [
    ("Tehlike oranı 1/120. ", "Ortalama 120 günde bir kırılma önseli; keyfî değil, yapılandırılabilir."),
    ("Tek günlük gürültüye kapalı. ", "Sabit seride tetiklenmiyor (test: max < 0.5)."),
    ("Gerçek veride çalıştı. ", "27 Kasım 2026 OZATD.IS: 4.37 puan ile şelalede ilk beşe girdi."),
], size=10.2, gap=6, bullet_color=BLUE)

card(s, 7.10, 1.58, 5.68, 2.30, accent=AMBER)
card_title(s, 7.10, 1.72, 5.2, "AYIRT EDİCİLİK (SENTETİK, 6 SEED)", color=AMBER)
stat = [("Enjeksiyon günü ortalaması", "0.749"), ("Normal gün ortalaması", "0.000"),
        ("Test: 3–4σ kayma", "yakalanıyor"), ("Test: sabit seri", "tetiklenmiyor")]
yy = 2.06
for a, b in stat:
    text_block(s, 7.34, yy, 3.0, 0.30, [{"content": a, "size": 9.5, "color": MUTED}])
    text_block(s, 10.42, yy, 2.10, 0.30, [{"content": b, "size": 10.5, "bold": True, "color": INK}])
    yy += 0.44

card(s, 7.10, 4.02, 5.68, 2.00, accent=TEAL)
card_title(s, 7.10, 4.12, 5.2, "NEDEN AYRI BİR SİNYAL?", color=TEAL)
text_block(s, 7.32, 4.40, 5.25, 1.55,
           [{"content": "Hacim ve oynaklık tek günü ölçer. Bir hisse aylarca sakin seyredip sonra "
                        "haftalarca farklı davranmaya başlarsa, tek günlük sinyaller bunu "
                        "“normal” görür.\n\n"
                        "BOCPD bu yapısal kaymayı ayrı bir olasılık olarak raporlar; füzyonda 0.04 "
                        "ağırlıkla yer alır.",
             "size": 9.2, "color": INK, "line": 1.16}])
code_strip(s, 6.14, 0.55, 12.23,
           "anomaly/changepoint.py → changepoint_signal(hazard=1/120)   ·   signals.py → sig_changepoint")
footer(s, 11)


# =================================================================== 12 FÜZYON
s = new_slide()
header(s, "7 · Füzyon: kısıtlı ağırlıklı toplam",
       "On bir sinyali tek skora indirir. Ağırlıklar simpleks üzerinde; eksik sinyal günü bozmaz.",
       12, accent=BLUE)

card(s, 0.55, 1.58, 7.35, 2.30, accent=BLUE)
formula(s, 0.80, 1.82, 6.85, 0.62, "Sₜ = 100 · Σⱼ wⱼ aⱼ,ₜ / Σⱼ wⱼ", tint=BLUE_L, size=20)
formula(s, 0.80, 2.50, 6.85, 0.48, "kısıt:  wⱼ ≥ 0,   Σⱼ wⱼ = 1", tint=BLUE_L, size=13)
formula(s, 0.80, 3.04, 6.85, 0.48, "gün-bazlı:  Σⱼ → yalnızca o gün mevcut (finite) sinyaller", tint=BLUE_L, size=11.5)
text_block(s, 0.82, 3.56, 6.8, 0.30,
           [{"content": "Eksik sinyal (ör. ML modeli yok) ağırlığı diğerlerine dağıtır; skoru sistematik düşürmez.",
             "size": 9.5, "color": MUTED}])

card(s, 8.10, 1.58, 4.68, 2.30, accent=TEAL)
card_title(s, 8.10, 1.72, 4.2, "ALTERNATİF: DEMPSTER–SHAFER", color=TEAL)
text_block(s, 8.34, 2.00, 4.2, 1.85,
           [{"content": "mⱼ({A}) = aⱼ·rⱼ\nmⱼ({N}) = (1−aⱼ)·rⱼ\nmⱼ(U) = 1−rⱼ", "size": 10.5, "bold": True, "color": INK, "line": 1.15},
            {"content": "K = m₁(A)m₂(N) + m₁(N)m₂(A)\nBel(A) = Σ_{X∩Y=A} m₁(X)m₂(Y) / (1−K)", "size": 9.5, "color": INK, "line": 1.15, "before": 5}])

card(s, 0.55, 4.02, 12.23, 1.02)
formula(s, 0.78, 4.16, 6.10, 0.72, "φⱼ,ₜ = 100 · wⱼ aⱼ,ₜ / Σⱼ wⱼ   ⇒   Sₜ = Σⱼ φⱼ,ₜ", tint=ROW, size=12.5)
text_block(s, 7.10, 4.22, 5.4, 0.66,
           [{"content": "Doğrusallık sayesinde katkı ayrıştırması tam: yaklaşım, örnekleme "
                        "veya SHAP gerekmez.",
             "size": 10, "color": MUTED, "line": 1.1}])

text_block(s, 0.55, 5.20, 6.0, 0.28, [{"content": "NEDEN BU AİLE?", "size": 10, "bold": True, "color": MUTED}])
bullet_list(s, 0.55, 5.44, 12.2, 0.90, [
    ("Ağırlıklı toplam. ", "Hızlı, kararlı, ayrıştırılabilir; ağırlıklar arayüzden ayarlanabilir."),
    ("D–S. ", "Çelişkiyi (K → 1) ayrı bir sayı olarak raporlar; ama birleştirme sırasına duyarlıdır."),
    ("Ama bedeli var. ", "Simpleks kısıtı köşe çözümlere açıktır — bu bir sonraki slaytın konusu."),
], size=10.2, gap=2)
code_strip(s, 6.42, 0.55, 12.23,
           "fusion/weighted.py → fuse()   ·   fusion/evidence.py → fuse_evidence()")
footer(s, 12)


# =================================================================== 13 KALİBRASYON
s = new_slide()
header(s, "8 · Kalibrasyon: neden SLSQP, neden gradyan değil?",
       "Kısıtların geometrisi çözücüyü belirler; hedef fonksiyonunun seçimi ise sonucu.",
       13, accent=PURPLE)

card(s, 0.55, 1.56, 6.40, 1.70, accent=PURPLE)
card_title(s, 0.55, 1.68, 5.9, "KISITLI PROBLEM", color=PURPLE)
formula(s, 0.78, 1.96, 5.95, 0.48,
        "min_w ‖Xw − y‖²/n + λ‖w‖² + κ‖w − w₀‖²", tint="F0EDFB", size=11.5)
formula(s, 0.78, 2.48, 5.95, 0.44, "s.t.  Σwⱼ = 1,   wⱼ ≥ 0", tint="F0EDFB", size=12)

text_block(s, 0.55, 3.42, 6.40, 0.26,
           [{"content": "NEDEN SLSQP?", "size": 10, "bold": True, "color": MUTED}])
bullet_list(s, 0.55, 3.66, 6.45, 1.95, [
    ("KKT doğrudan. ", "Her yinelemede KKT sistemi çözülür; aktif küme (hangi wⱼ = 0) açıkça belirlenir."),
    ("Kutu kısıtı. ", "Gradyan inişi w ≥ 0'ı ancak izdüşüm/ceza ile yaklaşık sağlar; köşede yavaşlar."),
    ("Ama şu var. ", "AUC türevlenemez → doğrudan max AUC(w) verilemez. Türevlenebilir vekil kullanılır."),
], size=9.8, gap=5, bullet_color=PURPLE)

card(s, 7.10, 1.56, 5.68, 1.62, accent=RED)
card_title(s, 7.10, 1.66, 5.2, "ÖLÇÜLEN BAŞARISIZLIK (κ = 0)", color=RED, size=9.5)
text_block(s, 7.32, 1.92, 5.25, 1.20,
           [{"content": "11 ağırlığın 7'si tam sıfıra çöktü:\n"
                        "changepoint 0.442 · ml 0.331 · evt 0.140 · volume 0.087",
             "size": 9.8, "bold": True, "color": INK, "line": 1.2},
            {"content": "AUC düşmedi (0.9960 → 0.9952) ama açıklanabilirlik çöktü.",
             "size": 9, "color": RED, "line": 1.1, "before": 4}])

card(s, 7.10, 3.30, 5.68, 1.30, accent=TEAL)
card_title(s, 7.10, 3.40, 5.2, "NEDEN?", color=TEAL, size=9.5)
text_block(s, 7.32, 3.66, 5.25, 0.90,
           [{"content": "y ikili (ort. 0.020), Xw sürekli. Kareler hatasını küçültmenin en kısa yolu "
                        "tüm günlere küçük sabit skor vermek. Ayrıca sinyaller korelasyonlu → XᵀX tekil, "
                        "çözüm tek değil.",
             "size": 9, "color": INK, "line": 1.14}])

card(s, 7.10, 4.72, 5.68, 1.16, accent=BLUE)
card_title(s, 7.10, 4.82, 5.2, "ÇÖZÜM", color=BLUE, size=9.5)
text_block(s, 7.32, 5.08, 5.25, 0.76,
           [{"content": "κ = 0.02 önsele çekim + çıktı \"active: false\" (öneri). Sistem uzman "
                        "ağırlıklarıyla çalışıyor; kalibrasyon belgelenmiş bir alternatif.",
             "size": 9, "color": INK, "line": 1.14}])

callout(s, 6.14, "Yerel minimum değil: problem dışbükey, çözüm global. Sorun amaç fonksiyonunun "
                 "yanlış seçilmesi. Bunu yazmak, “optimizasyon çalıştı” demekten daha dürüst.",
        size=11, h=0.66, fill=RED)
footer(s, 13)


# =================================================================== 14 HABER
s = new_slide()
header(s, "9 · Haber katmanı: Bayesçi düzeltme",
       "Doğrulanmış haber, hareketin “meşru” olma olasılığını artırır; skoru sınırlı bir çarpanla düşürür. Veto değil.",
       14, accent=TEAL)

card(s, 0.55, 1.58, 7.05, 2.55, accent=TEAL)
formula(s, 0.80, 1.82, 6.55, 0.48, "news_value = polarite × alaka × f(güvenilirlik)", tint=TEAL_L, size=12.5)
formula(s, 0.80, 2.36, 6.55, 0.48, "L(H) = 1 − λ·onay + 0.15·çelişki,   λ = 0.35", tint=TEAL_L, size=13)
formula(s, 0.80, 2.90, 6.55, 0.48, "S_haber = S_taban × clip(L(H), 0.15, 1.25)", tint=TEAL_L, size=13)
text_block(s, 0.82, 3.46, 6.5, 0.55,
           [{"content": "Bayesçi okuma: P(A | H) ∝ P(A) · P(H | A) / P(H). Onaylayan doğrulanmış haber, "
                        "manipülasyon olasılığını düşüren bir olabilirlik üretir.",
             "size": 9.3, "color": MUTED, "line": 1.1}])

bullet_list(s, 0.55, 4.28, 7.10, 1.75, [
    ("Aynı yön + doğrulanmış. ", "L < 1 → şüphe düşer; haber hareketi açıklıyorsa bu bilgidir."),
    ("Çelişen güvenilir haber. ", "L > 1 → hafif artış; açıklama hareketle uyuşmuyor."),
    ("Düşük güvenilirlik. ", "Katkı ≈ 0 → söylenti nötr kalır, skoru kirletmez."),
], size=10.2, gap=6, bullet_color=TEAL)

card(s, 7.72, 1.58, 5.06, 2.20)
card_title(s, 7.72, 1.72, 4.6, "SAYISAL ÖRNEK — KAP HABERİ")
text_block(s, 7.94, 2.00, 4.6, 0.50, [{"content": "71.6  ×  0.816  =  58.4", "size": 18, "bold": True, "color": INK}])
text_block(s, 7.94, 2.52, 4.6, 0.95,
           [{"content": "onay ağırlığı ≈ 0.53 → L = 1 − 0.35·0.53 = 0.816\n"
                        "Şüphe %18 düştü; skorun geri kalanı korunur.",
             "size": 9.8, "color": MUTED, "line": 1.15}])

card(s, 7.72, 3.94, 5.06, 1.30, accent=BLUE)
card_title(s, 7.72, 4.04, 4.6, "GÜVENİLİRLİK NEREDEN?", color=BLUE)
text_block(s, 7.94, 4.30, 4.6, 0.90,
           [{"content": "VeriShield: 6 kanal (metin, görsel, mekân-zaman, çapraz doğrulama, "
                        "koordinasyon, resmi kaynak). Polarite: Türkçe BERT → lexicon → LLM fallback.",
             "size": 9, "color": INK, "line": 1.14}])

card(s, 7.72, 5.40, 5.06, 0.72, accent=AMBER)
text_block(s, 7.94, 5.56, 4.65, 0.45,
           [{"content": "BERT bu ortamda kurulu değil → lexicon devrede, etiket şeffaf. (Bölüm 7)",
             "size": 8.5, "color": INK, "line": 1.1}])
code_strip(s, 6.30, 0.55, 7.05,
           "fusion/weighted.py → _news_adjustment()   ·   news/sentiment.py")
footer(s, 14)


# =================================================================== 15 ML
s = new_slide()
header(s, "10 · Denetimli katman: 11 özellik, açık katsayılar",
       "Sinyallerin etkileşimini öğrenir; katsayılar açık kaldığı için açıklanabilirlik bozulmaz.",
       15, accent=BLUE)

coefs = sorted(ML_META["coefficients"].items(), key=lambda kv: -abs(kv[1]))
card(s, 0.55, 1.56, 6.20, 2.05, accent=BLUE)
formula(s, 0.78, 1.78, 5.75, 0.46, "p(y=1 | x) = σ(wᵀx + b)", tint=BLUE_L, size=14)
formula(s, 0.78, 2.28, 5.75, 0.44, "logit(p) = ln( p/(1−p) ) = wᵀx + b", tint=BLUE_L, size=13)
text_block(s, 0.80, 2.82, 5.7, 0.65,
           [{"content": "x' = (x − μ)/σ  ·  eksik değer → medyan imputer  ·  class_weight = balanced\n"
                        "Çıktı p ∈ [0,1] → doğrudan sig_ml sinyali olur.",
             "size": 9.3, "color": MUTED, "line": 1.2}])

card(s, 0.55, 3.76, 6.20, 2.28)
card_title(s, 0.55, 3.88, 5.7, "ÖĞRENİLEN KATSAYILAR (STANDARDİZE)")
yy = 4.16
for name, val in coefs[:8]:
    label = name.replace("sig_", "").replace("_", " ")
    col = BLUE if val > 0.5 else (BLUE2 if val > 0 else RED)
    text_block(s, 0.70, yy, 1.95, 0.20, [{"content": label, "size": 8.2, "color": INK}])
    bar(s, 2.70, yy + 0.04, 2.30, 0.12, abs(val) / 1.7, fill=col)
    text_block(s, 5.06, yy - 0.02, 0.65, 0.22,
               [{"content": f"{val:+.2f}", "size": 8.6, "bold": True, "color": col, "align": PP_ALIGN.RIGHT}])
    yy += 0.225

card(s, 7.05, 1.56, 5.73, 1.72, accent=TEAL)
card_title(s, 7.05, 1.68, 5.2, "EĞİTİM KURULUMU", color=TEAL)
text_block(s, 7.28, 1.94, 5.2, 1.25,
           [{"content": "30 seed × 3 senaryo × 400 gün = 36.000 gözlem\n"
                        "28.800 eğitim / 7.200 kronolojik holdout\n"
                        "Etiket: pump + subtle = 1, news_legit = 0",
             "size": 9.6, "color": INK, "line": 1.3}])

card(s, 7.05, 3.42, 5.73, 1.32, accent=BLUE)
card_title(s, 7.05, 3.54, 5.2, "HOLDOUT AUC", color=BLUE)
text_block(s, 7.28, 3.78, 2.4, 0.55,
           [{"content": f"{ML_META['holdout_auc']:.4f}", "size": 24, "bold": True, "color": INK}])
text_block(s, 9.35, 3.84, 3.25, 0.78,
           [{"content": "AUC = P(skor₊ > skor⁻)\nYalnızca sentetik ayrım; gerçek doğrulama değil.",
             "size": 8.8, "color": MUTED, "line": 1.1}])

card(s, 7.05, 4.88, 5.73, 1.16, accent=AMBER)
card_title(s, 7.05, 4.98, 5.2, "NEGATİF KATSAYILAR — DİKKAT", color=AMBER, size=9.5)
text_block(s, 7.28, 5.24, 5.25, 0.72,
           [{"content": "changepoint −0.68, evt −0.18: korelasyonlu sinyallerde model “dekorrelasyon” "
                        "yapıyor. Bu, puan yönünü değil koşullu katkıyı gösterir; füzyon ağırlıkları "
                        "her zaman pozitif.",
             "size": 8.6, "color": INK, "line": 1.1}])
code_strip(s, 6.30, 0.55, 6.20,
           "scripts/train_ml.py --seeds 30 → data/models/mars_ml.joblib")
footer(s, 15)


# =================================================================== 16 AÇIKLANABİLİRLİK
s = new_slide()
header(s, "11 · Açıklanabilirlik: katkı ayrıştırması tam",
       "Skor doğrusal olduğu için her puan tam olarak bir sinyal terimine aittir. Şelale bu özdeşliğin görselidir.",
       16, accent=TEAL)

card(s, 0.55, 1.58, 6.10, 2.05, accent=TEAL)
formula(s, 0.78, 1.82, 5.60, 0.62, "Sₜ = Σⱼ φⱼ,ₜ", tint=TEAL_L, size=22)
formula(s, 0.78, 2.50, 5.60, 0.52, "φⱼ,ₜ = 100 · wⱼ aⱼ,ₜ / Σⱼ wⱼ", tint=TEAL_L, size=14)
text_block(s, 0.80, 3.10, 5.55, 0.50,
           [{"content": "Katkıların toplamı skorun kendisidir — kalan, açıklanamayan kısım yoktur.",
             "size": 9.5, "color": MUTED, "line": 1.1}])

card(s, 0.55, 3.80, 6.10, 2.20)
card_title(s, 0.55, 3.94, 5.6, "NEDEN TAM (YAKLAŞIM DEĞİL)?")
text_block(s, 0.78, 4.24, 5.65, 1.65,
           [{"content": "Model, a sinyallerinde doğrusal; dolayısıyla Shapley değerleri tam olarak φⱼ'ye "
                        "eşittir. Örnekleme yok, yaklaşım hatası yok.\n\n"
                        "Doğrusal olmayan bir modele geçilirse aynı fikir SHAP ile (Lundberg & Lee, 2017) "
                        "örneklemeli olarak uygulanır.",
             "size": 9.3, "color": INK, "line": 1.18}])

card(s, 6.95, 1.58, 5.83, 4.42)
card_title(s, 6.95, 1.74, 5.3, f"ŞELALE — {CASE['ticker']} · {CASE['date']}")
items = CASE["waterfall"]
colors = [BLUE, TEAL, PURPLE, AMBER, GOLD]
yy = 2.10
maxv = max(i["points"] for i in items)
for i, item in enumerate(items):
    col = colors[i % len(colors)]
    text_block(s, 7.18, yy, 1.95, 0.24, [{"content": item["signal"], "size": 9, "color": INK}])
    w = 3.20 * item["points"] / maxv
    rect(s, 9.15, yy + 0.03, w, 0.17, fill=col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.4)
    text_block(s, 9.23 + w, yy - 0.01, 0.70, 0.24,
               [{"content": f"{item['points']:.2f}", "size": 9, "bold": True, "color": INK}])
    yy += 0.50
rect(s, 7.18, 4.72, 5.30, 0.012, fill=LINE)
text_block(s, 7.18, 4.80, 2.4, 0.28, [{"content": "Toplam skor", "size": 10, "bold": True, "color": MUTED}])
text_block(s, 9.60, 4.74, 2.90, 0.38,
           [{"content": f"{CASE['score']:.2f} / 100", "size": 15, "bold": True, "color": TEAL,
             "align": PP_ALIGN.RIGHT}])
text_block(s, 7.18, 5.24, 5.3, 0.60,
           [{"content": "İlk beş terim skorun büyük bölümünü üretiyor. Açıklama bu yüzden kısa ve okunabilir.",
             "size": 9.2, "color": MUTED, "line": 1.1}])
code_strip(s, 6.12, 0.55, 12.23,
           "fusion/weighted.py → contrib_sig_* sütunları   ·   explain.py → waterfall() / summarize_day() / signal_catalog()")
callout(s, 6.52, "Açıklanabilirlik sonradan eklenen bir katman değil: skorun tanımının doğal sonucu.",
        size=11.5, h=0.44)
footer(s, 16)


# =================================================================== 17 UÇTAN UCA
s = new_slide()
header(s, f"Uçtan uca bir gün: {CASE['date']} · {CASE['ticker']}",
       "On bir sinyal → ağırlıklı füzyon. Sayılar çalışan sistemin gerçek çıktısıdır.",
       17, accent=BLUE)

# a_j ve w_j case.json'dan okunur. Onceki surumde bunlar elle yazilmisti ve
# a_j degerleri bir gunden, puanlar baska gunden alinmisti (slayt kendi
# icinde celisiyordu: "cok gunluk desen" icin a=1.000 yaziyordu, gercek 0.986).
_CASE_SIGNAL_NAMES = ["İşlem hacmi", "Genel anormallik (MCD)", "Çok günlük desen",
                      "Benzersiz hareket (iForest)", "Rejim kırılması (BOCPD)"]


def _fmt_a(x):
    return "—" if x is None else f"{x:.3f}"


def _fmt_w(x):
    return "—" if x is None else f"{x:.3f}"


rows = [
    [_CASE_SIGNAL_NAMES[i],
     _fmt_a(CASE["waterfall"][i].get("a")),
     _fmt_w(CASE["waterfall"][i].get("w")),
     f"{CASE['waterfall'][i]['points']:.2f}"]
    for i in range(5)
]
rows += [
    ["Diğer 6 sinyal", "—", "—", "—"],
    ["!Toplam", "!—", "!Σw = 1.000", f"!{CASE['score']:.2f}"],
]
table(s, 0.55, 1.62, 7.55, ["Sinyal", "aⱼ", "wⱼ", "φⱼ (puan)"], rows,
      row_h=0.33, header_h=0.34, fs=10, hfs=9, widths=[3.6, 1.2, 1.5, 1.4])

card(s, 8.35, 1.62, 4.43, 2.20, accent=BLUE)
card_title(s, 8.35, 1.76, 4.0, "TEK FORMÜL, ON BİR TERİM")
text_block(s, 8.57, 2.02, 4.0, 0.34,
           [{"content": "S = 100 · Σ wⱼaⱼ / Σwⱼ", "size": 12.5, "bold": True, "color": INK}])
text_block(s, 8.57, 2.44, 4.0, 1.28,
           [{"content": "Tahta p = 0.71 → hacim ve likidite ağırlığı kısıldı.\n"
                        "Gün-bazlı normalizasyon devreye girdi.\n"
                        "Haber faktörü = 1.00 (eşleşen haber yok).\n"
                        "Katkıların toplamı = skor (tam).",
             "size": 9, "color": MUTED, "line": 1.25}])

card(s, 8.35, 3.96, 4.43, 2.20, accent=TEAL)
card_title(s, 8.35, 4.06, 4.0, "YORUM", color=TEAL)
text_block(s, 8.57, 4.32, 4.0, 1.72,
           [{"content": "Dört terim skorun büyük bölümünü üretiyor: “çok işlem oldu” (hacim), "
                        "“piyasadan koptu” (MCD), “birkaç gündür sürüyor” (desen) ve "
                        "“normal günlere benzemiyor” (iForest).\n\n"
                        "BOCPD 4.37 puan ekliyor — tek günlük modele görünmezdi.",
             "size": 9, "color": INK, "line": 1.2}])

card(s, 0.55, 4.34, 7.55, 1.10)
card_title(s, 0.55, 4.44, 7.1, "NEDEN TAM 100 DEĞİL?", size=9.5)
text_block(s, 0.78, 4.70, 7.1, 0.66,
           [{"content": "Skor ağırlıklı bir ortalamadır. On bir sinyalin hepsi 1 olsaydı 100 olurdu. "
                        "Gerçekleşen değer, oynaklık ve likidite gibi zayıf terimlerin ortalamayı "
                        "aşağı çekmesinden geliyor.",
             "size": 9, "color": INK, "line": 1.15}])
text_block(s, 0.55, 5.56, 7.6, 0.26,
           [{"content": "Not: a ve w değerleri iki ondalığa yuvarlanmıştır; toplam gerçek çıktıdan alınmıştır.",
             "size": 8.5, "color": MUTED}])
footer(s, 17)


# =================================================================== 18 ARAYÜZ
s = new_slide()
header(s, "Aynı matematik, ekranda — demo burada başlıyor",
       "Katkı şelalesi ve günlük analiz: her puanın hangi sinyalden geldiği, grafikle aynı eksende okunur.",
       18, accent=TEAL)

# Gorseller 3200x2000 (1.6 oran). Genislik, kartin icine aciklama satiri da
# sigacak sekilde secilir: onceki 5.70 inc'te resim + aciklama kartin alt
# kenarini 0.08 inc asiyor ve alttaki paragrafin uzerine biniyordu (PDF'te
# aciklama yazisi kesiliyordu).
IMG_W = 5.60
IMG_H = IMG_W / 1.6
CAP_H = 0.26                      # aciklama satiri icin ayrilan yukseklik
CARD_H = IMG_H + CAP_H + 0.34     # ust dolgu + resim + aciklama + alt dolgu

card(s, 0.55, 1.62, 6.00, CARD_H)
s.shapes.add_picture(str(ASSETS / "03-waterfall.png"),
                     Inches(0.55 + (6.00 - IMG_W) / 2), Inches(1.78), width=Inches(IMG_W))
text_block(s, 0.70, 1.78 + IMG_H + 0.06, 5.70, CAP_H,
           [{"content": "Sinyal katkı şelalesi — hangi sinyal kaç puan ekledi", "size": 9, "color": MUTED}])

card(s, 6.78, 1.62, 6.00, CARD_H)
s.shapes.add_picture(str(ASSETS / "02-analysis.png"),
                     Inches(6.78 + (6.00 - IMG_W) / 2), Inches(1.78), width=Inches(IMG_W))
text_block(s, 6.93, 1.78 + IMG_H + 0.06, 5.70, CAP_H,
           [{"content": "Hisse analizi — mum, hacim ve şüphe serisi senkron", "size": 9, "color": MUTED}])

# NOT: Buraya bir alt paragraf daha konuyordu ("Arayüz yeni bir model değil...").
# Resim + aciklama karti 4.10 inc yer kapladigi icin alttaki formül kartlariyla
# cakisiyordu; ayrica ayni mesaji slaytin alt basligi zaten veriyor.
# Kaldirildi: slayt nefes aliyor, formül kartlari 5.90'da rahat duruyor.

mapping = [
    ("Şelale çubuğu", "φⱼ = 100·wⱼaⱼ / Σwⱼ"),
    ("Şüphe serisi", "Sₜ = Σⱼ φⱼ,ₜ"),
    ("“Endekse göre fazla”", "AR = R − (α + βRₘ)"),
    ("Yeni: kuyruk/desen", "a_evt · a_bocpd"),
]
xx = 0.55
for head, f in mapping:
    card(s, xx, 5.90, 2.90, 0.80)
    text_block(s, xx + 0.16, 5.98, 2.6, 0.24, [{"content": head, "size": 8.5, "color": MUTED}])
    text_block(s, xx + 0.16, 6.24, 2.6, 0.34, [{"content": f, "size": 11, "bold": True, "color": INK}])
    xx += 3.13
footer(s, 18)


# =================================================================== 19 SONUÇLAR
s = new_slide()
header(s, "Değerlendirme: metrikler de matematiktir",
       "Sentetik senaryolarda ayrım gücü; etiketli gerçek vaka olmadığı için mutlak başarı iddiası yok.",
       19, accent=BLUE)


def ci(kind, m):
    lo, hi = AUC[kind]["ci"][m]
    return f"{AUC[kind]['auc_pooled'][m]:.3f} [{lo:.3f}, {hi:.3f}]"


rows = [
    ["pump (belirgin hacim)", ci("pump", "baseline"), ci("pump", "mars_weighted"), ci("pump", "mars_ds")],
    ["news_legit (meşru)", ci("news_legit", "baseline"), ci("news_legit", "mars_weighted"), ci("news_legit", "mars_ds")],
    ["!subtle (sığ tahta)", "!" + ci("subtle", "baseline"), "!" + ci("subtle", "mars_weighted"), ci("subtle", "mars_ds")],
]
table(s, 0.55, 1.62, 8.00, ["Senaryo", "Baseline", "MARS ağırlıklı", "MARS D–S"], rows,
      row_h=0.40, header_h=0.38, fs=9, hfs=8.5, widths=[2.5, 2.1, 2.4, 2.1])
text_block(s, 0.55, 3.26, 7.95, 0.26,
           [{"content": "ROC-AUC ve %95 bootstrap güven aralığı · 10 seed · tabakalı percentile, B=1000",
             "size": 8.3, "color": MUTED}])

card(s, 0.55, 3.52, 8.00, 1.12, accent=BLUE)
card_title(s, 0.55, 3.62, 7.5, "NEDEN GÜVEN ARALIĞI ŞART?")
text_block(s, 0.78, 3.86, 7.6, 0.72,
           [{"content": "8 pozitif günle hesaplanan bir AUC nokta tahmini kırılgandır. Tabakalı bootstrap, "
                        "pozitif ve negatif sınıfları ayrı örnekleyerek küçük sınıfta boş örnek riskini "
                        "yok eder. Kritik bulgu: subtle senaryosunda iki aralık örtüşmüyor.",
             "size": 9, "color": INK, "line": 1.14}])

text_block(s, 0.55, 4.74, 8.00, 0.22,
           [{"content": "ABLATION — SİNYAL ÇIKARILDIĞINDA ORTALAMA SKOR DEĞİŞİMİ (PUMP)",
             "size": 8.3, "bold": True, "color": MUTED}])
abl = [("Hacim", 4.40, BLUE), ("MCD", 3.51, TEAL), ("ML", 3.18, PURPLE),
       ("Endeksten kopma", 2.57, BLUE2)]
yy = 4.98
for name, val, col in abl:
    text_block(s, 0.55, yy, 1.60, 0.18, [{"content": name, "size": 8.3, "color": INK}])
    bar(s, 2.20, yy + 0.03, 2.10, 0.10, val / 4.5, fill=col)
    text_block(s, 4.36, yy - 0.03, 0.60, 0.18, [{"content": f"{val:.2f}", "size": 8.3, "color": INK}])
    yy += 0.158

card(s, 8.78, 1.62, 4.00, 4.05, accent=TEAL)
card_title(s, 8.78, 1.78, 3.5, "BULGUNUN OKUNMASI", color=TEAL)
text_block(s, 9.00, 2.08, 3.55, 3.45,
           [{"content": "1. Belirgin hacim sıçramasında tek eşik yeterli (1.000). Bu bir başarı değil, beklenti.\n\n"
                        "2. Asıl fark ince senaryoda: 0.875 → 0.977, aralıklar örtüşmüyor.\n\n"
                        "3. Ablation sıralaması tasarımı doğruluyor.\n\n"
                        "4. AUC yalnızca sentetik ayrımı ölçer; P(manipülasyon | skor) değildir.",
             "size": 9, "color": INK, "line": 1.15}])
callout(s, 5.86, "Sayılar iddiayı sınırlar: “sentetikte ayrışıyor” diyebiliriz; “gerçekte yakalıyor” diyemeyiz.",
        size=10.5, h=0.42)
footer(s, 19)


# =================================================================== 20 HEDEF ANALİZİ
s = new_slide()
header(s, "Hedef analizi: 8 vaadin ölçülmüş karşılığı",
       "Her satır bir ölçüt ve bir doğrulama komutu içerir. Yüzdeler ölçütten hesaplandı, elle yazılmadı.",
       20, accent=AMBER)

rows = [
    ["Gerçek etiketli vaka", "En az 50 gün", "%40", "Kısmi"],
    ["Ağırlık kalibrasyonu", "Kısıt koruyan betik", "%100", "Tam"],
    ["EVT + BOCPD füzyonda", "Ağırlık > 0", "%100", "Tam"],
    ["BERT birincil duygu", "Uçtan uca akış", "%50", "Kısmi"],
    ["Bootstrap güven aralığı", "Tüm senaryolar", "%100", "Tam"],
    ["Test paketi genişletme", "Sınır durumları", "%100", "Tam"],
    ["Tek komutla demo", "API + derleme", "%100", "Tam"],
    ["Doküman ve rapor", "Güncel sonuçlar", "%100", "Tam"],
]
table(s, 0.55, 1.58, 7.90, ["Hedef", "Ölçüt", "Gerçek.", "Durum"], rows,
      row_h=0.315, header_h=0.32, fs=9.2, hfs=8.8, widths=[3.0, 2.6, 1.3, 1.1])

card(s, 0.55, 4.46, 7.90, 1.24, accent=AMBER)
card_title(s, 0.55, 4.56, 7.4, "AĞIRLIKLI GERÇEKLEŞME")
text_block(s, 0.80, 4.82, 2.30, 0.60,
           [{"content": "%86", "size": 28, "bold": True, "color": AMBER}])
text_block(s, 3.20, 4.86, 5.0, 0.78,
           [{"content": "(0.40 + 1 + 1 + 0.50 + 1 + 1 + 1 + 1) / 8 = 0.8625\n"
                        "8 hedefin 6'sı tam, 2'si kısmi. Kısmi olanların ikisi de belgelenmiş kısıt.",
             "size": 9, "color": INK, "line": 1.2}])

card(s, 8.68, 1.62, 4.10, 2.20, accent=RED)
card_title(s, 8.68, 1.74, 3.6, "NEDEN %100 DEĞİL?", color=RED)
text_block(s, 8.90, 2.02, 3.65, 1.70,
           [{"content": "Veri kısıtı: SPK kararlarından gün bazlı etiket çıkarmak hukuki inceleme "
                        "ve manuel eşleştirme ister; ayrıca döngüsel doğrulama riski taşır.",
             "size": 9, "color": INK, "line": 1.16}])
text_block(s, 8.90, 2.90, 3.65, 0.80,
           [{"content": "Donanım kısıtı: BERT + torch ≈ 2.5 GB; ortamda kurulu değil. Kod yolu hazır.",
             "size": 9, "color": INK, "line": 1.16}])

card(s, 8.68, 4.00, 4.10, 1.92, accent=TEAL)
card_title(s, 8.68, 4.12, 3.6, "ÖZ ELEŞTİRİ — EN ÖNEMLİSİ", color=TEAL)
text_block(s, 8.90, 4.40, 3.65, 1.45,
           [{"content": "Kalibrasyon köşe çözüme çöktü. Bu bir yerel minimum değil: problem dışbükey, "
                        "çözüm global. Sorun amaç fonksiyonunun yanlış seçilmesi.\n\n"
                        "Bunu saptayıp κ ile düzeltmek ve “öneri” olarak işaretlemek, "
                        "“optimizasyon yaptım” demekten daha değerli.",
             "size": 8.8, "color": INK, "line": 1.14}])
callout(s, 6.16, "Hedef analizinin ölçütü tek: her iddia, tekrar üretilebilir bir ölçümle gelir.",
        size=11, h=0.56, fill=AMBER)
footer(s, 20)


# =================================================================== 21 SINIRLAR + KAPANIŞ
s = new_slide()
header(s, "Sınırlar ve sonraki adımlar",
       "Her varsayımın bir bedeli var. Bu tablo, sonucu savunmanın ön koşulu.",
       21, accent=BLUE)

card(s, 0.55, 1.58, 6.00, 2.30, accent=BLUE)
card_title(s, 0.55, 1.70, 5.5, "MATEMATİK NEYİ GARANTİ EDER")
text_block(s, 0.78, 2.00, 5.6, 1.80,
           [{"content": "✓  Determinizm: aynı girdi + sabit seed → aynı skor.\n"
                        "✓  Tam ayrıştırma: Sₜ = Σⱼ φⱼ,ₜ; kalan terim yok.\n"
                        "✓  Ölçek birliği: her aⱼ ∈ [0,1], yüksek = daha anormal.\n"
                        "✓  Eksik veriye dayanıklılık: Σwⱼ yalnızca mevcut sinyaller üzerinden.\n"
                        "✓  Tekrar üretilebilirlik: aynı komut, aynı tablo.",
             "size": 9.5, "color": INK, "line": 1.26}])

card(s, 6.78, 1.58, 6.00, 1.10, accent=AMBER)
card_title(s, 6.78, 1.70, 5.5, "VARSAYIM 1 · DOĞRUSAL PİYASA İLİŞKİSİ", color=AMBER, size=9.3)
text_block(s, 7.00, 1.94, 5.6, 0.62,
           [{"content": "Kırılırsa: β rejim değişiminde gecikir, AR şişer. BOCPD bu sinyali kısmen yakalar.",
             "size": 8.8, "color": INK, "line": 1.14}])

card(s, 6.78, 2.78, 6.00, 1.10, accent=AMBER)
card_title(s, 6.78, 2.90, 5.5, "VARSAYIM 2 · DURAĞAN KOVARYANS", color=AMBER, size=9.3)
text_block(s, 7.00, 3.14, 5.6, 0.62,
           [{"content": "Kırılırsa: kriz günlerinde d² yanlış büyür. Kayan pencere bunu sınırlar.",
             "size": 8.8, "color": INK, "line": 1.14}])

card(s, 6.78, 3.98, 6.00, 1.24, accent=RED)
card_title(s, 6.78, 4.10, 5.5, "VARSAYIM 3 · ETİKET VE KAPSAM", color=RED, size=9.3)
text_block(s, 7.00, 4.36, 5.6, 0.80,
           [{"content": "Etiketli gerçek vaka yok → AUC sentetiktir. Günlük frekans → emir defteri ve "
                        "mikro yapı kapsam dışı. Skor ≠ kanıt.",
             "size": 8.8, "color": INK, "line": 1.14}])

text_block(s, 0.55, 4.02, 6.00, 0.26,
           [{"content": "BUNU DOĞRULAYAN TESTLER", "size": 8.8, "bold": True, "color": MUTED}])
text_block(s, 0.55, 4.28, 6.00, 1.20,
           [{"content": "89 test: MAD z ve sıfır-MAD yedeği, MCD sırası, AR/CAR el hesabı, tahta ankrajları, "
                        "füzyon kısıtı (Σw), eksik-sinyal yeniden dağıtımı, haber çarpanı sınırları, "
                        "katkı toplamı = skor, EVT eşik/nedensellik, BOCPD rejim, bootstrap GA, kalibrasyon kısıtı.",
             "size": 8.8, "color": INK, "line": 1.15}])
code_strip(s, 5.62, 0.55, 6.00,
           "tests/ → 89 test · her formül için en az bir sınır durumu")

text_block(s, 6.78, 5.46, 6.00, 0.26,
           [{"content": "SIRADAKİ ADIMLAR", "size": 8.8, "bold": True, "color": MUTED}])
text_block(s, 6.78, 5.72, 6.00, 1.00,
           [{"content": "1. AUC'yi doğrudan en büyükleyen türevsiz optimizasyon (veya yumuşatılmış vekil).\n"
                        "2. Doğrulanmış gerçek vaka etiketleriyle kalibrasyon ve eşik seçimi.\n"
                        "3. Emir defteri tabanlı mikro yapı özellikleri.",
             "size": 8.8, "color": INK, "line": 1.18}])
self_eval = "callout"
callout(s, 6.52, "Dürüst çerçeve: sistem “şüpheliyi öne çıkarır”, “suçluyu ilan etmez”. İnsan kararı yerinde kalır.",
        size=11, h=0.44, fill=AMBER)
footer(s, 21)


# =================================================================== 22 KAPANIŞ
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
    ("On bir sinyal", "MAD · MCD · iForest · market model · Amihud · CLV · desen · EVT · BOCPD · ML · Bayes"),
    ("Tek skor", "S = 100 · Σwⱼaⱼ / Σwⱼ, kısıtlı ve gün-bazlı normalize"),
    ("Tam açıklama", "S = Σφⱼ; şelale, arayüz ve LLM aynı terimleri kullanır"),
]
yy = 4.62
for head, rest in items:
    rect(s, 0.55, yy, 0.07, 0.62, fill=BLUE)
    text_block(s, 0.78, yy - 0.02, 7.9, 0.28, [{"content": head, "size": 11.5, "bold": True, "color": INK}])
    text_block(s, 0.78, yy + 0.24, 7.9, 0.36, [{"content": rest, "size": 9.2, "color": MUTED}])
    yy += 0.72

card(s, 9.30, 1.30, 3.45, 2.45)
text_block(s, 9.55, 1.50, 3.0, 0.30, [{"content": "SON TESLİM", "size": 9.5, "bold": True, "color": MUTED}])
text_block(s, 9.55, 1.85, 3.0, 0.55, [{"content": "%86", "size": 30, "bold": True, "color": BLUE}])
text_block(s, 9.55, 2.45, 3.0, 0.55, [{"content": "hedef gerçekleşme", "size": 12, "color": INK}])
rect(s, 9.55, 2.92, 2.95, 0.012, fill=LINE)
text_block(s, 9.55, 3.05, 3.0, 0.60,
           [{"content": "14 Aralık 2026\nİstanbul Gedik Üniversitesi", "size": 9.5, "color": MUTED, "line": 1.2}])

text_block(s, 9.30, 4.02, 3.45, 1.6,
           [{"content": "Sorular için:\nMARS ekibi", "size": 11, "bold": True, "color": INK, "line": 1.2},
            {"content": "Tamer Yılmaz · Ali Talip Semiz\nMehmet Efe Aytaş · Kerem Taha Yurtlu",
             "size": 9, "color": MUTED, "line": 1.3, "before": 8}])
pill(s, 9.30, 6.10, 3.45, 0.40, "Anomali skoru ≠ manipülasyon kanıtı", AMBER_L, color=AMBER, size=9)
pill(s, 9.30, 6.56, 3.45, 0.34, "Makale · Video · Kaynak kod teslim edildi", ROW, color=MUTED, size=8.5)
footer(s, 22)


# =================================================================== KONUŞMACI NOTLARI
NOTES = [
    # 1 kapak — 0:00–0:30
    "0:00–0:30 · Açılış. 'Ara sunumda üç eksik bıraktık: EVT/BOCPD füzyonda değildi, kalibrasyon "
    "bağlı değildi, güven aralığı yoktu. Bugün üçünü de kapattık.' Sunum 15 dk, demo 5 dk.",
    # 2 değişim — 0:30–1:45
    "0:30–1:45 · Üç kutuyu sırayla anlat. Vurgu: 'hedef gerçekleşme %60'tan %86'ya çıktı' — ama "
    "yüzdeyi uydurmadık, hedef analizi belgesinde kalem kalem hesaplandı.",
    # 3 problem — 1:45–2:45
    "1:45–2:45 · Eşik matematiği. '14.8 kat' rakamını söyle, sonra '28.800 gözlemde 39 değil 576 alarm' "
    "de. Bu, yanlış pozitifin operasyonel maliyetidir. Soru sor: 'analist kaç vakayı inceleyebilir?'",
    # 4 mimari — 2:45–3:30
    "2:45–3:30 · Şekle dokunmadan geç: beş aşama, tek yönlü akış. 'Hiçbir aşama kara kutu değil' cümlesini kur.",
    # 5 harita — 3:30–4:15
    "3:30–4:15 · Dört aile. 'C ailesi ara sunumda 3 sinyaldi, şimdi 5' — EVT ve BOCPD burada. "
    "Ortak sözleşmeyi vurgula: 0–1 ve yüksek = anormal.",
    # 6 MAD — 4:15–5:15
    "4:15–5:15 · MAD. 1.4826'nın neden keyfî olmadığını söyle. Sayısal örneği hızlı geç: 3.92 → 6.16 → 0.959 → 13.77.",
    # 7 MCD — 5:15–6:15
    "5:15–6:15 · MCD. 'Eşik ki-kare dağılımından geliyor, 3 sigma gibi keyfî bir sabit yok' — bu cümleyi kur. "
    "Alt sağdaki kalibrasyon uyarısına işaret et: 'buna geri döneceğiz'.",
    # 8 market model — 6:15–7:15
    "6:15–7:15 · Market model. β = 0.19, endeks −%2.39, beklenen −%2.35, gerçekleşen +%9.48 → AR +%11.83. "
    "Sonra ML'in aynı sinyale en büyük katsayıyı verdiğini söyle: yöntem tutarlılığı.",
    # 9 iForest + likidite — 7:15–8:05
    "7:15–8:05 · iForest ve likidite. BIMAS 53.8 → 41.7 doğrulaması önemli: 'likidite bağlamı skoru "
    "cezalandırmıyor, anlamı düzeltiyor'.",
    # 10 EVT — 8:05–8:55
    "8:05–8:55 · EVT. En kritik cümle: 'eşik altındaki günlerde sinyal tam sıfır — kuyruk dışı güne yapay "
    "şüphe eklemiyoruz'. Bu, sinyalin dürüstlük sözleşmesi.",
    # 11 BOCPD — 8:55–9:45
    "8:55–9:45 · BOCPD. 'Tek günlük sıçrama olay, rejim değişimi yapı'. Sonra gerçek veri: 27 Kasım'da "
    "4.37 puan, şelalede ilk beşe girdi. 'Tek günlük model bunu görmezdi'.",
    # 12 füzyon — 9:45–10:30
    "9:45–10:30 · Füzyon. Kısıtı söyle (Σw=1, w≥0), gün-bazlı normalizasyonu söyle. Sonra 'ama bedeli var' "
    "deyip sonraki slayda köprü kur.",
    # 13 kalibrasyon — 10:30–11:30
    "10:30–11:30 · EN ÖNEMLİ SLAYT. SLSQP neden: KKT doğrudan, aktif küme. Sonra ölçülen başarısızlık: "
    "7/11 ağırlık sıfır. 'Bu yerel minimum değil, global — sorun amaç fonksiyonu.' κ çözümü ve 'active:false'.",
    # 14 haber — 11:30–12:10
    "11:30–12:10 · Haber. 71.6 × 0.816 = 58.4 örneği. 'Söylenti nötr kalır' cümlesi önemli. "
    "BERT kısıtını burada bir cümleyle geç, detayı 20. slaytta.",
    # 15 ML — 12:10–12:50
    "12:10–12:50 · ML. Holdout 0.9927. En büyük katsayı endeks ayrışması (+1.61). Sonra negatif katsayıları "
    "açıkla: 'dekorrelasyon, puan yönü değil'.",
    # 16 açıklanabilirlik — 12:50–13:25
    "12:50–13:25 · Açıklanabilirlik. 'S = Σφ tam özdeşlik, yaklaşım yok'. Şelalede ilk beş terimi göster.",
    # 17 uçtan uca — 13:25–14:00
    "13:25–14:00 · Uçtan uca. Katkıların toplamı = skor. 'Neden 100 değil' sorusunu kendin sor ve yanıtla: "
    "ağırlıklı ortalama.",
    # 18 arayüz — 14:00–14:30
    "14:00–14:30 · Arayüz. 'Aynı φ terimleri' de. Sonra DEMO'ya geç: 5 dakika.",
    # 19 sonuçlar — DEMO SONRASI 0:00–1:30
    "DEMO SONRASI · Sonuçlar. Güven aralığı slaytı: 'subtle'da iki aralık örtüşmüyor' — bu cümle ana bulgu. "
    "Ablation'ı hızlı geç.",
    # 20 hedef — 1:30–2:40
    "Hedef analizi. %86'yı göster, sonra iki kısmi kalemi nedenleriyle açıkla. Öz eleştiri kutusunu "
    "yüksek sesle oku — bu, sunumun en güçlü anı.",
    # 21 sınırlar — 2:40–3:30
    "Sınırlar. Üç varsayımı sırayla söyle, her birinin kırılma sonucunu söyle. 'Skor ≠ kanıt' cümlesini kur.",
    # 22 kapanış — 3:30–4:00
    "Kapanış. 'On bir sinyal, tek skor, tam açıklama.' Teşekkür. Sorular.",
]
for sl, note in zip(prs.slides, NOTES):
    tf = sl.notes_slide.notes_text_frame
    tf.text = note

prs.save(OUT)
print(f"kaydedildi: {OUT} ({len(prs.slides)} slayt)")
