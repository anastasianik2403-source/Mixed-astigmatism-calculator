"""Движок: собирает все проверки по абзацам документа."""
from __future__ import annotations

import os
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional

from .models import Issue, RawIssue
from .rules import mask, run_rules
from .spelling import SpellChecker, build_spelling_issues, unknown_words


@dataclass
class Para:
    text: str
    kind: str = "body"   # body | heading | list | caption | table | bibliography


@dataclass
class CheckResult:
    issues: List[Issue] = field(default_factory=list)
    term_candidates: List[tuple] = field(default_factory=list)   # (слово, число вхождений, подсказки)
    paragraphs_checked: int = 0
    words_total: int = 0

    def by_paragraph(self) -> Dict[int, List[Issue]]:
        d: Dict[int, List[Issue]] = defaultdict(list)
        for it in self.issues:
            d[it.para_idx].append(it)
        return d

    def counts(self) -> Counter:
        return Counter(it.category for it in self.issues)


class Checker:
    def __init__(
        self,
        extra_words: Optional[Iterable[str]] = None,
        words_file: Optional[str] = None,
        term_threshold: int = 3,
        strict: bool = False,
        check_end_period: bool = True,
    ):
        self.spell = SpellChecker(extra_words)
        if words_file and os.path.exists(words_file):
            self.spell.load_words_file(words_file)
        self.term_threshold = term_threshold
        self.strict = strict
        self.check_end_period = check_end_period

    # ------------------------------------------------------------------------------
    def check(self, paragraphs: List[Para]) -> CheckResult:
        res = CheckResult()

        # 1-й проход: считаем, сколько раз встречается каждое незнакомое слово
        freq: Counter = Counter()
        for p in paragraphs:
            if p.kind == "bibliography":
                continue
            masked = mask(p.text)
            for _, _, w in unknown_words(self.spell, masked):
                freq[w.lower()] += 1
            res.words_total += len(masked.split())

        # 2-й проход: замечания
        for idx, p in enumerate(paragraphs):
            text = p.text
            if not text.strip():
                continue
            res.paragraphs_checked += 1
            raw: List[RawIssue] = []
            masked = mask(text)

            if p.kind == "bibliography":
                # в списке литературы проверяем только оформление знаков, не слова
                raw.extend(r for r in run_rules(text, p.kind)
                           if r.category in ("typography", "punctuation")
                           and r.rule in {"double_space", "space_before_punct", "repeated_punct",
                                          "bracket_unbalanced", "no_space_after_punct"})
            else:
                raw.extend(run_rules(text, p.kind))
                raw.extend(build_spelling_issues(self.spell, masked, freq, self.term_threshold, self.strict))
                if self.check_end_period and p.kind == "body":
                    raw.extend(self._end_period(text))

            for r in raw:
                res.issues.append(Issue(
                    start=r.start, end=r.end, category=r.category, severity=r.severity,
                    rule=r.rule, message=r.message, suggestion=r.suggestion,
                    para_idx=idx, fragment=text[r.start:r.end],
                ))

        # орфографическое «слово не найдено» не дублируем, если на том же слове есть более точное замечание
        precise = {(i.para_idx, i.start, i.end) for i in res.issues if i.category == "spelling" and i.rule != "spell"}
        res.issues = [i for i in res.issues
                      if not (i.rule == "spell" and (i.para_idx, i.start, i.end) in precise)]
        res.issues.sort(key=lambda i: (i.para_idx, i.start))

        # кандидаты в термины: незнакомые слова, которые повторяются
        if not self.strict:
            for w, n in freq.most_common():
                if n >= self.term_threshold:
                    res.term_candidates.append((w, n, self.spell.suggest(w, 2)))
        return res

    # ------------------------------------------------------------------------------
    @staticmethod
    def _end_period(text: str) -> List[RawIssue]:
        stripped = text.rstrip()
        if len(stripped) < 120:
            return []
        if stripped[-1] in ".!?…:;)»\"”]":
            return []
        n = len(stripped)
        return [RawIssue(n - 1, n, "punctuation", "info", "end_period",
                         "В конце абзаца нет знака препинания (проверьте, не пропущена ли точка)",
                         stripped[-1] + ".")]

    def check_text(self, text: str) -> CheckResult:
        """Проверка простого текста: абзацы разделяются переводом строки."""
        return self.check([Para(t) for t in text.split("\n")])
