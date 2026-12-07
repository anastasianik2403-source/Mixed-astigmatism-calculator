"""Проверка диссертации: орфография, пунктуация, оформление.

Запуск без аргументов открывает окно. Из командной строки:
    python main.py диссертация.docx
    python main.py диссертация.docx --strict --no-comments
"""
import argparse
import os
import sys

from checker.models import CATEGORY_LABELS
from checker.runner import DEFAULT_WORDS_FILE, RunOptions, run_file


def cli(argv):
    ap = argparse.ArgumentParser(description="Проверка орфографии и пунктуации в диссертации")
    ap.add_argument("file", help="файл .docx (или .txt)")
    ap.add_argument("-o", "--output", help="куда сохранить размеченный документ")
    ap.add_argument("--words", default=DEFAULT_WORDS_FILE, help="файл со своими словами (по одному в строке)")
    ap.add_argument("--no-comments", action="store_true", help="не добавлять комментарии Word")
    ap.add_argument("--no-highlight", action="store_true", help="не выделять цветом")
    ap.add_argument("--strict", action="store_true",
                    help="выделять все незнакомые слова, даже если они часто повторяются")
    ap.add_argument("--threshold", type=int, default=3,
                    help="сколько раз должно повториться незнакомое слово, чтобы считаться термином (по умолчанию 3)")
    a = ap.parse_args(argv)

    if not os.path.exists(a.file):
        sys.exit(f"Файл не найден: {a.file}")
    opts = RunOptions(highlight=not a.no_highlight, comments=not a.no_comments, strict=a.strict,
                      term_threshold=a.threshold, words_file=a.words, output=a.output)
    out = run_file(a.file, opts)
    counts = out.result.counts()
    print()
    print("Готово.")
    for c, label in CATEGORY_LABELS.items():
        print(f"  {label}: {counts.get(c, 0)}")
    if out.annotated_path:
        print(f"Документ с пометками: {out.annotated_path}")
    print(f"Отчёт: {out.report_path}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        cli(sys.argv[1:])
    else:
        from gui import run_gui
        run_gui()
