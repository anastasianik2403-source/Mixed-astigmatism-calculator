"""HTML-отчёт со списком замечаний."""
from __future__ import annotations

import html
from collections import Counter
from datetime import datetime
from typing import List

from .engine import CheckResult, Para
from .models import CATEGORY_LABELS, SEVERITY_LABELS

COLORS = {
    "spelling": "#ffe94d",
    "punctuation": "#6fe3e3",
    "typography": "#7be07b",
    "style": "#ffa6d2",
}


def _mark(text: str, start: int, end: int, category: str, title: str = "") -> str:
    mid = html.escape(text[start:end]) or "&nbsp;"
    t = f' title="{html.escape(title)}"' if title else ""
    return f'<mark style="background:{COLORS.get(category, "#ffb703")}"{t}>{mid}</mark>'


def _context(text: str, start: int, end: int, category: str = "spelling", width: int = 60) -> str:
    a = max(0, start - width)
    b = min(len(text), end + width)
    left = html.escape(text[a:start])
    right = html.escape(text[end:b])
    return f'{"…" if a else ""}{left}{_mark(text, start, end, category)}{right}{"…" if b < len(text) else ""}'


def _marked_paragraph(text: str, issues) -> str:
    """Абзац целиком, ошибки закрашены цветом своей категории."""
    out, pos = [], 0
    for it in sorted(issues, key=lambda i: (i.start, i.end)):
        if it.start < pos:   # перекрытие: оставляем более раннюю пометку
            continue
        out.append(html.escape(text[pos:it.start]))
        out.append(_mark(text, it.start, it.end, it.category, it.message))
        pos = max(it.end, it.start)
    out.append(html.escape(text[pos:]))
    return "".join(out)


def _full_text(paragraphs: List[Para], res: CheckResult) -> str:
    by = res.by_paragraph()
    parts = []
    for idx, p in enumerate(paragraphs):
        if not p.text.strip():
            continue
        cls = "h" if p.kind == "heading" else ""
        parts.append(f'<p class="{cls}"><span class="n">{idx + 1}</span>{_marked_paragraph(p.text, by.get(idx, []))}</p>')
    return "".join(parts)


def build_report(file_name: str, paragraphs: List[Para], res: CheckResult) -> str:
    counts = Counter(it.category for it in res.issues)
    total = len(res.issues)
    now = datetime.now().strftime("%d.%m.%Y %H:%M")

    cards = "".join(
        f'<div class="card" style="border-top:6px solid {COLORS[c]}"><b>{counts.get(c, 0)}</b>'
        f"<span>{CATEGORY_LABELS[c]}</span></div>"
        for c in ("spelling", "punctuation", "typography", "style")
    )

    rows = []
    for n, it in enumerate(res.issues, 1):
        text = paragraphs[it.para_idx].text
        sug = html.escape(it.suggestion) if it.suggestion else ""
        rows.append(
            f'<tr data-cat="{it.category}"><td>{n}</td>'
            f'<td><span class="tag" style="background:{COLORS[it.category]}">{CATEGORY_LABELS[it.category]}</span>'
            f'<div class="sev">{SEVERITY_LABELS[it.severity]}</div></td>'
            f"<td>{it.para_idx + 1}</td>"
            f"<td>{_context(text, it.start, it.end, it.category)}</td>"
            f"<td>{html.escape(it.message)}</td>"
            f"<td><b>{sug}</b></td></tr>"
        )

    terms = ""
    if res.term_candidates:
        items = "".join(
            f"<tr><td>{html.escape(w)}</td><td>{n}</td><td>{html.escape(', '.join(s)) if s else ''}</td></tr>"
            for w, n, s in res.term_candidates
        )
        terms = f"""
<h2>Возможные термины ({len(res.term_candidates)})</h2>
<p>Эти слова программа не нашла в словаре, но они повторяются несколько раз, поэтому их, скорее всего, нужно
считать терминами и в тексте работы они не выделены. Если какое-то слово на самом деле написано с ошибкой,
исправьте его. Правильные слова добавьте в файл <code>my_words.txt</code>, и в следующий раз программа
их пропустит.</p>
<table><tr><th>Слово</th><th>Раз в тексте</th><th>Похожие слова из словаря</th></tr>{items}</table>"""

    return f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><title>Отчёт о проверке: {html.escape(file_name)}</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;margin:0;background:#f3f6fa;color:#14213d}}
main{{max-width:1200px;margin:0 auto;padding:24px 20px 60px}}
h1{{font-size:26px;margin:0 0 4px}} h2{{margin-top:36px}}
.sub{{color:#506080;margin-bottom:20px}}
.cards{{display:flex;gap:14px;flex-wrap:wrap;margin:18px 0}}
.card{{background:#fff;border-radius:10px;padding:14px 20px;min-width:140px;display:flex;flex-direction:column;box-shadow:0 1px 3px #0002}}
.card b{{font-size:30px}} .card span{{color:#506080}}
table{{border-collapse:collapse;width:100%;background:#fff;box-shadow:0 1px 3px #0002;font-size:14px}}
th,td{{border-bottom:1px solid #dde4ee;padding:8px 10px;text-align:left;vertical-align:top}}
th{{background:#e8eef7;position:sticky;top:0}}
mark{{padding:0 2px;border-radius:3px;color:#000}}
.full p{{margin:0 0 10px;line-height:1.6;background:#fff;padding:8px 12px;border-radius:8px}}
.full p.h{{font-weight:700}} .full .n{{color:#9aa7bd;font-size:11px;margin-right:8px}}
.tag{{padding:2px 8px;border-radius:10px;font-size:12px;white-space:nowrap}}
.sev{{font-size:12px;color:#506080;margin-top:3px}}
.filters{{margin:10px 0}} .filters label{{margin-right:14px;cursor:pointer}}
code{{background:#e8eef7;padding:1px 5px;border-radius:4px}}
</style></head><body><main>
<h1>Отчёт о проверке</h1>
<div class="sub">{html.escape(file_name)} · {now} · проверено абзацев: {res.paragraphs_checked} · замечаний: {total}</div>
<div class="cards">{cards}</div>
<p><b>Цвета выделения:</b>
<span class="tag" style="background:{COLORS['spelling']}">жёлтый — орфография</span>
<span class="tag" style="background:{COLORS['punctuation']}">бирюзовый — пунктуация</span>
<span class="tag" style="background:{COLORS['typography']}">зелёный — оформление</span>
<span class="tag" style="background:{COLORS['style']}">розовый — стиль</span></p>
<p>Программа ищет подозрительные места и подсказывает, но она не заменяет корректора.
Пометки «Проверьте» означают, что решение за вами. «Ошибка» — это то, что почти всегда нужно исправить.</p>
<div class="filters">Показывать:
{"".join(f'<label><input type="checkbox" checked data-f="{c}"> {CATEGORY_LABELS[c]}</label>' for c in CATEGORY_LABELS)}</div>
<table id="t"><tr><th>№</th><th>Тип</th><th>Абзац</th><th>Фрагмент</th><th>Что не так</th><th>Предложение</th></tr>
{"".join(rows)}</table>
{terms}
<h2>Весь текст с пометками</h2>
<p>Наведите курсор на закрашенное место, чтобы увидеть пояснение.</p>
<div class="full">{_full_text(paragraphs, res)}</div>
</main>
<script>
document.querySelectorAll('[data-f]').forEach(function(cb){{cb.addEventListener('change',function(){{
 document.querySelectorAll('#t tr[data-cat="'+cb.dataset.f+'"]').forEach(function(tr){{tr.style.display=cb.checked?'':'none'}});}});}});
</script></body></html>"""
