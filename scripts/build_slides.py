#!/usr/bin/env python3
"""Build an editable PPTX from a page outline JSON and a template.

Usage:
  python build_slides.py --outline outline.json --template tpl.pptx --out slides.pptx
  python build_slides.py --outline outline.json --out slides.pptx          # blank deck
  python build_slides.py --outline outline.json --plan                      # validate only, no pptx

Design:
  - Opens the template with python-pptx so masters/theme/fonts are preserved.
  - Fills only placeholders; adds text boxes only when a layout has no body slot.
  - Applies a font-size floor and records overflow warnings instead of silently
    shrinking text to unreadable sizes.
  - Writes speaker notes to the notes slide (separate from on-slide text).
  - Embeds figure images given in outline; otherwise leaves an editable,
    clearly labelled placeholder (never substitutes text for a figure).
"""
import argparse
import json
import os
import sys

MIN_BODY_PT = 18
MIN_TITLE_PT = 24
SLIDE_W_IN = 13.333
SLIDE_H_IN = 7.5


def load_outline(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, dict) or "pages" not in data:
        raise ValueError("outline must be an object with 'pages'")
    return data


def est_chars_per_line(width_in, pt):
    # rough: average glyph width ~ 0.5 * pt for latin, ~ 1.0 * pt for CJK;
    # use a conservative 0.55 factor and 1.2 line-height.
    return max(1, int(width_in * 72 / (pt * 0.55)))


def fit_text(text, width_in, height_in, min_pt):
    """Return (font_size, overflow) for a body text block."""
    # Start at 20pt, step down to min_pt; estimate lines needed.
    for pt in range(20, min_pt - 1, -1):
        cpl = est_chars_per_line(width_in, pt)
        lines = 0
        for para in text:
            lines += max(1, -(-len(para) // cpl))  # ceil
        line_h = pt * 1.25 / 72.0
        if lines * line_h <= height_in:
            return pt, False
    return min_pt, True


def choose_layout(prs, page_layout):
    from pptx.enum.shapes import PP_PLACEHOLDER
    names_by_kind = {
        "title": ["Title Slide", "Title", "标题幻灯片", "标题"],
        "section": ["Section Header", "Section", "节标题", "节"],
        "figure": ["Two Content", "Title and Content", "Picture with Caption"],
        "comparison": ["Two Content", "Comparison", "Title and Content"],
        "conclusion": ["Section Header", "Title and Content", "Title Only"],
        "content": ["Title and Content", "Content with Caption", "Title Only"],
    }
    wanted = names_by_kind.get(page_layout, names_by_kind["content"])
    for name in wanted:
        for layout in prs.slide_layouts:
            if layout.name and layout.name.lower() == name.lower():
                return layout
    # fallback: first layout that has both a title and a body placeholder
    title_types = {PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE}
    for layout in prs.slide_layouts:
        ph_types = {ph.placeholder_format.type for ph in layout.placeholders}
        if (ph_types & title_types) and PP_PLACEHOLDER.BODY in ph_types:
            return layout
    return prs.slide_layouts[0]


def set_title(slide, text, width_in, height_in):
    try:
        title = slide.shapes.title
        if title is not None:
            title.text_frame.text = text
            for p in title.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = None  # keep template size where possible
            return
    except Exception:
        pass
    # no title placeholder: add text box
    from pptx.util import Inches, Pt
    from pptx.enum.text import PP_ALIGN
    tb = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(width_in - 1.0), Inches(height_in))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = text
    for p in tf.paragraphs:
        p.alignment = PP_ALIGN.LEFT
        for r in p.runs:
            r.font.size = Pt(MIN_TITLE_PT)


def fill_body(slide, bullets, width_in, height_in, top_in):
    from pptx.util import Inches, Pt
    from pptx.enum.text import PP_ALIGN
    from pptx.enum.shapes import PP_PLACEHOLDER
    # Try body placeholder
    body = None
    body_types = {PP_PLACEHOLDER.BODY, PP_PLACEHOLDER.OBJECT, PP_PLACEHOLDER.VERTICAL_BODY}
    for ph in slide.placeholders:
        try:
            if ph.placeholder_format.type in body_types:
                body = ph
                break
        except Exception:
            continue
    if body is None:
        body = slide.shapes.add_textbox(Inches(0.5), Inches(top_in), Inches(width_in - 1.0), Inches(height_in - top_in))
    tf = body.text_frame
    tf.word_wrap = True
    tf.text = ""
    size, overflow = fit_text(bullets, width_in - 1.0, height_in - top_in, MIN_BODY_PT)
    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = b
        p.alignment = PP_ALIGN.LEFT
        for r in p.runs:
            r.font.size = Pt(size)
    return overflow


def add_figures(slide, figs, width_in, height_in, top_in):
    from pptx.util import Inches, Pt
    from pptx.enum.text import PP_ALIGN
    n = len(figs)
    gap = 0.25
    total_w = width_in - 1.0
    cell_w = (total_w - gap * (n - 1)) / n if n else total_w
    left = 0.5
    h = Inches(max(0.5, height_in - top_in - 0.6))
    for fig in figs:
        img = fig.get("image")
        w = Inches(cell_w)
        if img and os.path.exists(img):
            try:
                slide.shapes.add_picture(img, Inches(left), Inches(top_in), width=w, height=h)
            except Exception:
                img = None
        if not img:
            tb = slide.shapes.add_textbox(Inches(left), Inches(top_in), w, h)
            tf = tb.text_frame
            tf.word_wrap = True
            tf.text = f"[{fig.get('ref', 'Figure')}] 待插入（{fig.get('kind', 'data')}）"
            for p in tf.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    r.font.size = Pt(16)
        if fig.get("caption"):
            cap = slide.shapes.add_textbox(Inches(left), Inches(top_in + max(0.5, height_in - top_in - 0.6)), w, Inches(0.5))
            cap.text_frame.text = fig["caption"]
            for p in cap.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(12)
        left += cell_w + gap


def build(outline_path, template_path, out_path, clear_existing=False):
    from pptx import Presentation
    from pptx.util import Inches

    data = load_outline(outline_path)
    if template_path and os.path.exists(template_path):
        prs = Presentation(template_path)
        if clear_existing:
            # drop existing content slides but keep master/layouts/theme
            xml_slides = prs.slides._sldIdLst
            for sldId in list(xml_slides):
                rId = sldId.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
                prs.part.drop_rel(rId)
                xml_slides.remove(sldId)
    else:
        prs = Presentation()
        prs.slide_width = Inches(SLIDE_W_IN)
        prs.slide_height = Inches(SLIDE_H_IN)

    width_in = prs.slide_width / 914400.0
    height_in = prs.slide_height / 914400.0
    warnings = []

    for page in data.get("pages", []):
        layout = choose_layout(prs, page.get("layout", "content"))
        slide = prs.slides.add_slide(layout)
        set_title(slide, page.get("title", ""), width_in, 0.9)
        bullets = page.get("bullets", [])
        figures = page.get("figures", [])
        if figures:
            add_figures(slide, figures, width_in, height_in, 1.4)
        else:
            overflow = fill_body(slide, bullets, width_in, height_in, 1.4)
            if overflow:
                warnings.append({"page": page.get("page_no"), "msg": "text may overflow; consider splitting"})
        notes = page.get("notes", "")
        if notes:
            try:
                slide.notes_slide.notes_text_frame.text = notes
            except Exception:
                warnings.append({"page": page.get("page_no"), "msg": "could not write speaker notes"})
    prs.save(out_path)
    return warnings


def plan(outline_path):
    data = load_outline(outline_path)
    pages = data.get("pages", [])
    print(f"outline: {data.get('title', '(untitled)')} · {len(pages)} pages")
    for p in pages:
        n = p.get("page_no")
        figs = ", ".join(f.get("ref", "") for f in p.get("figures", [])) or "-"
        ev = len(p.get("evidence", []))
        print(f"  p{n:02d} [{p.get('layout','content')}] {p.get('title','')[:50]} | figs={figs} | evidence={ev} | notes={'Y' if p.get('notes') else 'N'}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", required=True)
    ap.add_argument("--template")
    ap.add_argument("--out")
    ap.add_argument("--clear", action="store_true", help="remove existing slides from the template before adding")
    ap.add_argument("--plan", action="store_true")
    args = ap.parse_args()

    if args.plan:
        sys.exit(plan(args.outline))
    if not args.out:
        ap.error("--out is required unless --plan is used")
    try:
        warnings = build(args.outline, args.template, args.out, clear_existing=args.clear)
    except Exception as e:
        print(f"build_slides error: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)
    print(f"wrote {args.out}")
    for w in warnings:
        print(f"  warning: page {w['page']}: {w['msg']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
