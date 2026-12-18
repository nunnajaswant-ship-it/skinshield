"""Build editable PPTX replica of ppt/SkinShield_Technical_Review.html.

Run: python ppt/build_technical_review_pptx.py
Optional: --only 4,5  --out path.pptx

Requires: playwright, python-pptx.
"""
import argparse
import json
import os
import re
import sys

from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from lxml import etree

PX = 9525
SLIDE_W_PX = 1280
SLIDE_H_PX = 720

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def emu(px):
    return Emu(int(round(float(px) * PX)))


def pt(px):
    return Pt(float(px) * 0.75)


def parse_css_color(s):
    if not s:
        return None, 0.0
    m = re.match(r"rgba?\(([^)]+)\)", s.strip())
    if not m:
        if s.strip() in ("transparent", "none"):
            return None, 0.0
        return None, 0.0
    parts = [p.strip() for p in m.group(1).split(",")]
    if len(parts) < 3:
        return None, 0.0
    r, g, b = [int(float(p)) for p in parts[:3]]
    a = float(parts[3]) if len(parts) > 3 else 1.0
    return RGBColor(r, g, b), a


def px_num(s, default=0.0):
    if s is None:
        return default
    if isinstance(s, (int, float)):
        return float(s)
    s = str(s).strip()
    if s in ("", "normal", "auto", "none"):
        return default
    m = re.match(r"(-?[\d.]+)", s)
    return float(m.group(1)) if m else default


def parse_border_side(el, side):
    st = el["style"]
    w = px_num(st.get("border" + side + "Width", 0))
    style = st.get("border" + side + "Style", "none")
    color, a = parse_css_color(st.get("border" + side + "Color", ""))
    if w <= 0 or style in ("none", "hidden") or a <= 0.01 or color is None:
        return None
    return {"w": w, "color": color, "style": style}


def set_no_shadow(shape):
    try:
        shape.shadow.inherit = False
    except Exception:
        pass


def add_rect(slide, x, y, w, h, fill=None, line=None, line_w_px=1.0, radius_px=0.0):
    if w <= 0.1 or h <= 0.1:
        return None
    if radius_px and radius_px > 0.5:
        shp_type = MSO_SHAPE.ROUNDED_RECTANGLE
    else:
        shp_type = MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shp_type, emu(x), emu(y), emu(w), emu(h))
    set_no_shadow(shp)
    if radius_px and radius_px > 0.5:
        try:
            shp.adjustments[0] = min(0.5, max(0.0, radius_px / max(1.0, min(w, h))))
        except Exception:
            pass
    if fill is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    else:
        shp.fill.background()
    if line is not None:
        shp.line.color.rgb = line
        shp.line.width = pt(line_w_px)
    else:
        shp.line.fill.background()
    shp.text_frame.text = ""
    return shp


def add_side_line(slide, side, x, y, w, h, color, width_px):
    if width_px <= 0:
        return
    if side == "top":
        add_rect(slide, x, y, w, width_px, fill=color)
    elif side == "bottom":
        add_rect(slide, x, y + h - width_px, w, width_px, fill=color)
    elif side == "left":
        add_rect(slide, x, y, width_px, h, fill=color)
    elif side == "right":
        add_rect(slide, x + w - width_px, y, width_px, h, fill=color)


def draw_element_bg(slide, el):
    r = el["rect"]
    if r["w"] <= 0.1 or r["h"] <= 0.1:
        return
    if el["tag"] in ("section", "style", "script"):
        return
    st = el["style"]
    fill, alpha = parse_css_color(st.get("backgroundColor", ""))
    if alpha <= 0.01:
        fill = None
    sides = {k: parse_border_side(el, k) for k in ("Top", "Right", "Bottom", "Left")}
    active = {k: v for k, v in sides.items() if v is not None}
    if fill is None and not active:
        return
    radius = px_num(st.get("borderTopLeftRadius", 0), 0.0)
    # all sides equal border? draw outline on shape
    if len(active) == 4:
        ws = [v["w"] for v in active.values()]
        cols = [(v["color"][0], v["color"][1], v["color"][2]) for v in active.values()]
        if max(ws) - min(ws) < 0.2 and len(set(cols)) == 1:
            add_rect(slide, r["x"], r["y"], r["w"], r["h"], fill=fill,
                     line=active["Top"]["color"], line_w_px=active["Top"]["w"], radius_px=radius)
            return
    if fill is not None:
        add_rect(slide, r["x"], r["y"], r["w"], r["h"], fill=fill, radius_px=radius)
    for side in ("Top", "Right", "Bottom", "Left"):
        if side in active:
            add_side_line(slide, side.lower(), r["x"], r["y"], r["w"], r["h"],
                          active[side]["color"], active[side]["w"])


def choose_font(el, code_run=False):
    if code_run:
        return "Consolas"
    fam = el["style"].get("fontFamily", "")
    first = fam.split(",")[0].strip().strip("\"'")
    if first and first.lower() not in ("system-ui", "sans-serif", "monospace", "serif"):
        return first
    return "Aptos"


def add_bullet_xml(p, marL_px=15.0, color_hex="0E6F68"):
    pPr = p._p.get_or_add_pPr()
    marL = int(marL_px * PX)
    pPr.set("marL", str(marL))
    pPr.set("indent", str(-marL))
    # add bullet color/font/char in schema order after spcAft
    buClr = etree.SubElement(pPr, qn("a:buClr"))
    srgb = etree.SubElement(buClr, qn("a:srgbClr"))
    srgb.set("val", color_hex)
    buFont = etree.SubElement(pPr, qn("a:buFont"))
    buFont.set("typeface", "Arial")
    buChar = etree.SubElement(pPr, qn("a:buChar"))
    buChar.set("char", "\u2022")


def normalize_runs_lines(runs):
    """Return list of paragraphs; each paragraph is list of [text,bold,code]."""
    # split on newlines in any run
    raw_paras = [[]]
    for rt in runs:
        text = rt.get("text", "")
        parts = text.split("\n")
        for k, part in enumerate(parts):
            if k > 0:
                raw_paras.append([])
            if part:
                raw_paras[-1].append([part, bool(rt.get("bold")), bool(rt.get("code"))])
    out = []
    for para in raw_paras:
        # collapse whitespace across runs, trim each paragraph
        cleaned = []
        prev_space = False
        for text, bold, code in para:
            text = re.sub(r"\s+", " ", text)
            if prev_space and text.startswith(" "):
                text = text[1:]
            if text:
                cleaned.append([text, bold, code])
                prev_space = text.endswith(" ")
        # trim start of first and end of last
        if cleaned:
            cleaned[0][0] = cleaned[0][0].lstrip()
            cleaned[-1][0] = cleaned[-1][0].rstrip()
        # drop empty runs
        cleaned = [x for x in cleaned if x[0]]
        if cleaned:
            out.append(cleaned)
    return out


def add_text_box(slide, el):
    if not el.get("runs"):
        return
    r = el["rect"]
    st = el["style"]
    bl = px_num(st.get("borderLeftWidth", 0))
    br = px_num(st.get("borderRightWidth", 0))
    bt = px_num(st.get("borderTopWidth", 0))
    bb = px_num(st.get("borderBottomWidth", 0))
    pl = px_num(st.get("paddingLeft", 0))
    pr = px_num(st.get("paddingRight", 0))
    ptop = px_num(st.get("paddingTop", 0))
    pb = px_num(st.get("paddingBottom", 0))
    x = r["x"] + bl + pl
    y = r["y"] + bt + ptop
    w = r["w"] - bl - br - pl - pr
    h = r["h"] - bt - bb - ptop - pb

    is_li = el["tag"] == "li" and st.get("listStyleType", "none") not in ("none", "")
    if is_li:
        # pull box left for bullet, keep text wrapping width equal to original content width
        x = r["x"] - 15.0
        w = r["w"] + 15.0

    paras = normalize_runs_lines(el["runs"])
    if not paras:
        return
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(max(w, 2)), emu(max(h, 2)))
    tf = tb.text_frame
    tf.clear()
    tf.word_wrap = st.get("whiteSpace", "normal") not in ("nowrap", "pre")
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    display = st.get("display", "")
    valign = "TOP"
    if "flex" in display and st.get("alignItems", "") == "center":
        valign = "MIDDLE"
    if el["tag"] in ("td", "th"):
        valign = "MIDDLE"
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE if valign == "MIDDLE" else MSO_ANCHOR.TOP

    fs_px = px_num(st.get("fontSize", 14), 14)
    lh_px = px_num(st.get("lineHeight", fs_px * 1.25), fs_px * 1.25)
    align_css = st.get("textAlign", "left")
    align = PP_ALIGN.CENTER if align_css == "center" else (PP_ALIGN.RIGHT if align_css == "right" else PP_ALIGN.LEFT)
    base_color, c_alpha = parse_css_color(st.get("color", "#18262f"))
    if base_color is None:
        base_color = RGBColor(0x18, 0x26, 0x2F)
    fw = int(float(st.get("fontWeight", 400) or 400))
    base_bold = fw >= 600
    italic = st.get("fontStyle", "normal") == "italic"
    letter_sp = px_num(st.get("letterSpacing", "normal"), 0.0)
    if st.get("letterSpacing", "normal") in ("normal", "0px", ""):
        letter_sp = 0.0
    upper = st.get("textTransform", "none") == "uppercase"

    for pi, para_runs in enumerate(paras):
        p = tf.paragraphs[0] if pi == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        # line spacing exact from CSS computed line-height
        if lh_px > 0:
            p.line_spacing = Pt(lh_px * 0.75)
        if is_li:
            add_bullet_xml(p, 15.0)
        for text, bold, code in para_runs:
            run = p.add_run()
            run.text = text.upper() if upper else text
            run.font.name = choose_font(el, code_run=code)
            run.font.size = Pt(fs_px * 0.75)
            run.font.bold = bool(bold or base_bold)
            run.font.italic = italic
            run.font.color.rgb = base_color
            if letter_sp:
                rPr = run._r.get_or_add_rPr()
                rPr.set("spc", str(int(round(letter_sp * 0.75 * 100))))


EXTRACT_JS = r"""
() => {
  const slide = document.querySelector('.slide.active');
  const sr = slide.getBoundingClientRect();
  const all = [...slide.querySelectorAll('*')];
  const styles = new Map();
  all.forEach(el => styles.set(el, getComputedStyle(el)));
  const inlineTags = new Set(['B','STRONG','I','EM','CODE','SMALL','SUB','SUP','SPAN','BR']);
  function isLeaf(el) {
    if (!el.innerText || !el.innerText.trim()) return false;
    if (el.classList.contains('takeaway')) return false;
    for (const ch of el.children) {
      if (ch.tagName === 'BR') continue;
      const d = styles.get(ch).display;
      if (inlineTags.has(ch.tagName) && d === 'inline') continue;
      return false;
    }
    return true;
  }
  const leafSet = new Set(all.filter(isLeaf));
  function hasLeafAncestor(el) {
    let a = el.parentElement;
    while (a && a !== slide) {
      if (leafSet.has(a)) return true;
      a = a.parentElement;
    }
    return false;
  }
  function collectRuns(node, bold, code, out) {
    for (const ch of node.childNodes) {
      if (ch.nodeType === 3) {
        out.push({text: ch.nodeValue, bold: bold, code: code});
      } else if (ch.nodeType === 1) {
        const tag = ch.tagName;
        if (tag === 'BR') out.push({text: '\n', bold: bold, code: code});
        else if (tag === 'B' || tag === 'STRONG') collectRuns(ch, true, code, out);
        else if (tag === 'CODE') collectRuns(ch, bold, true, out);
        else collectRuns(ch, bold, code, out);
      }
    }
  }
  const elements = [];
  for (const el of all) {
    const st = styles.get(el);
    const r = el.getBoundingClientRect();
    if (r.width < 0.2 || r.height < 0.2) continue;
    const x = r.left - sr.left, y = r.top - sr.top;
    if (x > 1280 || y > 720 || x + r.width < 0 || y + r.height < 0) continue;
    const keys = [
      'display','alignItems','justifyContent','textAlign','textTransform','fontSize','fontWeight','fontStyle',
      'color','fontFamily','lineHeight','letterSpacing','whiteSpace','listStyleType',
      'backgroundColor','borderTopWidth','borderRightWidth','borderBottomWidth','borderLeftWidth',
      'borderTopStyle','borderRightStyle','borderBottomStyle','borderLeftStyle',
      'borderTopColor','borderRightColor','borderBottomColor','borderLeftColor',
      'borderTopLeftRadius','paddingTop','paddingRight','paddingBottom','paddingLeft'
    ];
    const style = {};
    for (const k of keys) style[k] = st[k];
    const d = {
      tag: el.tagName.toLowerCase(),
      cls: (typeof el.className === 'string' ? el.className : ''),
      rect: {x: x, y: y, w: r.width, h: r.height},
      style: style,
      isLeaf: leafSet.has(el) && !hasLeafAncestor(el)
    };
    if (d.isLeaf) {
      const runs = [];
      collectRuns(el, false, false, runs);
      d.runs = runs;
    }
    elements.push(d);
  }
  return {elements: elements, n: all.length};
}
"""


def extract_all(html_path, only=None):
    url = "file:///" + os.path.abspath(html_path).replace("\\", "/")
    out = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1320, "height": 760})
        page.goto(url)
        page.wait_for_timeout(400)
        n = page.evaluate("document.querySelectorAll('.slide').length")
        idxs = list(range(n)) if not only else [i - 1 for i in only]
        for i in idxs:
            page.evaluate("""(i) => {
                const slides = [...document.querySelectorAll('.slide')];
                slides.forEach((s,j) => {
                    s.classList.toggle('active', j === i);
                    s.style.transform = 'none';
                    s.style.left = 'auto';
                    s.style.top = 'auto';
                    s.style.position = 'relative';
                    s.style.display = j === i ? 'flex' : 'none';
                    s.style.margin = '0';
                    s.style.border = '0';
                    s.style.boxShadow = 'none';
                });
                const vp = document.querySelector('.viewport');
                vp.style.position = 'static';
                vp.style.overflow = 'visible';
                vp.style.inset = 'auto';
                window.scrollTo(0,0);
            }""", i)
            page.wait_for_timeout(40)
            data = page.evaluate(EXTRACT_JS)
            out.append(data)
        browser.close()
    return out


def build_pptx(slide_data, out_path):
    prs = Presentation()
    prs.slide_width = emu(SLIDE_W_PX)
    prs.slide_height = emu(SLIDE_H_PX)
    blank = prs.slide_layouts[6]

    for si, data in enumerate(slide_data):
        slide = prs.slides.add_slide(blank)
        # background
        add_rect(slide, 0, 0, SLIDE_W_PX, SLIDE_H_PX, fill=RGBColor(0xFF, 0xFD, 0xF8))
        # pseudo top accent bar
        add_rect(slide, 0, 0, SLIDE_W_PX, 5, fill=RGBColor(0x0E, 0x6F, 0x68))
        for el in data["elements"]:
            draw_element_bg(slide, el)
        for el in data["elements"]:
            if el.get("isLeaf"):
                add_text_box(slide, el)

    prs.save(out_path)
    print("saved", out_path, "slides", len(prs.slides))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", default=os.path.join(os.path.dirname(__file__), "SkinShield_Technical_Review.html"))
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "SkinShield_Technical_Review.pptx"))
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    only = [int(x) for x in args.only.split(",") if x.strip()] if args.only else None
    data = extract_all(args.html, only)
    build_pptx(data, args.out)


if __name__ == "__main__":
    main()
