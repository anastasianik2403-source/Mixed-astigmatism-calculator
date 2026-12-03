import re, sys, math
import openpyxl
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree

NAVY, INK, MUTE, HAIR, BAND, PALE = "12306B", "1B2438", "6B7790", "D5DCEA", "F3F6FB", "E4EBF7"
ACC = "2F5FC4"
FONT = "Arial"
I = Inches
BODY = 11
MIN_FONT = 9.5


def rgb(h): return RGBColor.from_string(h)


FIXES = [("Влгоград", "Волгоград"), ("Звершение", "Завершение"), ("резуотатов", "результатов"), ("эффетивности", "эффективности"),
         ("напрвления", "направления"), ("Медицинсое", "Медицинское"), ("Медицинские изделие", "Медицинское изделие"), ("единый поход", "единый подход"),
         ("Обоснование гипотеза", "Обоснование гипотезы"), ("Р.03.2", "Р03.2"), ("Лыскин П.Л.", "Лыскин П.В.")]


def fix_text(s):
    for a, b in FIXES: s = s.replace(a, b)
    s = re.sub(r"(?<=\S)\((?=[А-ЯЁ])", " (", s)          # space before "(" after initials
    s = re.sub(r"(\d{4}) г(?![.\w])", r"\1 г.", s)       # "2027 г" -> "2027 г."
    s = s.replace(" - ", " – ")
    return s


def clean(s):
    if s is None: return ""
    s = fix_text(str(s)).replace("\xa0", " ").replace("\t", " ")
    lines = [re.sub(r"[ ]{2,}", " ", l).strip() for l in s.split("\n")]
    return "\n".join(l for l in lines if l)


def load(path, ncols, has_plan_col):
    ws = openpyxl.load_workbook(path).active
    title = clean(ws["B1"].value)
    headers = [clean(ws.cell(2, c).value) for c in range(1, ncols + 1)]
    themes = []
    for r in range(3, ws.max_row + 1):
        row = [ws.cell(r, c).value for c in range(1, ncols + 1)]
        if row[0] is not None and str(row[0]).strip():
            themes.append(dict(n=int(row[0]), topic=clean(row[1]), period=clean(row[2]), authors=clean(row[3]), prods=[]))
        if themes:
            themes[-1]["prods"].append([clean(v) for v in row[4:]])
    return title, headers, themes


def split_topic(t):
    m = re.search(r"№\s*(\d{9,}-\d)", t)
    if not m: return t.replace("\n", " ").strip(), ""
    main = (t[:m.start()] + t[m.end():]).replace("\n", " ").strip().rstrip(",").strip()
    return main, "№ " + m.group(1)


def cpl(width_in, size):  # chars per line, Arial Cyrillic average
    return max(4, int((width_in - 0.14) / (size * (0.0100 if width_in < 1.6 else 0.0088))))


def lines_for(text, width_in, size):
    n = 0
    for para in text.split("\n"):
        n += max(1, math.ceil(len(para) / cpl(width_in, size)))
    return n


def h_for(lines, size): return lines * size * 1.22 / 72 + 0.12


def set_border(cell, color=HAIR, w=0.75, sides=("B",)):
    tcPr = cell._tc.get_or_add_tcPr()
    for s in ("L", "R", "T", "B"):
        tag = qn(f"a:ln{s}")
        for e in tcPr.findall(tag): tcPr.remove(e)
        ln = etree.SubElement(tcPr, tag)
        if s in sides:
            ln.set("w", str(int(w * 12700))); ln.set("cap", "flat"); ln.set("cmpd", "sng")
            sf = etree.SubElement(ln, qn("a:solidFill")); c = etree.SubElement(sf, qn("a:srgbClr")); c.set("val", color)
        else:
            ln.set("w", "0"); etree.SubElement(ln, qn("a:noFill"))
    # a:ln* must precede fill elements
    fills = [e for e in tcPr if e.tag in (qn("a:solidFill"), qn("a:noFill"))]
    for e in fills:
        tcPr.remove(e); tcPr.append(e)


def fill(cell, color):
    cell.fill.solid(); cell.fill.fore_color.rgb = rgb(color)


def write(cell, parts, size=None, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    size = size or BODY
    """parts: list of paragraphs; paragraph = str or list of (text, opts)"""
    tf = cell.text_frame; tf.word_wrap = True
    cell.margin_left = cell.margin_right = I(0.07); cell.margin_top = cell.margin_bottom = I(0.04)
    cell.vertical_anchor = anchor
    first = True
    for p in parts:
        para = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        para.alignment = align
        runs = p if isinstance(p, list) else [(p, {})]
        for t, o in runs:
            r = para.add_run(); r.text = t
            f = r.font; f.name = FONT; f.size = Pt(o.get("size", size)); f.bold = o.get("bold", bold); f.italic = o.get("italic", False)
            f.color.rgb = rgb(o.get("color", color))


def slide_base(prs, title, subtitle, part, total, page):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.background.fill; bg.solid(); bg.fore_color.rgb = rgb("FFFFFF")
    # title with navy side bar and underline
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(0.6), I(0.36), I(0.14), I(0.6)); bar.fill.solid(); bar.fill.fore_color.rgb = rgb(NAVY); bar.line.fill.background()
    tb = s.shapes.add_textbox(I(0.9), I(0.3), I(10.4), I(0.72)); tf = tb.text_frame; tf.word_wrap = True; tf.margin_left = tf.margin_top = tf.margin_bottom = tf.margin_right = 0; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    r = tf.paragraphs[0].add_run(); r.text = title; r.font.name = FONT; r.font.size = Pt(30); r.font.bold = True; r.font.color.rgb = rgb(NAVY)
    if total > 1:
        pg = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, I(11.55), I(0.43), I(1.18), I(0.44)); pg.adjustments[0] = 0.5
        pg.fill.solid(); pg.fill.fore_color.rgb = rgb(PALE); pg.line.fill.background()
        t = pg.text_frame; t.margin_left = t.margin_right = 0; t.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = t.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; rr = p.add_run(); rr.text = f"{part} / {total}"; rr.font.name = FONT; rr.font.size = Pt(13); rr.font.bold = True; rr.font.color.rgb = rgb(NAVY)
    ul = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(0.6), I(1.12), I(12.13), I(0.015)); ul.fill.solid(); ul.fill.fore_color.rgb = rgb(HAIR); ul.line.fill.background()
    ul2 = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, I(0.6), I(1.085), I(2.2), I(0.075)); ul2.fill.solid(); ul2.fill.fore_color.rgb = rgb(NAVY); ul2.line.fill.background()
    st = s.shapes.add_textbox(I(0.6), I(1.2), I(12.1), I(0.28)); tf = st.text_frame; tf.word_wrap = True; tf.margin_left = tf.margin_top = tf.margin_bottom = 0
    r = tf.paragraphs[0].add_run(); r.text = subtitle; r.font.name = FONT; r.font.size = Pt(12.5); r.font.color.rgb = rgb(MUTE); r.font.italic = True
    nb = s.shapes.add_textbox(I(11.7), I(7.1), I(1.03), I(0.25)); tf = nb.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.RIGHT; r = p.add_run(); r.text = str(page); r.font.name = FONT; r.font.size = Pt(10); r.font.color.rgb = rgb(MUTE)
    return s


def build_table(slide, headers, themes, widths, kind, y=1.58):
    """kind 'A' (8 cols: ..., plan, fact, next) or 'B' (7 cols: ..., plan, fact)"""
    ncols = len(widths)
    # row model: per theme, list of product rows
    rows = []
    for th in themes:
        for k, pr in enumerate(th["prods"]): rows.append((th, k, pr))
    nrows = 1 + len(rows)
    gf = slide.shapes.add_table(nrows, ncols, I(0.6), I(y), I(sum(widths)), I(0.5 * nrows))
    tbl = gf.table
    tblPr = gf._element.graphic.graphicData.tbl.tblPr
    for a in ("firstRow", "bandRow"): tblPr.set(a, "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is None: sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
    sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    for i, w in enumerate(widths): tbl.columns[i].width = I(w)
    # header
    hh = max(lines_for(h, w, min(BODY - 1, 10.5)) for h, w in zip(headers, widths))
    tbl.rows[0].height = I(h_for(hh, min(BODY - 1, 10.5)) + 0.04)
    for c, h in enumerate(headers):
        cell = tbl.cell(0, c); fill(cell, NAVY); set_border(cell, NAVY, 0.75, ())
        write(cell, h.split("\n"), size=min(BODY - 1, 10.5), color="FFFFFF", bold=True, align=PP_ALIGN.CENTER if c in (0, 2) else PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE)
    # body
    r0 = 1; total_h = tbl.rows[0].height / 914400
    for ti, th in enumerate(themes):
        n = len(th["prods"]); band = BAND if ti % 2 == 0 else "FFFFFF"
        topic, num = split_topic(th["topic"])
        topic_parts = [topic] + ([[(num, {"size": BODY - 1, "color": MUTE, "bold": True})]] if num else [])
        need_merged = max(lines_for(topic, widths[1], BODY) + (1 if num else 0), lines_for(th["authors"].replace("\n", ", "), widths[3], BODY))
        row_needs = []
        for pr in th["prods"]:
            cols = [lines_for(pr[0], widths[4], BODY), lines_for(pr[1], widths[5], BODY, ) if False else lines_for(pr[1], widths[5], BODY), lines_for(pr[2], widths[6], BODY) if len(pr) > 2 else 1]
            if kind == "A": cols.append(lines_for(pr[3], widths[7], BODY))
            row_needs.append(h_for(max(cols), BODY))
        merged_h = h_for(need_merged, BODY)
        if sum(row_needs) < merged_h:
            extra = (merged_h - sum(row_needs)) / n; row_needs = [x + extra for x in row_needs]
        for k, pr in enumerate(th["prods"]):
            tbl.rows[r0 + k].height = I(row_needs[k]); total_h += row_needs[k]
        # merged cells
        for c in (0, 1, 2, 3):
            cell = tbl.cell(r0, c)
            if n > 1: cell.merge(tbl.cell(r0 + n - 1, c))
        for k in range(n):
            for c in range(ncols):
                cell = tbl.cell(r0 + k, c); fill(cell, band)
                set_border(cell, HAIR if k < n - 1 else "9FB0D0", 0.75 if k < n - 1 else 1.25, ("B",) if True else ())
        write(tbl.cell(r0, 0), [str(th["n"])], size=13, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        write(tbl.cell(r0, 1), topic_parts, bold=False)
        write(tbl.cell(r0, 2), [th["period"]], size=BODY, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        write(tbl.cell(r0, 3), [", ".join(th["authors"].split("\n"))], size=BODY - 0.5)
        for k, pr in enumerate(th["prods"]):
            write(tbl.cell(r0 + k, 4), pr[0].split("\n"))
            write(tbl.cell(r0 + k, 5), [pr[1] or "—"], bold=len(pr[1]) < 24, color=NAVY, size=BODY)
            if len(widths) > 6: write(tbl.cell(r0 + k, 6), pr[2].split("\n") if len(pr) > 2 and pr[2] else ["—"], color=INK if len(pr) > 2 and pr[2] else MUTE)
            if kind == "A": write(tbl.cell(r0 + k, 7), pr[3].split("\n"))
        r0 += n
    return total_h


def estimate(themes, widths, kind):
    tot = 0
    for th in themes:
        topic, num = split_topic(th["topic"])
        need = max(lines_for(topic, widths[1], BODY) + (1 if num else 0), lines_for(th["authors"].replace("\n", ", "), widths[3], BODY))
        rows = 0
        for pr in th["prods"]:
            cols = [lines_for(pr[0], widths[4], BODY), lines_for(pr[1], widths[5], BODY), lines_for(pr[2], widths[6], BODY) if len(pr) > 2 else 1]
            if kind == "A": cols.append(lines_for(pr[3], widths[7], BODY))
            rows += h_for(max(cols), BODY)
        tot += max(rows, h_for(need, BODY))
    return tot


def est_at(themes, widths, kind, size):
    global BODY
    old = BODY; BODY = size
    try: return estimate(themes, widths, kind)
    finally: BODY = old


def best_font(themes, widths, kind, limit=5.0):
    f = 9.0
    for cand in [x / 2 for x in range(18, 27)]:  # 9..13
        if est_at(themes, widths, kind, cand) <= limit: f = cand
    return f


def partitions(n, k):
    from itertools import combinations
    for cuts in combinations(range(1, n), k - 1):
        b = (0,) + cuts + (n,)
        yield [(b[i], b[i + 1]) for i in range(k)]


def plan(themes, widths, kind, min_font=11.0):
    n = len(themes)
    for k in range(1, n + 1):
        best = None
        for part in partitions(n, k):
            fonts = [best_font(themes[a:b], widths, kind) for a, b in part]
            score = (min(fonts), sum(fonts))
            if best is None or score > best[0]: best = (score, part, fonts)
        if best[0][0] >= min_font: return best[1], best[2]
    return best[1], best[2]


def title_slide(prs, na, nb):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.background.fill; bg.solid(); bg.fore_color.rgb = rgb("FFFFFF")
    def shp(kind, x, y, w, h, fillc=None, line=None, lw=1.0):
        o = s.shapes.add_shape(kind, I(x), I(y), I(w), I(h))
        if fillc: o.fill.solid(); o.fill.fore_color.rgb = rgb(fillc)
        else: o.fill.background()
        if line: o.line.color.rgb = rgb(line); o.line.width = Pt(lw)
        else: o.line.fill.background()
        st = o._element.find(qn("p:style"))
        if st is not None: o._element.remove(st)
        return o
    # decorative rings on the right
    for d, col in ((7.6, "E4EBF7"), (6.2, "D5DCEA"), (4.8, "C5D2EC")):
        shp(MSO_SHAPE.OVAL, 10.3 - d / 2, 3.75 - d / 2, d, d, None, col, 1.25)
    shp(MSO_SHAPE.OVAL, 8.95, 2.4, 2.7, 2.7, NAVY)
    shp(MSO_SHAPE.OVAL, 9.35, 2.8, 1.9, 1.9, "FFFFFF")
    shp(MSO_SHAPE.OVAL, 9.75, 3.2, 1.1, 1.1, NAVY)
    shp(MSO_SHAPE.RECTANGLE, 0, 0, 0.35, 7.5, NAVY)
    def text(x, y, w, h, runs, size, color, bold=False, italic=False, anchor=MSO_ANCHOR.TOP, spacing=None):
        tb = s.shapes.add_textbox(I(x), I(y), I(w), I(h)); tf = tb.text_frame; tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = anchor
        for i, line in enumerate(runs):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            if spacing: p.line_spacing = spacing
            r = p.add_run(); r.text = line; f = r.font; f.name = FONT; f.size = Pt(size); f.bold = bold; f.italic = italic; f.color.rgb = rgb(color)
    text(1.0, 1.0, 6, 0.3, ["СВОДНАЯ ПРЕЗЕНТАЦИЯ"], 13, ACC, bold=True)
    text(1.0, 1.55, 7.6, 2.4, ["Государственные", "задания"], 48, NAVY, bold=True, spacing=1.0)
    shp(MSO_SHAPE.RECTANGLE, 1.0, 3.85, 2.6, 0.09, NAVY)
    shp(MSO_SHAPE.RECTANGLE, 1.0, 3.88, 7.2, 0.025, HAIR)
    text(1.0, 4.25, 7.4, 1.0, ["Тематики и темы научных исследований", "на периоды 2024–2026 и 2027–2029 гг."], 20, INK, spacing=1.15)
    for i, (lab, n) in enumerate((("ГЗ 2024–2026 гг.", na), ("ГЗ 2027–2029 гг.", nb))):
        x = 1.0 + i * 3.6
        o = shp(MSO_SHAPE.ROUNDED_RECTANGLE, x, 5.75, 3.35, 0.7, PALE); o.adjustments[0] = 0.5
        text(x + 0.25, 5.75, 3.0, 0.7, [f"{lab}  ·  {n} " + ("тем" if n % 10 not in (1, 2, 3, 4) or 11 <= n % 100 <= 14 else "темы" if n % 10 in (2, 3, 4) else "тема")], 14, NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)


def main():
    prs = Presentation(); prs.slide_width, prs.slide_height = I(13.333), I(7.5)
    LIMIT = 5.0
    dataA = load("GZ_2024-2026.xlsx", 8, True)
    dataB = load("GZ_2027-2029.xlsx", 7, False)
    WA = [0.45, 2.3, 1.15, 1.95, 2.4, 1.1, 1.48, 1.3]
    WB = [0.45, 2.6, 1.15, 2.1, 2.85, 1.7, 1.28]
    SUBT = {"Тематики ГЗ на период 2024-2026 г": "Тематики ГЗ на период 2024–2026 гг.", "Темы ГЗ на период 2027-2029": "Темы ГЗ на период 2027–2029 гг."}
    title_slide(prs, len(dataA[2]), len(dataB[2]))
    page = 1
    for (title_src, headers, themes), widths, kind, main_title in ((dataA, WA, "A", "ГЗ 2024–2026 гг."), (dataB, WB, "B", "ГЗ 2027–2029 гг.")):
        part, fonts = plan(themes, widths, kind, MIN_FONT)
        print(main_title, "slides:", len(part), part, fonts)
        for i, ((a_, b_), fs) in enumerate(zip(part, fonts), 1):
            global BODY
            BODY = fs
            page += 1
            s = slide_base(prs, main_title, SUBT.get(title_src, title_src), i, len(part), page)
            build_table(s, headers, themes[a_:b_], widths, kind)
    prs.save("ГЗ_сводная_2024-2029_компактная.pptx"); print("saved")


main()
