"""Собирает страницы памяток пациента. Запуск: python build.py
Тексты памяток лежат в словаре PAGES ниже: правьте их здесь и запускайте снова."""
import base64, html, os

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = base64.b64encode(open(os.path.join(HERE, "..", "logo-white.png"), "rb").read()).decode()
PHONE, PHONE_TEL = "8(499)488-89-84", "+74994888984"
SITE = "https://drkostenev.ru/"

CSS = """
*{box-sizing:border-box}body{margin:0;background:#eaf1f9;color:#0e2554;font:16px/1.55 Inter,'Segoe UI',Arial,sans-serif}
.w{max-width:600px;margin:0 auto;padding-bottom:40px}
header{background:linear-gradient(160deg,#17387a,#0e2554);color:#fff;padding:20px 18px 24px}
header img{height:54px;display:block;margin-bottom:14px}
h1{font-size:23px;line-height:1.25;margin:0}
.sub{opacity:.8;font-size:14px;margin-top:6px}
.card{background:#fff;border-radius:14px;margin:14px 14px 0;padding:16px 18px;box-shadow:0 1px 4px #0e255422}
h2{font-size:17px;margin:0 0 8px;color:#17387a}
ol,ul{margin:6px 0;padding-left:22px}li{margin:6px 0}
.warn{border-left:5px solid #d9534f}.note{border-left:5px solid #f0ad4e}
.menu a{display:block;text-decoration:none;color:inherit;background:#fff;border-radius:14px;margin:12px 14px 0;padding:16px 18px;box-shadow:0 1px 4px #0e255422;border-left:6px solid #2c5aa0}
.menu a b{display:block;font-size:18px;color:#17387a}.menu a span{font-size:14px;color:#4b5f86}
a.back{display:inline-block;margin:14px 18px 0;color:#2c5aa0}
table{border-collapse:collapse;width:100%;font-size:15px}td,th{border-bottom:1px solid #dde6f3;padding:7px 6px;text-align:left;vertical-align:top}th{color:#17387a}
.tel{display:inline-block;background:#17387a;color:#fff;text-decoration:none;padding:10px 16px;border-radius:10px;margin-top:6px}
footer{margin:18px 18px 0;font-size:13px;color:#4b5f86}
"""

def page(title, sub, body, back=True):
    return f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)} — Dr.Kostenev</title>
<style>{CSS}</style></head><body><div class="w">
<header><img alt="Dr.Kostenev" src="data:image/png;base64,{LOGO}"><h1>{title}</h1><div class="sub">{sub}</div></header>
{'<a class="back" href="./">← Все памятки</a>' if back else ''}
{body}
<footer>Подробнее о методах коррекции зрения и об оперирующем хирурге, профессоре, д.м.н. Костеневе С.В., — на сайте
<a href="{SITE}">drkostenev.ru</a>.</footer></div></body></html>"""

def contacts(email):
    return f"""<div class="card"><h2>Вопросы</h2>По номеру <b>{PHONE}</b> в будни до 12:00<br>
<a class="tel" href="tel:{PHONE_TEL}">Позвонить</a><br>e-mail: <b>{html.escape(email)}</b></div>"""

def common(email):
    return f"""
<div class="card"><h2>Перед операцией</h2><ul>
<li>В день операции подходить к <b>8:45</b> в кабинет <b>77</b>.</li>
<li>С собой иметь тёмные очки, сменную обувь, сухие салфетки (платочки) и результаты анализов в распечатанном виде (срок давности анализов не более 1 месяца).</li>
<li>Не носить контактные линзы 1–2 недели до операции.</li>
<li>Макияж за день и в день операции наносить <b>НЕЛЬЗЯ!</b></li>
<li>Наращённые ресницы снять за неделю до операции и не наращивать 2 месяца после операции.</li></ul></div>
<div class="card"><h2>Необходимые анализы</h2>RW, ВИЧ, гепатит В, С. Полный список анализов — в разделе «Список анализов».
<p>При положительном результате (гепатит В, С, RW) требуется заключение врача-инфекциониста о возможности лазерного хирургического лечения.</p></div>"""

def after_common(email):
    return f"""
<div class="card"><h2>Как закапывать</h2><ul>
<li>Капли закапывать по очерёдности, с промежутком 1–2 минуты.</li>
<li>В день операции (после проведения операции) капли <b>ОБЯЗАТЕЛЬНО</b> капать в <b>15:00</b> и <b>21:00</b>.</li>
<li>На следующий день тоже, перед визитом к врачу, предварительно умыв лицо и глаза (аккуратно).</li></ul></div>
<div class="card"><h2>Следующий день после операции</h2>К <b>8:30</b> на проверку зрения: кабинет <b>86</b>, 2 этаж. Далее послеоперационный осмотр: кабинет <b>77</b>, 2 этаж.</div>
{contacts(email)}"""

STAR = "*Если ваша работа связана с повышенной зрительной нагрузкой (работой за компьютером), закапывать можно чаще."

OPS = {
 "smile": dict(
   title="Фемто-LASIK / CLEAR / SMILE Pro", file="smile.html", email="Vizus-info@yandex.ru",
   short="Памятка после операции",
   drops=f"""<div class="card"><h2>После операции Фемто-LASIK / CLEAR / SMILE Pro</h2><ol>
<li><b>Вигамокс</b> по 1–2 капли 3 р/д, 7 дней</li>
<li><b>Дипред</b> по 1–2 капли 3 р/д, 7 дней, или <b>Офтан-Дексаметазон</b> по 1–2 капли 3 р/д, 7 дней</li>
<li><b>Гилан Ультра Комфорт</b> по 1–2 капли 3–5 р/д, 1 месяц ({STAR[1:-1].replace('Если ваша', 'если ваша')})</li></ol></div>
<div class="card note"><h2>*При боли</h2><b>Накван</b> — 3 раза в день операции.</div>"""),
 "frk": dict(
   title="ФРК", file="frk.html", email="Vizus-info@yandex.ru", short="Памятка после операции",
   drops=f"""<div class="card"><h2>После операции ФРК</h2><ol>
<li><b>Тобрекс</b> по 1–2 капли 3 р/д, 7 дней</li>
<li><b>Диклоф</b> 3 р/д, 5 дней</li>
<li><b>Систейн Ультра</b> по 1–2 капли 3–5 р/д, 1 месяц*</li></ol><p>{html.escape(STAR)}</p></div>
<div class="card warn"><h2>После снятия МКЛ!!</h2><b>Офтан-Дексаметазон</b>: 3 р/д — 14 дней, затем 2 р/д — 14 дней.</div>"""),
 "irs": dict(
   title="Имплантация ИРС", file="irs.html", email="Vizus-info@yandex.ru", short="Памятка после операции",
   drops=f"""<div class="card"><h2>После имплантации ИРС</h2><ol>
<li><b>Флоксал</b> по 1–2 капли 3 р/д, 7 дней</li>
<li><b>Офтан-Дексаметазон</b> 3 р/д — 14 дней, далее 2 р/д — 14 дней, далее 1 р/д — 7 дней</li>
<li><b>Систейн Ультра</b> по 1–2 капли 3–5 р/д, 1 месяц*</li></ol><p>{html.escape(STAR)}</p></div>"""),
}

def op_page(o):
    return page(f"Памятка: {o['title']}", "Памятка для пациента", common(o["email"]) + o["drops"] + after_common(o["email"]))

ANALYSES = [
 ("1", "Анализ крови:<br>а) клинический<br>б) коагулограмма<br>в) биохимия (общий белок, глюкоза, билирубин общий, трансаминазы, мочевина, креатинин, щелочная фосфатаза, железо, холестерин)", "1 месяц"),
 ("", "г) RW, ВИЧ, гепатит В, С", "30 дней"),
 ("2", "Анализ мочи общий", "1 месяц"),
 ("3", "Флюорография, или рентгенография, или КТ органов грудной клетки с описанием", ""),
 ("4", "Электрокардиограмма (ЭКГ) с расшифровкой", "1 месяц"),
 ("5", "Консультация терапевта", "1 месяц"),
 ("6", "Консультация ЛОР-врача", "1 месяц"),
 ("7", "Консультация стоматолога", "1 месяц"),
 ("8", "Консультация врача из кожвендиспансера (при положительном результате на RW)", "1 месяц"),
 ("9", "Консультация врача-инфекциониста (при положительном результате анализа на гепатит и ВИЧ)", "1 месяц"),
]

def analyses_page():
    rows = "".join(f"<tr><td>{n}</td><td>{t}</td><td>{s}</td></tr>" for n, t, s in ANALYSES)
    body = f"""<div class="card"><table><tr><th>№</th><th>Анализы и консультации</th><th>Срок действия</th></tr>{rows}</table></div>
<div class="card"><h2>В день операции</h2>Подходить к 8:45 в кабинет 77. С собой иметь тёмные очки, сменную обувь, сухие салфетки (платочки) и результаты анализов в распечатанном виде (срок давности анализов не более 1 месяца), а также всё необходимое для госпитализации.</div>
{contacts("Vizus-info@yandex.ru")}"""
    return page("Список необходимых анализов", "Для госпитализации пациентов старше 18 лет", body)

def index_page():
    items = [("analizy.html", "Список анализов", "Для госпитализации, старше 18 лет")]
    items += [(o["file"], o["title"], "Подготовка и капли после операции") for o in OPS.values()]
    links = "".join(f'<a href="{f}"><b>{html.escape(t)}</b><span>{html.escape(s)}</span></a>' for f, t, s in items)
    return page("Памятки для пациентов", "Выберите вашу операцию", f'<div class="menu">{links}</div>' + contacts("Vizus-info@yandex.ru"), back=False)

out = {"index.html": index_page(), "analizy.html": analyses_page()}
for o in OPS.values():
    out[o["file"]] = op_page(o)
for name, text in out.items():
    open(os.path.join(HERE, name), "w", encoding="utf-8").write(text)
print("OK:", ", ".join(out))
