"""PowerPoint-Erstellung – hochwertige Designs, Arial überall."""
from __future__ import annotations

import io
import os
import re
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

# Pfad zu Assets – robust für Streamlit Cloud
def _find_assets_dir() -> str:
    """Findet das assets-Verzeichnis mit mehreren Fallback-Pfaden."""
    candidates = []
    try:
        # Relativ zur aktuellen Datei
        candidates.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets"))
    except Exception:
        pass
    # Häufige Streamlit Cloud Pfade
    candidates += [
        "/mount/src/ppp-editor/assets",
        "/mount/src/ppeditor/assets",
        "/mount/src/pptx-editor/assets",
        os.path.join(os.getcwd(), "assets"),
    ]
    for p in candidates:
        if os.path.isdir(p):
            return p
    return os.path.join(os.getcwd(), "assets")

ASSETS_DIR  = _find_assets_dir()
LOGO_PATH   = os.path.join(ASSETS_DIR, "schoen_klinik_logo.jpg")
EMBLEM_PATH = os.path.join(ASSETS_DIR, "schoen_klinik_emblem.png")


# ════════════════════════════════════════════════════════════════
# EMOJI-BEREINIGUNG
# ════════════════════════════════════════════════════════════════
_EMOJI_RE = re.compile(
    "[\U00010000-\U0010FFFF"   # Supplementary planes (Emojis, etc.)
    "\U0001F300-\U0001F9FF"    # Misc symbols & pictographs
    "\U00002702-\U000027B0"    # Dingbats
    "\U000024C2-\U0001F251"
    "\u200d\ufe0f\u20e3"       # ZWJ, variation selector, combining enclosing
    "]+",
    flags=re.UNICODE
)

def _clean(text: str) -> str:
    """Entfernt Emojis und bereinigt überschüssige Leerzeichen."""
    if not text:
        return ""
    t = _EMOJI_RE.sub("", str(text))
    t = re.sub(r'[ \t]+', ' ', t)
    return t.strip()


# ════════════════════════════════════════════════════════════════
# THEMES
# ════════════════════════════════════════════════════════════════
THEMES = {
    "Schön Klinik": {
        # Exakte Farben aus Corporate Design (Theme-XML analysiert)
        "bg_title":   "18365E",   # Dunkelblau accent2
        "bg_content": "FFFFFF",
        "bg_section": "18365E",
        "accent":     "00AFD4",   # Cyan dk2
        "accent2":    "EE7F00",   # Orange accent1 ← der charakteristische Streifen
        "accent3":    "FAD8B2",   # Helles Orange accent5 (Rechteck oben rechts)
        "title_text": "FFFFFF",
        "body_text":  "595959",   # Dunkelgrau
        "sec_text":   "FFFFFF",
        "caption":    "74869E",
        "font_h":     "Arial",
        "font_b":     "Arial",
        "has_logo":   True,       # Logo einbinden
    },
    "Klinik (Blau-Weiß)": {
        "bg_title":   "0A2D5A",
        "bg_content": "FFFFFF",
        "bg_section": "1A4A8A",
        "accent":     "2E7DD1",
        "accent2":    "5BA4E0",
        "accent3":    "DDEEFF",
        "title_text": "FFFFFF",
        "body_text":  "1A2B3C",
        "sec_text":   "FFFFFF",
        "caption":    "6B8CAE",
        "font_h":     "Arial",
        "font_b":     "Arial",
        "has_logo":   False,
    },
    "Wissenschaft (Dunkelblau-Gold)": {
        "bg_title":   "0D1B2A",
        "bg_content": "F7F9FC",
        "bg_section": "162A40",
        "accent":     "C8952A",
        "accent2":    "E8B84B",
        "accent3":    "FFF3D0",
        "title_text": "FFFFFF",
        "body_text":  "1A2535",
        "sec_text":   "FFFFFF",
        "caption":    "7A8FA6",
        "font_h":     "Arial",
        "font_b":     "Arial",
        "has_logo":   False,
    },
    "Modern (Dunkel-Teal)": {
        "bg_title":   "0F1923",
        "bg_content": "131F2B",
        "bg_section": "0F1923",
        "accent":     "00C2B2",
        "accent2":    "00E5D2",
        "accent3":    "003D38",
        "title_text": "FFFFFF",
        "body_text":  "D4E3F0",
        "sec_text":   "FFFFFF",
        "caption":    "7A9BB5",
        "font_h":     "Arial",
        "font_b":     "Arial",
        "has_logo":   False,
    },
    "Natur & Gesundheit (Grün)": {
        "bg_title":   "1B4332",
        "bg_content": "F8FFFE",
        "bg_section": "2D6A4F",
        "accent":     "40916C",
        "accent2":    "74C69D",
        "accent3":    "D8F3DC",
        "title_text": "FFFFFF",
        "body_text":  "1B3A2D",
        "sec_text":   "FFFFFF",
        "caption":    "52796F",
        "font_h":     "Arial",
        "font_b":     "Arial",
        "has_logo":   False,
    },
    "Corporate (Grau-Orange)": {
        "bg_title":   "1C1C1C",
        "bg_content": "FAFAFA",
        "bg_section": "2C2C2C",
        "accent":     "E85D04",
        "accent2":    "F48C06",
        "accent3":    "FFF0E0",
        "title_text": "FFFFFF",
        "body_text":  "2C2C2C",
        "sec_text":   "FFFFFF",
        "caption":    "888888",
        "font_h":     "Arial",
        "font_b":     "Arial",
        "has_logo":   False,
    },
    "Elegant (Bordeaux-Creme)": {
        "bg_title":   "5C0A20",
        "bg_content": "FDF8F0",
        "bg_section": "7A1030",
        "accent":     "9B2335",
        "accent2":    "D4A853",
        "accent3":    "F5ECD7",
        "title_text": "FDF8F0",
        "body_text":  "2C1810",
        "sec_text":   "FDF8F0",
        "caption":    "8B6355",
        "font_h":     "Arial",
        "font_b":     "Arial",
        "has_logo":   False,
    },
}


# ════════════════════════════════════════════════════════════════
# HILFSFUNKTIONEN
# ════════════════════════════════════════════════════════════════
def _rgb(h: str) -> RGBColor:
    h = h.lstrip("#")[:6]
    return RGBColor(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))


def _rect(slide, l, t, w, h, fill: str):
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    s = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE = 1
        Inches(l), Inches(t), Inches(w), Inches(h)
    )
    s.fill.solid()
    s.fill.fore_color.rgb = _rgb(fill)
    try:
        s.line.fill.background()
    except Exception:
        s.line.color.rgb = _rgb(fill)  # Fallback: gleiche Farbe wie Fill
    return s


def _tb(slide, text: str, l, t, w, h,
        size: int, bold=False, italic=False,
        color="1A2B3C", align=PP_ALIGN.LEFT, font="Arial"):
    text = _clean(text)
    if not text:
        return None
    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.italic = italic
    run.font.color.rgb = _rgb(color)
    run.font.name  = font
    return tb


def _add_logo(slide, t: dict):
    """Fügt das Schön Klinik Logo oben links ein (nur bei has_logo=True)."""
    if not t.get("has_logo"):
        return
    if not os.path.exists(LOGO_PATH):
        return
    try:
        slide.shapes.add_picture(
            LOGO_PATH,
            Inches(0.373), Inches(0.284),
            Inches(2.974), Inches(0.624)
        )
    except Exception:
        pass


def _add_logo_title(slide, t: dict):
    """Fügt das Schön Klinik Logo unten auf Titelfolien ein."""
    if not t.get("has_logo"):
        return
    if not os.path.exists(LOGO_PATH):
        return
    try:
        slide.shapes.add_picture(
            LOGO_PATH,
            Inches(0.339), Inches(5.990),
            Inches(4.789), Inches(1.005)
        )
    except Exception:
        pass


def _bullets(slide, items: list, l, t, w, h,
             size: int, body_color: str, accent: str, font="Arial"):
    if not items:
        return
    seen = set()
    clean = []
    for item in items:
        s = _clean(str(item)).lstrip("-•·▸►▶").strip()
        key = s.lower()[:50]
        if s and key not in seen:
            seen.add(key)
            clean.append(s)
    if not clean:
        return

    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(clean[:8]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_before = Pt(4)
        p.space_after  = Pt(3)
        r1 = p.add_run()
        r1.text = "▸  "
        r1.font.size  = Pt(size)
        r1.font.bold  = True
        r1.font.color.rgb = _rgb(accent)
        r1.font.name  = font
        r2 = p.add_run()
        r2.text = item
        r2.font.size  = Pt(size)
        r2.font.color.rgb = _rgb(body_color)
        r2.font.name  = font


def _header_bar(slide, title: str, t: dict):
    """Inhalts-Header mit Dunkelblau + Akzentlinie."""
    W = 13.33
    # Hintergrundbalken
    _rect(slide, 0, 0, W, 1.1, t["bg_title"])
    # Cyan-Linie unter Header
    _rect(slide, 0, 1.1, W, 0.07, t["accent"])
    # Linker Akzentstreifen
    _rect(slide, 0, 0, 0.12, 1.1, t["accent"])
    # Titel-Text
    title_x = 3.5 if t.get("has_logo") else 0.28
    title_w = 9.6 if t.get("has_logo") else 12.8
    _tb(slide, title, title_x, 0.1, title_w, 0.9,
        size=22, bold=True, color=t["title_text"], font=t["font_h"])
    # Logo oben links
    _add_logo(slide, t)


# ════════════════════════════════════════════════════════════════
# FOLIENTYPEN
# ════════════════════════════════════════════════════════════════

def _slide_title(slide, d: dict, t: dict):
    """Titelfolie – exaktes Schön Klinik Layout."""
    W, H = 13.33, 7.5

    # Hintergrund dunkelblau
    _rect(slide, 0, 0, W, H, t["bg_title"])

    # Charakteristisches Element oben rechts (helles Creme-Orange)
    # Position: (8.783", -0.009") Size: 3.707" x 0.638" → leicht abgeschnitten oben
    _rect(slide, 8.783, 0, 3.547, 0.63, t["accent3"])

    # Weißer Inhaltsbereich (Hauptfläche)
    _rect(slide, 0, 0.63, W, 5.36, "FFFFFF")

    # Orangener Streifen – CHARAKTERISTISCH für Schön Klinik
    # Oben an der Trennlinie Dunkelblau/Weiß
    _rect(slide, 0, 0.58, W, 0.1, t["accent2"])

    # Logo unten (4.789" x 1.005" bei 0.339", 5.990")
    _rect(slide, 0, 5.99, W, 1.51, t["bg_title"])  # dunkler Boden
    _add_logo_title(slide, t)

    # Haupttitel
    title = _clean(d.get("title", ""))
    _tb(slide, title, 0.38, 1.0, 11.5, 2.0,
        size=32, bold=True, color=t["bg_title"],
        align=PP_ALIGN.LEFT, font=t["font_h"])

    # Untertitel / Veranstaltung
    sub = _clean(d.get("content", ""))
    if sub:
        _tb(slide, sub, 0.38, 3.2, 11.5, 1.3,
            size=18, bold=False, color="595959",
            align=PP_ALIGN.LEFT, font=t["font_b"])

    # Autor / Datum
    author = _clean(d.get("author", ""))
    if author:
        _tb(slide, author, 0.38, 4.6, 8.0, 0.8,
            size=13, italic=False, color="595959",
            align=PP_ALIGN.LEFT, font=t["font_b"])

    # Rechts oben im creme-Feld: kleiner Text (z.B. Datum)
    _tb(slide, "Schön Klinik", 9.0, 0.08, 3.2, 0.45,
        size=10, bold=False, color=t["bg_title"],
        align=PP_ALIGN.LEFT, font=t["font_b"])


def _slide_section(slide, d: dict, t: dict):
    """Kapitelfolie – dunkelblau mit Cyan-Linie und orangem Akzent."""
    W, H = 13.33, 7.5
    _rect(slide, 0, 0, W, H, t["bg_section"])
    # Cyan-Streifen oben
    _rect(slide, 0, 0, W, 0.28, t["accent"])
    # Orangener Akzentstreifen
    _rect(slide, 0, 0.28, W, 0.09, t["accent2"])
    # Untere Linie
    _rect(slide, 0, H - 0.15, W, 0.15, t["accent"])

    title = _clean(d.get("title", ""))
    _tb(slide, title, 0.5, 1.5, 12.0, 3.0,
        size=30, bold=True, color=t["sec_text"],
        align=PP_ALIGN.LEFT, font=t["font_h"])

    sub = _clean(d.get("content", ""))
    if sub:
        _rect(slide, 0.5, 4.75, 4.5, 0.07, t["accent"])
        _tb(slide, sub, 0.5, 5.0, 12.0, 1.6,
            size=16, color=t["accent"],
            align=PP_ALIGN.LEFT, font=t["font_b"])

    # Logo auf Kapitelfolien (oben links, aber heller Hintergrund passt nicht – weglassen)
    # Stattdessen: kleiner Schön Klinik Schriftzug
    if t.get("has_logo"):
        _tb(slide, "Schön Klinik", 0.5, 6.85, 4.0, 0.4,
            size=9, color="AABBCC",
            align=PP_ALIGN.LEFT, font=t["font_b"])


def _slide_content(slide, d: dict, t: dict):
    W, H = 13.33, 7.5
    _rect(slide, 0, 0, W, H, t["bg_content"])
    _header_bar(slide, d.get("title", ""), t)

    body = _clean(d.get("content", ""))
    if body:
        if body.count("|") >= 2:
            items = [x.strip() for x in body.split("|") if x.strip()]
            _bullets(slide, items, 0.35, 1.28, 12.5, 5.9,
                     size=15, body_color=t["body_text"],
                     accent=t["accent"], font=t["font_b"])
        else:
            _tb(slide, body, 0.35, 1.28, 12.5, 5.9,
                size=15, color=t["body_text"], font=t["font_b"])

    _tb(slide, str(d.get("_slide_num", "")), 12.5, 7.1, 0.7, 0.3,
        size=9, color=t["caption"],
        align=PP_ALIGN.RIGHT, font=t["font_b"])


def _slide_bullet(slide, d: dict, t: dict):
    W, H = 13.33, 7.5
    _rect(slide, 0, 0, W, H, t["bg_content"])
    _header_bar(slide, d.get("title", ""), t)

    bullets = d.get("bullets", [])
    if not bullets:
        raw = _clean(d.get("content", ""))
        bullets = [ln.lstrip("-•·▸►").strip()
                   for ln in raw.replace("|", "\n").split("\n") if ln.strip()]
    bullets = [_clean(b) for b in bullets]

    _bullets(slide, bullets, 0.35, 1.28, 12.5, 5.9,
             size=15, body_color=t["body_text"],
             accent=t["accent"], font=t["font_b"])

    _tb(slide, str(d.get("_slide_num", "")), 12.5, 7.1, 0.7, 0.3,
        size=9, color=t["caption"],
        align=PP_ALIGN.RIGHT, font=t["font_b"])


def _slide_two_col(slide, d: dict, t: dict):
    W, H = 13.33, 7.5
    _rect(slide, 0, 0, W, H, t["bg_content"])
    _header_bar(slide, d.get("title", ""), t)

    # Trennlinie
    _rect(slide, 6.58, 1.25, 0.04, H - 1.55, t["accent"])

    def _col_content(text, l, col_w, accent_color):
        text = _clean(text)
        if not text:
            return
        if text.count("|") >= 1:
            items = [x.strip() for x in text.split("|") if x.strip()]
            _bullets(slide, items, l, 1.3, col_w, 5.8,
                     size=14, body_color=t["body_text"],
                     accent=accent_color, font=t["font_b"])
        else:
            # Überschriften-Erkennung: Zeilen die mit ** enden → fett
            lines = text.split("\n")
            if len(lines) > 1:
                items = [ln.strip() for ln in lines if ln.strip()]
                _bullets(slide, items, l, 1.3, col_w, 5.8,
                         size=14, body_color=t["body_text"],
                         accent=accent_color, font=t["font_b"])
            else:
                _tb(slide, text, l, 1.3, col_w, 5.8,
                    size=14, color=t["body_text"], font=t["font_b"])

    _col_content(d.get("content", ""), 0.35, 5.95, t["accent"])

    right = _clean(d.get("right", ""))
    if right:
        _col_content(right, 6.8, 6.2, t["accent2"])
    else:
        _rect(slide, 6.8, 1.5, 6.0, 5.3, t["accent3"] if "accent3" in t else "F0F4F8")
        _tb(slide, "[ Abbildung / Grafik ]", 7.0, 3.7, 5.6, 0.6,
            size=12, italic=True, color=t["caption"],
            align=PP_ALIGN.CENTER, font=t["font_b"])

    _tb(slide, str(d.get("_slide_num", "")), 12.5, 7.1, 0.7, 0.3,
        size=9, color=t["caption"],
        align=PP_ALIGN.RIGHT, font=t["font_b"])


def _slide_closing(slide, d: dict, t: dict):
    W, H = 13.33, 7.5
    # Gleiche Struktur wie Titelfolie
    _rect(slide, 0, 0, W, H, t["bg_title"])
    _rect(slide, 8.783, 0, 3.547, 0.63, t["accent3"])
    _rect(slide, 0, 0.58, W, 0.1, t["accent2"])  # orangener Streifen

    # Weißer Bereich
    _rect(slide, 0, 0.68, W, 5.31, "FFFFFF")

    title = _clean(d.get("title", "Vielen Dank!"))
    _tb(slide, title, 0.38, 1.5, 12.0, 1.8,
        size=36, bold=True, color=t["bg_title"],
        align=PP_ALIGN.LEFT, font=t["font_h"])

    _rect(slide, 0.38, 3.5, 5.0, 0.08, t["accent2"])  # orangene Linie

    content = _clean(d.get("content", ""))
    if content:
        _tb(slide, content, 0.38, 3.75, 12.0, 2.2,
            size=16, color="595959",
            align=PP_ALIGN.LEFT, font=t["font_b"])

    # Dunkler Boden mit Logo
    _rect(slide, 0, 5.99, W, 1.51, t["bg_title"])
    _add_logo_title(slide, t)


# ════════════════════════════════════════════════════════════════
# DUPLIKAT-FILTER
# ════════════════════════════════════════════════════════════════
def _deduplicate(slides: list[dict]) -> list[dict]:
    seen = set()
    result = []
    for s in slides:
        key = _clean(str(s.get("title", ""))).lower()[:60]
        if key and key in seen:
            continue
        seen.add(key)
        # Bullets deduplicieren
        if s.get("bullets"):
            seen_b = set()
            clean_b = []
            for b in s["bullets"]:
                bk = _clean(str(b)).lower()[:40]
                if bk and bk not in seen_b:
                    seen_b.add(bk)
                    clean_b.append(b)
            s = dict(s)
            s["bullets"] = clean_b
        result.append(s)
    return result


# ════════════════════════════════════════════════════════════════
# HAUPTFUNKTION
# ════════════════════════════════════════════════════════════════
def build_pptx(slides: list[dict], theme_name: str = "Schön Klinik") -> bytes:
    theme  = THEMES.get(theme_name, THEMES["Schön Klinik"])
    slides = _deduplicate(slides)

    prs = Presentation()
    prs.slide_width  = Inches(13.33)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    total = len(slides)
    for idx, data in enumerate(slides, start=1):
        data = dict(data)
        data["_slide_num"] = f"{idx} / {total}"
        slide = prs.slides.add_slide(blank)
        stype = data.get("type", "content")

        if   stype == "title":   _slide_title(slide, data, theme)
        elif stype == "section": _slide_section(slide, data, theme)
        elif stype == "two_col": _slide_two_col(slide, data, theme)
        elif stype == "bullet":  _slide_bullet(slide, data, theme)
        elif stype == "closing": _slide_closing(slide, data, theme)
        else:                    _slide_content(slide, data, theme)

        notes = _clean(data.get("speaker_notes", ""))
        if notes:
            slide.notes_slide.notes_text_frame.text = notes

    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()
