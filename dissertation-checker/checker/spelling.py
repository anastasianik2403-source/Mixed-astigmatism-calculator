"""Орфографический контроль на основе морфологического словаря pymorphy3."""
from __future__ import annotations

import os
import re
from collections import Counter
from typing import Iterable, List, Optional, Tuple

import pymorphy3

from .models import RawIssue

WORD_RE = re.compile(r"[А-Яа-яЁё]+(?:-[А-Яа-яЁё]+)*")
ALPHABET = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
SENTENCE_START_CHARS = set(".!?…:;«\"“(—–")

# Части через дефис, которые сами по себе словами не являются.
HYPHEN_PARTS_OK = {
    "то", "либо", "нибудь", "таки", "ка", "де", "ж", "же", "с", "тка", "кась",
    "ся", "ти", "тоже", "бы", "ли",
}


def _stem(word: str) -> str:
    """Основа для слов из пользовательского словаря (принимаем любые окончания)."""
    w = word.lower()
    for tail in ("ый", "ий", "ой", "ия", "ие"):
        if w.endswith(tail) and len(w) - 2 >= 4:
            return w[:-2]
    if w[-1] in "аяеоуюыиьй" and len(w) - 1 >= 4:
        return w[:-1]
    return w


class SpellChecker:
    def __init__(self, extra_words: Optional[Iterable[str]] = None, data_dir: Optional[str] = None):
        self.morph = pymorphy3.MorphAnalyzer()
        self._known_cache: dict[str, bool] = {}
        self.stems: set[str] = set()
        self.exact: set[str] = set()
        data_dir = data_dir or os.path.join(os.path.dirname(__file__), "data")
        self.load_words_file(os.path.join(data_dir, "medical_terms.txt"))
        for w in extra_words or ():
            self.add_word(w)

    # ---- пользовательский словарь -------------------------------------------------
    def load_words_file(self, path: str) -> int:
        n = 0
        if not os.path.exists(path):
            return 0
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    self.add_word(line)
                    n += 1
        return n

    def add_word(self, word: str) -> None:
        word = word.strip().lower()
        if not word:
            return
        self.exact.add(word)
        if len(word) >= 5:
            self.stems.add(_stem(word))
        self._known_cache.pop(word, None)

    # ---- проверка слова -----------------------------------------------------------
    def _plain_known(self, w: str) -> bool:
        if w in self.exact:
            return True
        for s in self.stems:
            if w.startswith(s) and len(w) - len(s) <= 6:
                return True
        return self.morph.word_is_known(w)

    def is_known(self, word: str) -> bool:
        w = word.lower()
        cached = self._known_cache.get(w)
        if cached is not None:
            return cached
        result = self._is_known_uncached(w)
        self._known_cache[w] = result
        return result

    def _is_known_uncached(self, w: str) -> bool:
        if self._plain_known(w):
            return True
        if "-" not in w:
            return False
        parts = w.split("-")
        for i, p in enumerate(parts):
            if not p or p in HYPHEN_PARTS_OK:
                continue
            if self._plain_known(p):
                continue
            # «лазерно-индуцированный»: первая часть — основа прилагательного на -о
            if i < len(parts) - 1 and p.endswith("о") and len(p) > 3:
                base = p[:-1]
                if any(self._plain_known(base + e) for e in ("ый", "ий", "ой")):
                    continue
            return False
        return True

    # ---- подсказки ----------------------------------------------------------------
    def suggest(self, word: str, limit: int = 3) -> List[str]:
        w = word.lower()
        if len(w) < 3 or len(w) > 25 or "-" in w:
            return []
        splits = [(w[:i], w[i:]) for i in range(len(w) + 1)]
        cands = set()
        for a, b in splits:
            if b:
                cands.add(a + b[1:])
            if len(b) > 1:
                cands.add(a + b[1] + b[0] + b[2:])
            if b:
                for c in ALPHABET:
                    cands.add(a + c + b[1:])
            for c in ALPHABET:
                cands.add(a + c + b)
        cands.discard(w)
        good: List[Tuple[float, str]] = []
        for c in cands:
            if len(c) < 2 or not self.morph.word_is_known(c):
                continue
            score = max(p.score for p in self.morph.parse(c))
            bonus = 0.5 if c[0] == w[0] else 0.0
            good.append((score + bonus, c))
        good.sort(key=lambda t: (-t[0], t[1]))
        out = [c for _, c in good[:limit]]
        if word[:1].isupper():
            out = [c.capitalize() for c in out]
        return out


def iter_words(text: str):
    for m in WORD_RE.finditer(text):
        yield m


def is_sentence_start(text: str, pos: int) -> bool:
    i = pos - 1
    while i >= 0 and text[i].isspace():
        i -= 1
    return i < 0 or text[i] in SENTENCE_START_CHARS


def unknown_words(spell: SpellChecker, text: str):
    """Возвращает список (начало, конец, слово) для слов, которых нет в словаре."""
    result = []
    for m in iter_words(text):
        word = m.group()
        if len(word) <= 2:
            continue
        # часть слова, смешанного с латиницей или цифрами: его ловят другие правила
        before = text[m.start() - 1] if m.start() else " "
        after = text[m.end()] if m.end() < len(text) else " "
        if re.match(r"[A-Za-z0-9]", before) or re.match(r"[A-Za-z0-9]", after):
            continue
        # аббревиатуры, Имена и Термины с заглавной в середине предложения не проверяем
        if word.isupper():
            continue
        if word[0].isupper() and not is_sentence_start(text, m.start()):
            continue
        if any(ch.isupper() for ch in word[1:]) and "-" not in word:
            continue
        if not spell.is_known(word):
            result.append((m.start(), m.end(), word))
    return result


def build_spelling_issues(
    spell: SpellChecker,
    text: str,
    freq: Counter,
    term_threshold: int,
    strict: bool = False,
) -> List[RawIssue]:
    issues: List[RawIssue] = []
    for s, e, word in unknown_words(spell, text):
        low = word.lower()
        if not strict and freq[low] >= term_threshold:
            # слово повторяется много раз, скорее всего, это термин: в текст не выносим,
            # в отчёте оно попадёт в «возможные термины»
            continue
        sug = spell.suggest(word)
        msg = f"Слово «{word}» не найдено в словаре"
        if sug:
            msg += ". Возможно: " + ", ".join(sug)
        issues.append(RawIssue(s, e, "spelling", "error", "spell", msg, sug[0] if sug else None))
    return issues
