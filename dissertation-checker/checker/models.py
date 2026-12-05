from dataclasses import dataclass
from typing import Optional

# Категории замечаний. Ключ используется в коде, подпись показывается пользователю.
CATEGORY_LABELS = {
    "spelling": "Орфография",
    "punctuation": "Пунктуация",
    "typography": "Оформление",
    "style": "Стиль",
}

SEVERITY_LABELS = {
    "error": "Ошибка",
    "warning": "Проверьте",
    "info": "Совет",
}


@dataclass
class RawIssue:
    """Замечание внутри одного абзаца (позиции относительно текста абзаца)."""
    start: int
    end: int
    category: str
    severity: str
    rule: str
    message: str
    suggestion: Optional[str] = None


@dataclass
class Issue(RawIssue):
    """Замечание с привязкой к абзацу документа."""
    para_idx: int = 0
    fragment: str = ""
