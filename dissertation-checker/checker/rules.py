"""Правила пунктуации, оформления и типичных ошибок. Работают с текстом одного абзаца."""
from __future__ import annotations

import re
from typing import Callable, List

from .models import RawIssue

I = re.IGNORECASE
CYR = "А-Яа-яЁё"

# URL, e-mail, DOI заменяются пробелами той же длины, чтобы не ловить в них «ошибки»
_MASK_RE = re.compile(r"https?://\S+|www\.\S+|\b[\w.+-]+@[\w-]+\.[\w.-]+|\bdoi:\s*\S+", I)


def mask(text: str) -> str:
    return _MASK_RE.sub(lambda m: " " * len(m.group()), text)


ABBREV = {
    "г", "гг", "т", "д", "п", "е", "к", "др", "пр", "см", "рис", "табл", "им", "ул", "проф",
    "акад", "ст", "в", "вв", "тыс", "млн", "млрд", "руб", "коп", "ч", "мин", "сек", "мес",
    "пп", "гл", "разд", "прил", "док", "авт", "англ", "лат", "греч", "ред", "изд", "сб", "вып",
    "стр", "прим", "напр", "мм", "см", "кв", "куб", "обл", "ум", "тел", "корп", "доц", "канд",
    "докт", "н", "э", "нем", "фр", "ср", "ок", "букв", "т.п", "т.д", "т.е",
}

# --------------------------------------------------------------------------------------
# Вспомогательные
# --------------------------------------------------------------------------------------


def _issue(m_start: int, m_end: int, cat: str, sev: str, rule: str, msg: str, sug=None) -> RawIssue:
    return RawIssue(m_start, m_end, cat, sev, rule, msg, sug)


def _prev_word(text: str, pos: int) -> str:
    m = re.search(rf"([{CYR}A-Za-z0-9\-]+)\s*$", text[:pos])
    return m.group(1).lower() if m else ""


def _prev_char(text: str, pos: int) -> str:
    i = pos - 1
    while i >= 0 and text[i].isspace():
        i -= 1
    return text[i] if i >= 0 else ""


# --------------------------------------------------------------------------------------
# Оформление
# --------------------------------------------------------------------------------------


def rule_double_space(text, kind):
    out = []
    for m in re.finditer(r"(?<=\S) {2,}(?=\S)", text):
        out.append(_issue(m.start(), m.end(), "typography", "warning", "double_space",
                          "Лишний пробел: подряд несколько пробелов", " "))
    return out


def rule_space_before_punct(text, kind):
    out = []
    for m in re.finditer(r"(?<=[^\s(\[«]) +([,.;!?)\]»])", text):
        ch = m.group(1)
        # многоточие после пробела и «?!» допускаем только как ошибку, дальше без исключений
        out.append(_issue(m.start(), m.end(), "punctuation", "error", "space_before_punct",
                          f"Пробел перед знаком «{ch}» не нужен", ch))
    for m in re.finditer(r"(?<=\S) +(:)(?=\s*[А-Яа-яЁёA-Za-z])", text):
        out.append(_issue(m.start(), m.end(), "punctuation", "error", "space_before_colon",
                          "Пробел перед двоеточием не нужен", ":"))
    for m in re.finditer(r"([(\[«]) +(?=\S)", text):
        out.append(_issue(m.start(), m.end(), "typography", "warning", "space_after_open",
                          "Пробел после открывающей скобки или кавычки не нужен", m.group(1)))
    return out


def rule_no_space_after_punct(text, kind):
    out = []
    for m in re.finditer(rf"([,;!?])(?=[{CYR}A-Za-z])", text):
        out.append(_issue(m.start(), m.end() + 1, "typography", "error", "no_space_after_punct",
                          f"После знака «{m.group(1)}» нужен пробел", m.group(1) + " "))
    for m in re.finditer(rf"(?<=[а-яё]{{2}})\.(?=[А-ЯЁ][а-яё])", text):
        out.append(_issue(m.start(), m.end() + 1, "typography", "error", "no_space_after_dot",
                          "После точки нужен пробел", ". "))
    for m in re.finditer(rf"(?<=[а-яё]{{2}}):(?=[{CYR}])", text):
        out.append(_issue(m.start(), m.end() + 1, "typography", "error", "no_space_after_colon",
                          "После двоеточия нужен пробел", ": "))
    for m in re.finditer(rf"\)(?=[{CYR}]{{2}})", text):
        out.append(_issue(m.start(), m.end() + 1, "typography", "warning", "no_space_after_paren",
                          "После закрывающей скобки нужен пробел", ") "))
    return out


def rule_repeated_punct(text, kind):
    out = []
    for m in re.finditer(r",{2,}|;{2,}|::+|(?<![.\d])\.\.(?!\.)|,\s+,|;\s*,|,\s*;", text):
        out.append(_issue(m.start(), m.end(), "punctuation", "error", "repeated_punct",
                          "Повтор знаков препинания", m.group()[0]))
    return out


def rule_quotes(text, kind):
    out = []
    # прямые и «английские» кавычки
    for m in re.finditer(r"[\"“”„']", text):
        ch = m.group()
        if ch == "'" and not re.search(rf"[{CYR}]", text[max(0, m.start() - 1): m.end() + 1]):
            continue
        before = text[m.start() - 1] if m.start() else " "
        opening = ch in "“„" or (ch in "\"'" and (before.isspace() or before in "([«—–-"))
        if ch == "”":
            opening = False
        out.append(_issue(m.start(), m.end(), "typography", "warning", "quotes",
                          "В русском тексте принято использовать кавычки «ёлочки»", "«" if opening else "»"))
    # баланс «»
    depth = 0
    last_open = -1
    for i, ch in enumerate(text):
        if ch == "«":
            depth += 1
            last_open = i
        elif ch == "»":
            if depth == 0:
                out.append(_issue(i, i + 1, "punctuation", "error", "quote_unbalanced",
                                  "Закрывающая кавычка без открывающей"))
            else:
                depth -= 1
    if depth > 0 and last_open >= 0:
        out.append(_issue(last_open, last_open + 1, "punctuation", "error", "quote_unbalanced",
                          "Открывающая кавычка без закрывающей"))
    return out


def rule_hyphen_as_dash(text, kind):
    out = []
    for m in re.finditer(rf"(?<=[{CYR})\]»]) - (?=[{CYR}A-Za-z0-9(«\"])|(?<=[A-Za-z)\]»]) - (?=[{CYR}A-Za-z(«\"])", text):
        out.append(_issue(m.start(), m.end(), "typography", "warning", "hyphen_dash",
                          "Вместо дефиса между словами нужно тире (– или —)", " – "))
    return out


def rule_range_hyphen(text, kind):
    out = []
    for m in re.finditer(r"(?<![\w.,\-])(\d+(?:[.,]\d+)?)-(\d+(?:[.,]\d+)?)(?![\w\-]|[.,]\d)", text):
        # даты 12-05-2020, номера стандартов 7.0.11-2011
        if re.match(r"\d{1,2}-\d{1,2}-\d{2,4}", text[m.start():]):
            continue
        out.append(_issue(m.start(), m.end(), "typography", "info", "range_hyphen",
                          "Для диапазона чисел принято короткое тире: " + f"{m.group(1)}–{m.group(2)}",
                          f"{m.group(1)}–{m.group(2)}"))
    return out


def rule_brackets(text, kind):
    out = []
    body = re.sub(r"^\s*(?:\d+|[а-яa-z])\)", lambda m: " " * len(m.group()), text, flags=I)
    for open_, close in (("(", ")"), ("[", "]")):
        stack: List[int] = []
        for i, ch in enumerate(body):
            if ch == open_:
                stack.append(i)
            elif ch == close:
                if stack:
                    stack.pop()
                else:
                    out.append(_issue(i, i + 1, "punctuation", "error", "bracket_unbalanced",
                                      f"Закрывающая скобка «{close}» без открывающей"))
        for i in stack:
            out.append(_issue(i, i + 1, "punctuation", "error", "bracket_unbalanced",
                              f"Открывающая скобка «{open_}» без закрывающей"))
    return out


def rule_word_repeat(text, kind):
    out = []
    for m in re.finditer(rf"\b([{CYR}A-Za-z]{{2,}})\s+\1\b", text, I):
        out.append(_issue(m.start(), m.end(), "style", "warning", "word_repeat",
                          f"Повтор слова «{m.group(1)}»", m.group(1)))
    return out


def rule_sentence_start(text, kind):
    out = []
    for m in re.finditer(rf"([{CYR}A-Za-z0-9]+)([.!?])\s+([а-яё])", text):
        prev = m.group(1).lower()
        if len(prev) == 1 or prev in ABBREV or any(c.isdigit() for c in prev):
            continue
        # «т. е.», «и т. д.» — после точки идёт продолжение
        out.append(_issue(m.start(3), m.end(3), "punctuation", "warning", "sentence_start",
                          "Предложение должно начинаться с заглавной буквы", m.group(3).upper()))
    return out


def rule_mixed_script(text, kind):
    out = []
    lat2cyr = str.maketrans("aceopxyAEBCHKMOPTXaTy", "асеорхуАЕВСНКМОРТХаТу")
    for m in re.finditer(r"\b\w+\b", text):
        w = m.group()
        if re.search(r"\d", w) or "_" in w:
            continue
        has_cyr = bool(re.search(rf"[{CYR}]", w))
        has_lat = bool(re.search(r"[A-Za-z]", w))
        if has_cyr and has_lat:
            cyr_n = len(re.findall(rf"[{CYR}]", w))
            lat_n = len(re.findall(r"[A-Za-z]", w))
            sug = w.translate(lat2cyr) if cyr_n >= lat_n else None
            if sug and re.search(r"[A-Za-z]", sug):
                sug = None
            out.append(_issue(m.start(), m.end(), "spelling", "error", "mixed_script",
                              f"В слове «{w}» смешаны русские и латинские буквы"
                              + (f". Возможно: {sug}" if sug else ""), sug))
    return out


UNITS = r"мм|см|мкм|нм|дптр|мг|мл|кг|мин|сек|ч|лет|мес|дн|нед"


def rule_number_unit_space(text, kind):
    out = []
    for m in re.finditer(rf"(?<![\w.,])(\d+(?:[.,]\d+)?)({UNITS})(?![А-Яа-яЁёA-Za-z])", text):
        out.append(_issue(m.start(), m.end(), "typography", "warning", "number_unit",
                          "Между числом и единицей измерения ставится пробел", f"{m.group(1)} {m.group(2)}"))
    for m in re.finditer(r"(?<![\w.,])(\d+(?:[.,]\d+)?)%", text):
        out.append(_issue(m.start(), m.end(), "typography", "info", "percent_space",
                          "По ГОСТ между числом и знаком % ставится пробел: 5 %", f"{m.group(1)} %"))
    return out


def rule_decimal_point(text, kind):
    if kind == "heading":
        return []
    out = []
    for m in re.finditer(r"(?<![\w.])0\.\d+(?![\d.])", text):
        out.append(_issue(m.start(), m.end(), "typography", "info", "decimal_point",
                          "В русском тексте десятичная дробь пишется через запятую",
                          m.group().replace(".", ",")))
    return out


def rule_initials(text, kind):
    out = []
    for m in re.finditer(rf"\b[А-ЯЁ]\.(?:[А-ЯЁ]\.)?(?=[А-ЯЁ][а-яё]{{2,}})", text):
        out.append(_issue(m.start(), m.end(), "typography", "info", "initials_space",
                          "Между инициалами и фамилией нужен пробел", m.group() + " "))
    for m in re.finditer(r"\bт\.(?=[дпек]\.)", text):
        out.append(_issue(m.start(), m.end(), "typography", "info", "abbr_space",
                          "Сокращения пишутся с пробелом: т. д., т. е., т. п.", "т. "))
    for m in re.finditer(r"\bи\s+т\s+[дп]\b", text, I):
        out.append(_issue(m.start(), m.end(), "typography", "warning", "abbr_dots",
                          "Сокращение пишется с точками: и т. д., и т. п.", None))
    return out


# --------------------------------------------------------------------------------------
# Пунктуация
# --------------------------------------------------------------------------------------

INTRO_START = (
    "например|таким образом|кроме того|в частности|к сожалению|к счастью|как правило|"
    "по-видимому|итак|во-первых|во-вторых|в-третьих|в свою очередь|с одной стороны|"
    "с другой стороны|другими словами|иными словами|помимо этого|кроме этого|более того|"
    "как известно|как видно|как показано|безусловно|несомненно|разумеется|прежде всего|"
    "вместе с тем|тем не менее|следовательно|по нашему мнению|по мнению автора"
)
INTRO_MID = (
    "например|таким образом|кроме того|в частности|как правило|к сожалению|к счастью|"
    "во-первых|во-вторых|в-третьих|по-видимому|с одной стороны|с другой стороны|"
    "иными словами|другими словами|вместе с тем|тем не менее|в свою очередь"
)


def rule_intro_words(text, kind):
    out = []
    # в начале предложения запятая нужна после вводного слова
    for m in re.finditer(rf"(?:^|(?<=[.!?…]\s))({INTRO_START})(?=\s+[{CYR}A-Za-z])", text, I):
        out.append(_issue(m.start(1), m.end(1), "punctuation", "warning", "intro_start",
                          f"После вводного слова «{m.group(1)}» обычно нужна запятая", m.group(1) + ","))
    # в середине: запятая после слова
    for m in re.finditer(rf"(?<=,\s)({INTRO_MID})(?=\s+[{CYR}A-Za-z])", text, I):
        out.append(_issue(m.start(1), m.end(1), "punctuation", "warning", "intro_after",
                          f"После вводного слова «{m.group(1)}» нужна запятая", m.group(1) + ","))
    # в середине: нет запятых ни до, ни после
    for m in re.finditer(rf"(?<=[{CYR}0-9)])\s({INTRO_MID})(?=\s+[{CYR}])", text, I):
        out.append(_issue(m.start(1), m.end(1), "punctuation", "warning", "intro_mid",
                          f"Вводное слово «{m.group(1)}» выделяется запятыми", None))
    return out


CHTO_TRIGGERS = (
    "показано|установлено|доказано|известно|отмечено|выявлено|видно|следует|считается|оказалось|"
    "выяснилось|свидетельствует|подтверждает|указывает|показал[аио]?|показали|установил[аи]?|"
    "выявил[аи]?|отмечают|считают|полагают|предполагают|подчеркнем|отметим|заметим|убедились|"
    "выяснили|утверждают|утверждается|показывает|показывают|свидетельствуют|подтверждают|указывают|"
    "доказывает|доказывают|демонстрирует|демонстрируют|означает|означают|предполагается|полагаем|"
    "считаем|ясно|важно|необходимо|очевидно|вероятно|тот факт|факт"
)


def rule_comma_before_chto(text, kind):
    out = []
    for m in re.finditer(rf"\b({CHTO_TRIGGERS})\s+(что)\b", text, I):
        out.append(_issue(m.start(2) - 1, m.end(2), "punctuation", "warning", "comma_chto",
                          "Перед «что» нужна запятая", f"{m.group(1)}, что"))
    return out


COMPOUND_UNION = (
    "в связи с тем|благодаря тому|несмотря на то|вследствие того|ввиду того|после того|"
    "перед тем|с тех пор|тем более|по мере того|в результате того|в силу того|"
    "в зависимости от того|исходя из того|помимо того|кроме того|до того|о том|в том|"
    "от того|из того|к тому|на том|связано с тем|связан с тем|связана с тем|связаны с тем|"
    "обусловлено тем|объясняется тем"
)


def rule_comma_compound_union(text, kind):
    out = []
    for m in re.finditer(rf"\b({COMPOUND_UNION})\s+(что|как|чтобы)\b", text, I):
        out.append(_issue(m.start(2) - 1, m.end(2), "punctuation", "warning", "comma_union",
                          f"Перед «{m.group(2)}» после «{m.group(1)}» нужна запятая",
                          f"{m.group(1)}, {m.group(2)}"))
    return out


PREP = "в|на|с|со|из|от|по|при|для|к|ко|о|об|у|за|над|под|между|через|без|про|среди|вокруг|около|из-за"
KOTORY = "который|которая|которое|которые|которого|которому|которым|которой|которую|которых|которыми"
SKIP_BEFORE = {"и", "а", "но", "да", "или", "либо"}


def rule_comma_kotory(text, kind):
    out = []
    for m in re.finditer(rf"\b(?:(?:{PREP})\s+)?({KOTORY})\b", text, I):
        before = text[: m.start()].rstrip()
        if not before or before[-1] in ",;:(—–-.!?«\"":
            continue
        if _prev_word(text, m.start()) in SKIP_BEFORE:
            continue
        out.append(_issue(m.start(), m.end(), "punctuation", "warning", "comma_kotory",
                          "Перед придаточным с «который» обычно нужна запятая", None))
    return out


SUBORD = "если|когда|хотя|поскольку|потому что|так как|тогда как|причем|причём|пока"
SUBORD_SKIP = {
    "а", "и", "но", "да", "или", "либо", "то", "не", "что", "как", "же", "ни", "даже", "только",
    "особенно", "лишь", "именно", "тем", "тоже", "также", "ли", "уже", "ещё", "еще", "бы", "вот",
}


def rule_comma_subordinate(text, kind):
    out = []
    for m in re.finditer(rf"(?<=[{CYR}0-9)%])\s+({SUBORD})\b(?!\s+бы\b)", text, I):
        pw = _prev_word(text, m.start())
        if pw in SUBORD_SKIP:
            continue
        word = m.group(1)
        if word.lower() == "пока" and pw in {"до", "до тех", "тех"}:
            continue
        out.append(_issue(m.start(1), m.end(1), "punctuation", "warning", "comma_subordinate",
                          f"Перед «{word}» обычно нужна запятая", None))
    return out


def rule_comma_but(text, kind):
    out = []
    for m in re.finditer(rf"(?<=[{CYR}]{{3}})\s+(но|однако|а)\s+(?=[{CYR}])", text, I):
        word = m.group(1).lower()
        pw = _prev_word(text, m.start())
        if pw in SKIP_BEFORE or pw in {"не", "ни", "что", "как", "же"}:
            continue
        if word == "однако":
            continue  # «однако» может быть и вводным словом
        out.append(_issue(m.start(1), m.end(1), "punctuation", "warning", "comma_but",
                          f"Перед союзом «{m.group(1)}» нужна запятая", None))
    return out


def rule_tsya(text, kind):
    out = []
    for m in re.finditer(rf"\b(он|она|оно|они|это|который|которая|которое|которые|всё|все)\s+([{CYR}]+ться)\b", text, I):
        out.append(_issue(m.start(2), m.end(2), "spelling", "warning", "tsya_1",
                          "После местоимения глагол в 3-м лице пишется с «-тся»",
                          m.group(2)[:-4] + "тся"))
    for m in re.finditer(rf"\b(будет|может|должен|должна|должно|должны|можно|нужно|надо|чтобы|начал|начала|начали|"
                         rf"стал|стала|стали|следует|необходимо|позволяет|позволяют|удалось)\s+([{CYR}]+тся)\b", text, I):
        out.append(_issue(m.start(2), m.end(2), "spelling", "warning", "tsya_2",
                          "После этих слов глагол стоит в неопределённой форме: «-ться»",
                          m.group(2)[:-3] + "ться"))
    return out


# --------------------------------------------------------------------------------------
# Типичные ошибки и стиль
# --------------------------------------------------------------------------------------

COMMON = [
    (r"\bтоесть\b", "то есть", "error", "Пишется раздельно: «то есть»"),
    (r"\bв\s+тоже\s+время\b", "в то же время", "error", "Правильно: «в то же время»"),
    (r"\bне\s+смотря\s+на\b", "несмотря на", "error", "Предлог «несмотря на» пишется слитно"),
    (r"\bв\s+следствии\b", "вследствие", "warning", "Предлог «вследствие» пишется слитно и с «-е» на конце"),
    (r"\bв\s+последствии\b", "впоследствии", "warning", "Наречие «впоследствии» пишется слитно"),
    (r"\bиз\s+за\b", "из-за", "error", "Предлог «из-за» пишется через дефис"),
    (r"\bиз\s+под\b", "из-под", "error", "Предлог «из-под» пишется через дефис"),
    (r"\bв\s+течении\b", "в течение", "warning",
     "Предлог «в течение» (в течение недели) пишется с «-е». «В течении» — только про течение реки/болезни"),
    (r"\bна\s+подобии\b", "наподобие", "error", "Предлог «наподобие» пишется слитно"),
    (r"\bвообщем\b", "в общем", "error", "Правильно: «в общем»"),
    (r"\bпол\s+(года|часа|месяца|минуты|дня|секунды)\b", "пол…", "error", "Слова с «пол-» пишутся слитно: полгода, полчаса"),
    (r"\bболее\s+(лучше|хуже|меньше|больше)\b", "лучше / хуже", "error", "Двойная степень сравнения"),
    (r"\bсамый\s+наи\w+", "наи…", "error", "Двойная степень превосходной формы"),
    (r"\bболее\s+менее\b", "более или менее", "warning", "Правильно: «более или менее»"),
    (r"\bихн\w+", "их", "error", "Разговорная форма. Правильно: «их»"),
    (r"\bпериод\s+времени\b", "период", "info", "Плеоназм: период — это уже промежуток времени"),
    (r"\bсвой\s+собственн\w+|\bсвоими\s+собственными\b", "собственный", "info", "Плеоназм: «свой собственный»"),
    (r"\bв\s+виду\s+того\s+что\b", "ввиду того что", "warning", "Союз «ввиду того что» пишется слитно"),
    (r"\bпо\s+средствам\b", "посредством", "warning", "Если это предлог, он пишется слитно: «посредством»"),
    (r"\bа\s+так\s+же\b", "а также", "warning", "Союз «а также» пишется слитно"),
    (r"\bтак\s+же\s+как\s+и\b", "так же, как и", "warning", "Нужна запятая: «так же, как и»"),
]


def rule_common_errors(text, kind):
    out = []
    for pat, sug, sev, msg in COMMON:
        for m in re.finditer(pat, text, I):
            suggestion = sug
            if sug.startswith("пол"):
                suggestion = "пол" + m.group(1)
            elif sug in ("лучше / хуже", "наи…", "их"):
                suggestion = None
            out.append(_issue(m.start(), m.end(), "spelling" if sev == "error" else "style", sev,
                              "common", msg, suggestion))
    return out


ALL_RULES: List[Callable[[str, str], List[RawIssue]]] = [
    rule_double_space,
    rule_space_before_punct,
    rule_no_space_after_punct,
    rule_repeated_punct,
    rule_quotes,
    rule_hyphen_as_dash,
    rule_range_hyphen,
    rule_brackets,
    rule_word_repeat,
    rule_sentence_start,
    rule_mixed_script,
    rule_number_unit_space,
    rule_decimal_point,
    rule_initials,
    rule_intro_words,
    rule_comma_before_chto,
    rule_comma_compound_union,
    rule_comma_kotory,
    rule_comma_subordinate,
    rule_comma_but,
    rule_tsya,
    rule_common_errors,
]


def run_rules(text: str, kind: str = "body") -> List[RawIssue]:
    masked = mask(text)
    found: List[RawIssue] = []
    for rule in ALL_RULES:
        found.extend(rule(masked, kind))
    # убираем дубли
    seen = set()
    unique = []
    for it in found:
        key = (it.start, it.end, it.rule)
        if key not in seen:
            seen.add(key)
            unique.append(it)
    return unique
