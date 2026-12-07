"""Общая функция «проверить файл», которой пользуются и командная строка, и окно."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Callable, List, Optional

from .engine import Checker, CheckResult, Para
from .report import build_report

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_WORDS_FILE = os.path.join(APP_DIR, "my_words.txt")


@dataclass
class RunOptions:
    highlight: bool = True
    comments: bool = True
    strict: bool = False
    term_threshold: int = 3
    words_file: Optional[str] = DEFAULT_WORDS_FILE
    output: Optional[str] = None


@dataclass
class RunOutput:
    result: CheckResult
    annotated_path: Optional[str]
    report_path: str
    marked: int


def run_file(path: str, opts: RunOptions, log: Callable[[str], None] = print) -> RunOutput:
    ext = os.path.splitext(path)[1].lower()
    base = os.path.splitext(path)[0]
    log("Загружаю словари…")
    checker = Checker(words_file=opts.words_file, term_threshold=opts.term_threshold, strict=opts.strict)

    annotated: Optional[str] = None
    marked = 0
    if ext == ".docx":
        from .docx_io import annotate, load_docx
        log("Читаю документ…")
        doc, refs, paras = load_docx(path)
        log(f"Абзацев: {len(paras)}. Проверяю…")
        res = checker.check(paras)
        log(f"Найдено замечаний: {len(res.issues)}. Помечаю в документе…")
        marked = annotate(doc, refs, res.issues, highlight=opts.highlight, comments=opts.comments)
        annotated = opts.output or f"{base}_проверено.docx"
        doc.save(annotated)
    elif ext in (".txt", ".md"):
        with open(path, encoding="utf-8-sig") as f:
            paras = [Para(t) for t in f.read().split("\n")]
        log(f"Строк: {len(paras)}. Проверяю…")
        res = checker.check(paras)
    elif ext == ".pdf":
        from .pdf_io import ScannedPdfError, load_pdf
        log("Читаю PDF…")
        try:
            paras = load_pdf(path)
        except ScannedPdfError as e:
            raise SystemExit(str(e))
        log(f"Абзацев: {len(paras)}. Проверяю…")
        res = checker.check(paras)
        log("Для PDF пометки собираются в отчёте (раздел «Весь текст с пометками»), сам PDF не меняется.")
    elif ext == ".doc":
        raise SystemExit("Старый формат .doc не поддерживается. Откройте файл в Word и сохраните как .docx.")
    else:
        raise SystemExit(f"Формат {ext or '(без расширения)'} не поддерживается. Используйте .docx, .pdf или .txt.")

    report_path = f"{base}_отчёт.html"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(build_report(os.path.basename(path), paras, res))
    return RunOutput(res, annotated, report_path, marked)
