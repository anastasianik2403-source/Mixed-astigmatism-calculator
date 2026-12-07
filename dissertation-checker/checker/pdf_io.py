"""Чтение текста из PDF (только PDF с текстовым слоем, не сканы)."""
from __future__ import annotations

import re
import statistics
from typing import List

from .engine import Para

END_MARKS = ".!?…:;»\")"
HEADING_RE = re.compile(r"^\s*(\d+(\.\d+)*\.?\s+[А-ЯЁA-Z]|глава\s|введение|заключение|список\s|приложение|оглавление|содержание)", re.I)
BIBLIO_HEAD_RE = re.compile(
    r"^\s*(список\s+(использованн\w+\s+)?(литератур\w+|источник\w+)|библиограф\w+|литература|references)\s*$", re.I
)


class ScannedPdfError(Exception):
    pass


def _page_paragraphs(lines: List[str]) -> List[str]:
    lines = [l.strip() for l in lines]
    lens = [len(l) for l in lines if len(l) > 20]
    full = statistics.median(lens) if lens else 80
    out: List[str] = []
    cur = ""
    for l in lines:
        if not l:
            # пустая строка: абзац закончился, только если фраза закончена
            if cur and cur[-1] in END_MARKS:
                out.append(cur)
                cur = ""
            continue
        if re.fullmatch(r"\d{1,4}", l):   # номер страницы
            continue
        if not cur:
            cur = l
            continue
        prev_short = len(cur.split("\n")[-1]) < 0.75 * full
        new_par = cur[-1] in END_MARKS and (prev_short or l[0] in "–—-•" or HEADING_RE.match(l))
        if HEADING_RE.match(cur) and len(cur) < 90 and cur[-1] not in ".,;":
            new_par = True
        if new_par:
            out.append(cur)
            cur = l
        elif cur.endswith("-") and l[:1].islower():     # перенос слова
            cur = cur[:-1] + l
        else:
            cur += " " + l
    if cur:
        out.append(cur)
    return out


def _page_texts(path: str) -> List[str]:
    try:
        from pdfminer.high_level import extract_text
        return (extract_text(path) or "").split("\f")
    except ImportError:
        from pypdf import PdfReader
        return [(pg.extract_text() or "") for pg in PdfReader(path).pages]


def load_pdf(path: str) -> List[Para]:
    paras: List[Para] = []
    chars = 0
    in_biblio = False
    for text in _page_texts(path):
        chars += len(text.strip())
        for t in _page_paragraphs(text.split("\n")):
            kind = "body"
            if BIBLIO_HEAD_RE.match(t):
                kind, in_biblio = "heading", True
            elif len(t) < 90 and HEADING_RE.match(t) and t[-1] not in ".,;":
                kind = "heading"
                in_biblio = in_biblio and not re.match(r"^\s*(приложение|глава)", t, re.I)
            elif in_biblio:
                kind = "bibliography"
            paras.append(Para(t, kind))
    if chars < 50:
        raise ScannedPdfError(
            "В этом PDF нет текста (это, скорее всего, скан). Проверить можно только PDF, в котором текст "
            "выделяется мышью. Сохраните работу из Word в PDF или распознайте скан (OCR).")
    return paras
