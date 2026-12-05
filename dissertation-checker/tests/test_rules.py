import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from checker.engine import Checker
from checker.rules import run_rules

CHECKER = Checker()


def rules(text, kind="body"):
    return {i.rule for i in run_rules(text, kind)}


def test_clean_text_has_no_issues():
    text = ("Известно, что смешанный астигматизм характеризуется сочетанием миопии и гиперметропии. "
            "Острота зрения составила 0,9 ± 0,1 (p < 0,05). Результат, который мы получили, лучше ожидаемого.")
    assert CHECKER.check_text(text).issues == []


def test_spaces_and_punctuation():
    r = rules("Слово ,другое  слово.Новое предложение (  скобка ).")
    assert {"space_before_punct", "no_space_after_punct", "double_space", "no_space_after_dot"} <= r


def test_commas():
    assert "comma_chto" in rules("Показано что метод работает.")
    assert "comma_kotory" in rules("Результат который мы получили хорош.")
    assert "comma_union" in rules("Это важно в связи с тем что лазер точен.")
    assert "comma_but" in rules("Результат хорош но недостаточен.")
    assert "intro_start" in rules("Например лентикула удаляется.")


def test_no_false_commas():
    assert "comma_but" not in rules("Результат хорош, но недостаточен.")
    assert "comma_subordinate" not in rules("Даже если лазер точен, ошибка возможна.")
    assert "comma_kotory" not in rules("Результат, который мы получили, хорош.")


def test_typography():
    r = rules('Разрез 2мм и 15%, возраст 18-45 лет, значение 0.05, "кавычки" и пробел - тире.')
    assert {"number_unit", "percent_space", "range_hyphen", "decimal_point", "quotes", "hyphen_dash"} <= r


def test_brackets_and_quotes():
    assert "bracket_unbalanced" in rules("Текст (без закрытия.")
    assert "quote_unbalanced" in rules("Текст «без закрытия.")
    assert "bracket_unbalanced" not in rules("(рис. 3 а) и [1, 2].")


def test_mixed_script_and_common():
    issues = run_rules("латинскoй буква и в течении месяца, не смотря на это")
    kinds = {i.rule for i in issues}
    assert "mixed_script" in kinds and "common" in kinds


def test_spelling_with_suggestion():
    res = CHECKER.check_text("Это дисертация и ошибкаа.")
    words = {i.fragment: i.suggestion for i in res.issues if i.rule == "spell"}
    assert words.get("дисертация") == "диссертация"
    assert "ошибкаа" in words


def test_medical_terms_and_inflections_are_known():
    res = CHECKER.check_text("Кератомилез и лентикулы. Фемтосекундного лазера. Пахиметрия роговицы.")
    assert not [i for i in res.issues if i.rule == "spell"]


def test_frequent_unknown_word_is_term_candidate():
    res = CHECKER.check_text("Слово дрынзюк встречается. Дрынзюк снова. Опять дрынзюк тут.")
    assert not [i for i in res.issues if i.rule == "spell"]
    assert any(w == "дрынзюк" for w, _, _ in res.term_candidates)


def test_sample_document_roundtrip(tmp_path):
    from tests.make_sample import build
    from checker.docx_io import annotate, load_docx
    src = build(str(tmp_path / "s.docx"))
    doc, refs, paras = load_docx(src)
    res = CHECKER.check(paras)
    assert len(res.issues) > 20
    marked = annotate(doc, refs, res.issues)
    out = tmp_path / "out.docx"
    doc.save(str(out))
    from docx import Document
    assert len(list(Document(str(out)).comments)) == marked
