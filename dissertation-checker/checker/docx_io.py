"""Чтение .docx и расстановка пометок: цветное выделение и комментарии Word."""
from __future__ import annotations

import copy
import re
from typing import Dict, List, Optional, Tuple

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from .engine import Para
from .models import CATEGORY_LABELS, SEVERITY_LABELS, Issue

HEADING_STYLE_RE = re.compile(r"^(heading|заголовок|title|название|subtitle|подзаголовок|toc|оглавление)", re.I)
LIST_STYLE_RE = re.compile(r"^(list|список)", re.I)
CAPTION_STYLE_RE = re.compile(r"^(caption|название объекта|подпись)", re.I)
BIBLIO_HEAD_RE = re.compile(
    r"^\s*(список\s+(использованн\w+\s+)?(литератур\w+|источник\w+)|библиограф\w+|литература|references)\s*$", re.I
)
APPENDIX_HEAD_RE = re.compile(r"^\s*(приложени\w+|заключени\w+|введени\w+|глава|оглавление|содержание)", re.I)

HIGHLIGHT = {
    "spelling": WD_COLOR_INDEX.YELLOW,
    "punctuation": WD_COLOR_INDEX.TURQUOISE,
    "typography": WD_COLOR_INDEX.BRIGHT_GREEN,
    "style": WD_COLOR_INDEX.PINK,
}
# порядок наложения: сверху остаётся то, что идёт позже
LAYER_ORDER = ["style", "typography", "punctuation", "spelling"]

SIMPLE_RUN_TAGS = {"rPr", "t", "tab", "br", "cr", "noBreakHyphen"}


def _run_text(paragraph: Paragraph) -> str:
    return "".join(r.text for r in paragraph.runs)


def _iter_block_paragraphs(parent_element, parent):
    """Абзацы в порядке следования в документе, включая таблицы."""
    for child in parent_element.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            yield Paragraph(child, parent), False
        elif tag == "tbl":
            table = Table(child, parent)
            for row in table.rows:
                seen = set()
                for cell in row.cells:
                    if id(cell._tc) in seen:
                        continue
                    seen.add(id(cell._tc))
                    for p, _ in _iter_block_paragraphs(cell._tc, cell):
                        yield p, True


def load_docx(path: str) -> Tuple["Document", List[Paragraph], List[Para]]:
    doc = Document(path)
    refs: List[Paragraph] = []
    paras: List[Para] = []
    in_biblio = False
    for p, in_table in _iter_block_paragraphs(doc.element.body, doc):
        text = _run_text(p)
        style = (p.style.name if p.style is not None else "") or ""
        kind = "body"
        if HEADING_STYLE_RE.match(style) or (text.strip() and len(text) < 90 and BIBLIO_HEAD_RE.match(text)):
            kind = "heading"
        elif CAPTION_STYLE_RE.match(style):
            kind = "caption"
        elif LIST_STYLE_RE.match(style):
            kind = "list"
        elif in_table:
            kind = "table"
        if kind == "heading":
            if BIBLIO_HEAD_RE.match(text):
                in_biblio = True
            elif in_biblio and (APPENDIX_HEAD_RE.match(text) or HEADING_STYLE_RE.match(style)):
                in_biblio = False
        elif in_biblio and text.strip():
            kind = "bibliography"
        refs.append(p)
        paras.append(Para(text, kind))
    return doc, refs, paras


# --------------------------------------------------------------------------------------
# Разделение прогонов и выделение
# --------------------------------------------------------------------------------------


def _is_simple(run: Run) -> bool:
    return all(c.tag.rsplit("}", 1)[-1] in SIMPLE_RUN_TAGS for c in run._r.iterchildren())


def _split_run(run: Run, pos: int) -> None:
    text = run.text
    if pos <= 0 or pos >= len(text) or not _is_simple(run):
        return
    new_r = copy.deepcopy(run._r)
    run._r.addnext(new_r)
    new_run = Run(new_r, run._parent)
    run.text = text[:pos]
    new_run.text = text[pos:]


def _split_at(paragraph: Paragraph, pos: int) -> None:
    acc = 0
    for run in paragraph.runs:
        n = len(run.text)
        if acc < pos < acc + n:
            _split_run(run, pos - acc)
            return
        acc += n


def _runs_in(paragraph: Paragraph, start: int, end: int) -> List[Run]:
    out: List[Run] = []
    acc = 0
    for run in paragraph.runs:
        n = len(run.text)
        if n and acc < end and acc + n > start:
            out.append(run)
        acc += n
    return out


def _comment_text(it: Issue) -> str:
    head = f"{CATEGORY_LABELS.get(it.category, it.category)} ({SEVERITY_LABELS.get(it.severity, it.severity)}): "
    text = head + it.message
    if it.suggestion and it.suggestion not in it.message:
        text += f". Предложение: {it.suggestion}"
    return text


def annotate(
    doc: "Document",
    refs: List[Paragraph],
    issues: List[Issue],
    highlight: bool = True,
    comments: bool = True,
    author: str = "Проверка текста",
) -> int:
    by_para: Dict[int, List[Issue]] = {}
    for it in issues:
        by_para.setdefault(it.para_idx, []).append(it)

    marked = 0
    for idx, items in by_para.items():
        paragraph = refs[idx]
        items.sort(key=lambda i: (LAYER_ORDER.index(i.category) if i.category in LAYER_ORDER else 0, i.start))
        for it in items:
            if it.end <= it.start:
                continue
            _split_at(paragraph, it.start)
            _split_at(paragraph, it.end)
            runs = _runs_in(paragraph, it.start, it.end)
            if not runs:
                continue
            if highlight:
                for r in runs:
                    r.font.highlight_color = HIGHLIGHT.get(it.category, WD_COLOR_INDEX.YELLOW)
            if comments:
                try:
                    doc.add_comment(runs=[runs[0], runs[-1]], text=_comment_text(it),
                                    author=author, initials="ПР")
                except Exception:
                    pass
            marked += 1
    return marked


def add_legend_note(doc: "Document") -> None:
    """Ничего не добавляем в текст диссертации: легенда лежит в отчёте."""
    return None
