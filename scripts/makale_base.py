#!/usr/bin/env python
# SPDX-License-Identifier": "AGPL-3.0-only
"""MARS arastirma makalesini (.docx) uretir.

Bicim kurallari (odev sartnamesi) birebir uygulanir:
  * Ozet: tek paragraf, <=250 kelime, kisaltma tanimli, atifsiz, sekil/tablo yok
  * En fazla 5 anahtar kelime
  * Bolum basliklari: sola hizali, kalin, ilk harf buyuk, 1'den ardisik
  * Alt bolumler 1.1, 1.2 ...
  * Tablo basligi tablonun USTUNDE, sola hizali; semboller aciklanir
  * Denklemler OMML (Word'de duzenlenebilir, MathType uyumlu), sagda (1), (2) ...
  * Kaynakca: numarasiz, sola hizali, ilk harf buyuk
  * Metin ici atif [1] / [2,3]; metin <-> liste cift yonlu tutarlilik betikle denetlenir

Kullanim:
    PYTHONPATH=src .venv/bin/python scripts/build_makale.py
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs" / "figures"
OUT_DIR = ROOT / "docs" / "makale"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT = OUT_DIR / "MARS_Makale.docx"

BODY_FONT = "Times New Roman"
INK = RGBColor(0, 0, 0)
EQ_COUNTER = {"n": 0}


# ================================================================ OMML
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"

_STRUCT_KINDS = {"sub", "sup", "subsup", "frac", "sqrt", "paren", "nary", "bar", "acc"}


def _m(tag: str):
    return OxmlElement(f"m:{tag}")


def _mr(text: str):
    """Matematiksel metin (m:r)."""
    r = _m("r")
    t = _m("t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    r.append(t)
    return r


def _content(parts) -> list:
    """OMML icerik listesi uretir (m:r ve yapilar; m:e ile SARMAZ).

    OMML semasinda `m:num`, `m:den`, `m:sub`, `m:sup` ve `m:e` birer *arguman*
    kabidir ve iceriklerini dogrudan (m:r / yapi olarak) alirlar. Icerigi fazladan
    `m:e` ile sarmak gecersiz XML uretir; Word dosyayi acar ama icerigi bos
    gosterir. Bu fonksiyon sarmalama yapmaz; sarmayi yalnizca gercekten gerekli
    yerlerde `_e()` yapar.
    """
    out = []
    for p in parts:
        if isinstance(p, str):
            out.append(_mr(p))
        elif isinstance(p, (list, tuple)) and not (isinstance(p, tuple) and p and isinstance(p[0], str) and p[0] in _STRUCT_KINDS):
            out.extend(_content(p))
        else:
            out.append(_structure(p))
    return out


def _e(parts):
    """`m:e` arguman kabi (taban / govde).

    Icerik dogrudan eklenir. DIKKAT: `("sup", ("paren", [...]), "T")` gibi tek
    elemanli ic ice yapilarda ic arguman bir tuple'dir; bunu listeye cevirirken
    `_content` cagirmak gerekir — aksi halde tuple, yapi olarak degil eleman
    listesi olarak yorumlanir ve "paren" duz metin olarak basilir.
    """
    e = _m("e")
    if isinstance(parts, str):
        e.append(_mr(parts))
    elif isinstance(parts, tuple) and parts and parts[0] in _STRUCT_KINDS:
        e.append(_structure(parts))
    else:
        for c in _content(parts):
            e.append(c)
    return e


def _arg(tag: str, parts):
    """`m:num`, `m:den`, `m:sub`, `m:sup` gibi arguman kaplari."""
    el = _m(tag)
    if isinstance(parts, str):
        el.append(_mr(parts))
    elif isinstance(parts, tuple) and parts and parts[0] in _STRUCT_KINDS:
        el.append(_structure(parts))
    else:
        for c in _content(parts):
            el.append(c)
    return el


def _structure(p):
    """Tek bir yapiyi (kesir, alt/ust simge, kok, parantez, toplam, aksan) kurar."""
    kind = p[0]
    if kind == "sub":
        el = _m("sSub")
        el.append(_e(p[1]))
        el.append(_arg("sub", p[2]))
        return el
    if kind == "sup":
        el = _m("sSup")
        el.append(_e(p[1]))
        el.append(_arg("sup", p[2]))
        return el
    if kind == "subsup":
        el = _m("sSubSup")
        el.append(_e(p[1]))
        el.append(_arg("sub", p[2]))
        el.append(_arg("sup", p[3]))
        return el
    if kind == "frac":
        el = _m("f")
        el.append(_arg("num", p[1]))
        el.append(_arg("den", p[2]))
        return el
    if kind == "sqrt":
        el = _m("rad")
        pr = _m("radPr")
        hide = _m("degHide")
        hide.set(qn("m:val"), "1")
        pr.append(hide)
        el.append(pr)
        el.append(_m("deg"))
        el.append(_e(p[1]))
        return el
    if kind == "paren":
        el = _m("d")
        pr = _m("dPr")
        beg = _m("begChr")
        beg.set(qn("m:val"), "(")
        end = _m("endChr")
        end.set(qn("m:val"), ")")
        pr.append(beg)
        pr.append(end)
        el.append(pr)
        el.append(_e(p[1]))
        return el
    if kind == "nary":
        el = _m("nary")
        pr = _m("naryPr")
        ch = _m("chr")
        ch.set(qn("m:val"), p[1])
        pr.append(ch)
        lim = _m("limLoc")
        lim.set(qn("m:val"), "undOvr")
        pr.append(lim)
        el.append(pr)
        el.append(_arg("sub", p[2]))
        el.append(_arg("sup", p[3]))
        el.append(_e(p[4]))
        return el
    if kind == "bar":
        el = _m("bar")
        pr = _m("barPr")
        pos = _m("pos")
        pos.set(qn("m:val"), "top")
        pr.append(pos)
        el.append(pr)
        el.append(_e(p[1]))
        return el
    if kind == "acc":
        el = _m("acc")
        pr = _m("accPr")
        ch = _m("chr")
        ch.set(qn("m:val"), p[1])
        pr.append(ch)
        el.append(pr)
        el.append(_e(p[2]))
        return el
    raise ValueError(f"Bilinmeyen matematik yapisi: {kind}")


def add_equation(doc, parts, *, numbered: bool = True, align_center: bool = True):
    """Numarali denklemi OMML olarak ekler (sagda (n))."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

    omath = _m("oMath")
    for child in _content(parts):
        omath.append(child)
    p._p.append(omath)

    if numbered:
        EQ_COUNTER["n"] += 1
        n = EQ_COUNTER["n"]
        # Sagda numara: tab stop ile
        run = p.add_run("\t(" + str(n) + ")")
        run.font.name = BODY_FONT
        run.font.size = Pt(11)
        from docx.enum.text import WD_TAB_ALIGNMENT
        p.paragraph_format.tab_stops.add_tab_stop(Cm(16.0), WD_TAB_ALIGNMENT.RIGHT)
    return p


# ================================================================ stil
def setup(doc: Document) -> None:
    st = doc.styles["Normal"]
    st.font.name = BODY_FONT
    st.font.size = Pt(11)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    pf = st.paragraph_format
    pf.line_spacing = 1.15
    pf.space_after = Pt(6)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for sec in doc.sections:
        sec.top_margin = Cm(2.5)
        sec.bottom_margin = Cm(2.5)
        sec.left_margin = Cm(2.5)
        sec.right_margin = Cm(2.5)


def h1(doc, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(13)
    r.font.name = BODY_FONT
    r.font.color.rgb = INK
    p.paragraph_format.keep_with_next = True


def h2(doc, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(11.5)
    r.font.name = BODY_FONT
    r.font.color.rgb = INK
    p.paragraph_format.keep_with_next = True


def body(doc, text: str, *, indent: bool = True, italic: bool = False):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.8)
    r = p.add_run(text)
    r.font.name = BODY_FONT
    r.font.size = Pt(11)
    r.italic = italic
    return p


def caption_table(doc, text: str) -> None:
    """Tablo basligi: tablonun USTUNDE, sola hizali, kalin."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(9.5)
    r.font.name = BODY_FONT


def caption_figure(doc, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(9.5)
    r.font.name = BODY_FONT


def add_table(doc, header: list[str], rows: list[list[str]], widths: list[float] | None = None,
              font_size: float = 9.0) -> None:
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(header):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(font_size)
        r.font.name = BODY_FONT
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "EEF2F8")
        hdr[i]._tc.get_or_add_tcPr().append(shd)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(val))
            r.font.size = Pt(font_size)
            r.font.name = BODY_FONT
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_figure(doc, name: str, width_cm: float = 14.5) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(FIG / f"{name}.png"), width=Cm(width_cm))


def note(doc, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run(text)
    r.font.size = Pt(8.5)
    r.font.name = BODY_FONT
    r.italic = True
