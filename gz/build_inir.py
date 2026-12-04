import re, math, sys
import openpyxl
src = open("build_gz.py", encoding="utf-8").read()
exec(src[:src.index("def main():")])          # reuse helpers (slide_base, set_border, fill, write, lines_for, ...)

FIXES += [("Щуо", "Щуко"), ("Санкт-Петербкрг", "Санкт-Петербург"), ("Разрабтка", "Разработка"), ("статическизх", "статических"),
          ("Звахарова", "Захарова"), ("Зхарова", "Захарова"), ("Измайлова С.б.", "Измайлова С.Б."), ("Минина М.г.", "Минина М.Г."),
          ("Джаши (Б.Г.)", "Джаши Б.Г."), ("раширенной", "расширенной"), ("Е.Г,", "Е.Г."), ("А.Г,", "А.Г."), ("Ю.Е,", "Ю.Е."), ("И.Ю,", "И.Ю.")]
_old_fix = fix_text
def fix_text(s):
    s = _old_fix(s)
    return re.sub(r"(?<=\s)([А-ЯЁ]\.[А-ЯЁ])(?![\wА-Яа-яЁё.])", r"\1.", s)


def split_names(v):
    s = str(v or "").replace("\xa0", " ")
    s = re.sub(r"[ ]{3,}", "\n", s).replace("А.М. Наврузалиева", "А.М.\nНаврузалиева")
    return clean(s)


def plural(n):
    return "тема" if n % 10 == 1 and n % 100 != 11 else "темы" if n % 10 in (2, 3, 4) and not 11 <= n % 100 <= 14 else "тем"


def load_inir(path):
    ws = openpyxl.load_workbook(path).active
    headers = [clean(ws.cell(2, c).value) for c in range(1, 7)]
    items = []
    for r in range(3, ws.max_row + 1):
        v = [ws.cell(r, c).value for c in range(1, 7)]
        if v[0] is None: continue
        topic = clean(v[1])
        items.append(("row", [[str(int(v[0]))], [topic], [clean(v[2])], [", ".join(split_names(v[3]).split("\n"))], [clean(v[4])], [clean(v[5])]]))
    return clean(ws["B1"].value), headers, items


def load_nir(path):
    ws = openpyxl.load_workbook(path).active
    headers = [clean(ws.cell(2, c).value) for c in range(1, 5)]
    items = []
    for r in range(3, ws.max_row + 1):
        a = ws.cell(r, 1).value
        if a is None: continue
        if isinstance(a, str) and a.strip().startswith("Направление"):
            items.append(("sec", clean(a)))
        else:
            items.append(("row", [[str(int(a))], [clean(ws.cell(r, 2).value)], [clean(ws.cell(r, 3).value)], [", ".join(split_names(ws.cell(r, 4).value).split("\n"))]]))
    return headers, items


def row_h(cells, widths, size):
    m = max(lines_for("\n".join(c), w, size) for c, w in zip(cells, widths))
    return h_for(m, size)


def pack(items, widths, size, limit=5.0):
    slides, cur, h = [], [], 0
    for it in items:
        ih = 0.42 if it[0] == "sec" else row_h(it[1], widths, size)
        if cur and h + ih > limit:
            tail = []
            if cur[-1][0] == "sec": tail = [cur.pop()]
            slides.append(cur); cur, h = tail, sum(0.42 for _ in tail)
        cur.append(it); h += ih
    if cur: slides.append(cur)
    return slides


def pack_groups(items, widths, size, limit=5.3):
    """Keep every 'Направление' block whole on one slide."""
    groups, g = [], []
    for it in items:
        if it[0] == "sec" and g: groups.append(g); g = []
        g.append(it)
    if g: groups.append(g)
    def gh(gr): return sum(0.42 if x[0] == "sec" else row_h(x[1], widths, size) for x in gr)
    if any(gh(gr) > limit for gr in groups): return None
    slides, cur, h = [], [], 0
    for gr in groups:
        if cur and h + gh(gr) > limit: slides.append(cur); cur, h = [], 0
        cur += gr; h += gh(gr)
    if cur: slides.append(cur)
    return slides


def choose_groups(items, widths, target, lo=10.0, hi=13.0):
    f, best = hi, None
    while f >= lo:
        s = pack_groups(items, widths, f)
        if s is not None:
            best = (f, s)
            if len(s) <= target: return best
        f -= 0.5
    return best


def choose(items, widths, target, lo=10.0, hi=13.0):
    best = None
    f = hi
    while f >= lo:
        s = pack(items, widths, f)
        if len(s) <= target: return f, s
        best = (f, s); f -= 0.5
    return best


def table(slide, headers, widths, items, size, y=1.58):
    n = 1 + len(items)
    gf = slide.shapes.add_table(n, len(widths), I(0.6), I(y), I(sum(widths)), I(0.4 * n)); tbl = gf.table
    tblPr = gf._element.graphic.graphicData.tbl.tblPr
    for a in ("firstRow", "bandRow"): tblPr.set(a, "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is None: sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
    sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    for i, w in enumerate(widths): tbl.columns[i].width = I(w)
    hs = min(size - 1, 10.5)
    tbl.rows[0].height = I(h_for(max(lines_for(h, w, hs) for h, w in zip(headers, widths)), hs) + 0.04)
    for c, h in enumerate(headers):
        cell = tbl.cell(0, c); fill(cell, NAVY); set_border(cell, NAVY, 0.75, ())
        write(cell, h.split("\n"), size=hs, color="FFFFFF", bold=True, align=PP_ALIGN.CENTER if c == 0 else PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE)
    k = 0
    for r, it in enumerate(items, 1):
        if it[0] == "sec":
            tbl.rows[r].height = I(0.42)
            tbl.cell(r, 0).merge(tbl.cell(r, len(widths) - 1))
            for c in range(len(widths)):
                cell = tbl.cell(r, c); fill(cell, PALE); set_border(cell, "9FB0D0", 1.0, ("B",))
            write(tbl.cell(r, 0), [it[1]], size=size, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
            k = 0
            continue
        cells = it[1]; tbl.rows[r].height = I(row_h(cells, widths, size))
        band = BAND if k % 2 == 0 else "FFFFFF"; k += 1
        for c, parts in enumerate(cells):
            cell = tbl.cell(r, c); fill(cell, band); set_border(cell, HAIR, 0.75, ("B",))
            if c == 0: write(cell, parts, size=size + 1, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
            elif len(widths) == 6 and c in (2, 4, 5): write(cell, parts, size=size, color=NAVY, bold=True, align=PP_ALIGN.CENTER if c == 2 else PP_ALIGN.LEFT)
            else: write(cell, parts, size=size - (0.5 if c == len(widths) - 1 or c == 3 else 0))


def title_slide2(prs, labels):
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
    for d, col in ((7.6, "E4EBF7"), (6.2, "D5DCEA"), (4.8, "C5D2EC")):
        shp(MSO_SHAPE.OVAL, 10.3 - d / 2, 3.75 - d / 2, d, d, None, col, 1.25)
    shp(MSO_SHAPE.OVAL, 8.95, 2.4, 2.7, 2.7, NAVY); shp(MSO_SHAPE.OVAL, 9.35, 2.8, 1.9, 1.9, "FFFFFF"); shp(MSO_SHAPE.OVAL, 9.75, 3.2, 1.1, 1.1, NAVY)
    shp(MSO_SHAPE.RECTANGLE, 0, 0, 0.35, 7.5, NAVY)
    def text(x, y, w, h, lines, size, color, bold=False, anchor=MSO_ANCHOR.TOP, spacing=None):
        tb = s.shapes.add_textbox(I(x), I(y), I(w), I(h)); tf = tb.text_frame; tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = anchor
        for i, line in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            if spacing: p.line_spacing = spacing
            r = p.add_run(); r.text = line; f = r.font; f.name = FONT; f.size = Pt(size); f.bold = bold; f.color.rgb = rgb(color)
    text(1.0, 1.0, 6, 0.3, ["СВОДНАЯ ПРЕЗЕНТАЦИЯ"], 13, ACC, bold=True)
    text(1.0, 1.55, 7.6, 2.4, ["Научные", "исследования"], 48, NAVY, bold=True, spacing=1.0)
    shp(MSO_SHAPE.RECTANGLE, 1.0, 3.85, 2.6, 0.09, NAVY); shp(MSO_SHAPE.RECTANGLE, 1.0, 3.88, 7.2, 0.025, HAIR)
    text(1.0, 4.25, 7.4, 1.0, ["Темы ИНИР на 2024–2026 гг.", "и НИР на 2027–2029 гг. по направлениям"], 20, INK, spacing=1.15)
    for i, (lab, n) in enumerate(labels):
        x = 1.0 + i * 3.7
        o = shp(MSO_SHAPE.ROUNDED_RECTANGLE, x, 5.75, 3.5, 0.7, PALE); o.adjustments[0] = 0.5
        text(x + 0.2, 5.75, 3.2, 0.7, [f"{lab}  ·  {n} {plural(n)}"], 14, NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)


def main(target_a, target_b, out):
    ti, hi_, it_i = load_inir("INIR_2024-2026.xlsx")
    hn, it_n = load_nir("NIR_2027-2029.xlsx")
    WI = [0.5, 3.9, 1.2, 4.3, 1.12, 1.11]
    WN = [0.55, 5.6, 2.2, 3.78]
    n_i = sum(1 for x in it_i if x[0] == "row"); n_n = sum(1 for x in it_n if x[0] == "row")
    prs = Presentation(); prs.slide_width, prs.slide_height = I(13.333), I(7.5)
    title_slide2(prs, [("ИНИР 2024–2026 гг.", n_i), ("НИР 2027–2029 гг.", n_n)])
    page = 1
    global BODY
    for head, sub, headers, widths, items, target in (("ИНИР 2024–2026 гг.", "Тематики ИНИР на период 2024–2026 гг.", hi_, WI, it_i, target_a),
                                                      ("НИР 2027–2029 гг.", "Темы НИР на период 2027–2029 гг. по направлениям", hn, WN, it_n, target_b)):
        size, slides = (choose_groups if head.startswith('НИР') else choose)(items, widths, target)
        print(head, "slides:", len(slides), "font:", size, [len(s) for s in slides])
        for i, part in enumerate(slides, 1):
            BODY = size; page += 1
            s = slide_base(prs, head, sub, i, len(slides), page)
            table(s, headers, widths, part, size)
    prs.save(out); print("saved", out)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
