"""Собирает страницы памяток пациента. Запуск: python build.py
Тексты памяток лежат в словаре PAGES ниже: правьте их здесь и запускайте снова."""
import base64, html, os

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = base64.b64encode(open(os.path.join(HERE, "..", "logo-white.png"), "rb").read()).decode()
PHONE, PHONE_TEL = "8(499)488-89-84", "+74994888984"
SITE = "https://drkostenev.ru/"

CSS = """
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:#eaf1f9;color:#0e2554;font:16px/1.55 Inter,'Segoe UI',Arial,sans-serif}
.w{max-width:600px;margin:0 auto;padding-bottom:40px}
header{background:linear-gradient(160deg,#17387a,#0e2554);color:#fff;padding:20px 18px 24px}
header img{height:54px;display:block;margin-bottom:14px}
h1{font-size:23px;line-height:1.25;margin:0}
.sub{opacity:.85;font-size:15px;margin-top:6px}
.steps{display:flex;gap:8px;padding:12px 14px 0;position:sticky;top:0;z-index:5;background:#eaf1f9}
.steps a{flex:1;text-align:center;text-decoration:none;background:#fff;color:#17387a;font-weight:600;font-size:14px;padding:9px 4px;border-radius:10px;box-shadow:0 1px 3px #0e255422}
.card{background:#fff;border-radius:14px;margin:14px 14px 0;padding:16px 18px;box-shadow:0 1px 4px #0e255422;scroll-margin-top:70px}
h2{font-size:18px;margin:0 0 10px;color:#17387a;display:flex;align-items:center;gap:10px}
h2 .n{flex:none;width:28px;height:28px;border-radius:50%;background:#2c5aa0;color:#fff;font-size:15px;display:flex;align-items:center;justify-content:center}
h3{font-size:15px;margin:14px 0 4px;color:#2c5aa0;text-transform:uppercase;letter-spacing:.03em}
ol,ul{margin:6px 0;padding-left:22px}li{margin:7px 0}
ul.dash{list-style:none;padding-left:0}ul.dash li{padding-left:22px;position:relative}
ul.dash li:before{content:"";position:absolute;left:2px;top:.62em;width:10px;height:3px;border-radius:2px;background:#2c5aa0}
.warn{border-left:5px solid #d9534f}.note{border-left:5px solid #f0ad4e}
.hero{background:#fff7e0;border:1px solid #f0d58a}
.hero b.big{display:block;font-size:17px;margin-bottom:6px}
.flow{display:flex;flex-direction:column;gap:8px;margin-top:10px}
.flow div{display:flex;gap:12px;align-items:flex-start;background:#fff;border-radius:10px;padding:10px 12px}
.flow i{flex:none;width:26px;height:26px;border-radius:50%;background:#f0ad4e;color:#fff;font-style:normal;font-weight:700;display:flex;align-items:center;justify-content:center}
.pick{margin:22px 18px 0;font-size:27px;line-height:1.2;font-weight:700;color:#1f5fbf}
.pick small{display:block;font-size:14px;font-weight:500;color:#4b5f86;margin-top:4px}
.menu a{display:block;text-decoration:none;color:inherit;background:#fff;border-radius:14px;margin:12px 14px 0;padding:16px 18px;box-shadow:0 1px 4px #0e255422;border-left:6px solid #2c5aa0}
.menu a b{display:block;font-size:18px;color:#17387a}.menu a span{font-size:14px;color:#4b5f86}
a.back{display:inline-block;margin:14px 18px 0;color:#2c5aa0}
table{border-collapse:collapse;width:100%;font-size:15px}td,th{border-bottom:1px solid #dde6f3;padding:7px 6px;text-align:left;vertical-align:top}th{color:#17387a}
.mail{display:block;font-size:20px;font-weight:700;color:#c62828;word-break:break-all;margin:4px 0 10px}
.phone{color:#4b5f86;font-size:15px}.phone b{color:#0e2554}
footer{margin:18px 18px 0;font-size:13px;color:#4b5f86}
"""

STEPS = '<nav class="steps"><a href="#before">До</a><a href="#day">В день операции</a><a href="#after">После</a></nav>'

def page(title, sub, body, back=True, steps=False):
    return f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)} — Dr.Kostenev</title>
<style>{CSS}</style></head><body><div class="w">
<header><img alt="Dr.Kostenev" src="data:image/png;base64,{LOGO}"><h1>{title}</h1>{f'<div class="sub">{sub}</div>' if sub else ''}</header>
{STEPS if steps else ''}{'<a class="back" href="./">← Все памятки</a>' if back else ''}
{body}
<footer>Подробнее о методах коррекции зрения и об оперирующем хирурге, профессоре, д.м.н. Костенёве С.В., — на сайте
<a href="{SITE}">drkostenev.ru</a>.</footer></div></body></html>"""

EMAIL = "Vizus-info@yandex.ru"

def contacts():
    return f"""<div class="card"><h2>Контакты для связи</h2>
Если у вас возникли дополнительные вопросы, напишите нам:
<a class="mail" href="mailto:{EMAIL}">{EMAIL}</a>
<div class="phone">или позвоните: <b>{PHONE}</b>, в будни до 12:00</div></div>"""

BRING = """<ul class="dash"><li>Тёмные очки</li><li>Сменную обувь</li><li>Сухие салфетки (платочки)</li>
<li>Результаты анализов в распечатанном виде</li></ul>"""

def before_day():
    return f"""
<div class="card" id="before"><h2><span class="n">1</span>Перед операцией</h2><ul class="dash">
<li>Сдать необходимые анализы (список ниже).</li>
<li>Не носить контактные линзы 1–2 недели до операции.</li>
<li>Наращённые ресницы снять за неделю до операции и не наращивать 2 месяца после операции.</li>
<li>Макияж за день до операции и в день операции наносить <b>НЕЛЬЗЯ!</b></li></ul>
<h3>Необходимые анализы</h3>
RW, ВИЧ, гепатит В, С.
<p>Срок давности анализов — не более 1 месяца. В день операции принести их в распечатанном виде.</p>
<p>При положительном результате (гепатит В, С, RW) требуется заключение врача-инфекциониста о возможности лазерного хирургического лечения.</p></div>
<div class="card" id="day"><h2><span class="n">2</span>В день операции</h2>
<ul class="dash"><li>Подойти к <b>8:45</b> в кабинет <b>77</b>.</li></ul>
<h3>Что взять с собой</h3>{BRING}</div>"""

def after_block(email_unused=None):
    return """
<div class="card"><h2>Как закапывать капли</h2><ul class="dash">
<li>Капли закапывать поочерёдно, с промежутком 1–2 минуты.</li>
<li>В день операции, после её проведения, капли <b>ОБЯЗАТЕЛЬНО</b> закапать в <b>15:00</b> и <b>21:00</b>.</li>
<li>На следующий день перед визитом к врачу, предварительно умыв лицо (аккуратно), закапать вышеуказанные капли.</li></ul></div>
<div class="card"><h2>Следующий день после операции</h2><ul class="dash">
<li>К <b>8:30</b> подойти в кабинет <b>86</b> (2 этаж) на проверку зрения.</li>
<li>Далее послеоперационный осмотр: кабинет <b>77</b>, 2 этаж.</li></ul></div>"""

STAR = "*Если ваша работа связана с повышенной зрительной нагрузкой (работой за компьютером), закапывать можно чаще."
BUY = '<p class="sub2" style="margin:0 0 8px;color:#4b5f86;font-size:14px">Капли нужно купить до операции, закапывать — после операции.</p>'

OPS = {
 "smile": dict(
   title="Фемто-LASIK / CLEAR / SMILE Pro", file="smile.html", menu="Памятка для пациента",
   drops=f"""<div class="card" id="after"><h2><span class="n">3</span>После операции</h2>{BUY}<ol>
<li><b>Вигамокс</b> по 1–2 капли 3 р/д, 7 дней</li>
<li><b>Дипред</b> по 1–2 капли 3 р/д, 7 дней, или <b>Офтан-Дексаметазон</b> по 1–2 капли 3 р/д, 7 дней</li>
<li><b>Гилан Ультра Комфорт</b> по 1–2 капли 3–5 р/д, 1 месяц (если ваша работа связана с повышенной зрительной нагрузкой — работой за компьютером, — закапывать можно чаще)</li></ol></div>
<div class="card note"><h2>*При боли</h2><b>Накван</b> — 3 раза в день операции.</div>"""),
 "frk": dict(
   title="Фоторефракционная кератэктомия (ФРК)", file="frk.html", menu="Памятка для пациента",
   drops=f"""<div class="card" id="after"><h2><span class="n">3</span>После операции</h2>{BUY}<ol>
<li><b>Тобрекс</b> по 1–2 капли 3 р/д, 7 дней</li>
<li><b>Диклоф</b> 3 р/д, 5 дней</li>
<li><b>Систейн Ультра</b> по 1–2 капли 3–5 р/д, 1 месяц*</li></ol><p>{html.escape(STAR)}</p></div>
<div class="card warn"><h2>После снятия МКЛ!!</h2><b>Офтан-Дексаметазон</b>: 3 р/д — 14 дней, затем 2 р/д — 14 дней.</div>"""),
 "irs": dict(
   title="Имплантация интрастромальных сегментов (ИРС)", file="irs.html", menu="Памятка для пациента",
   drops=f"""<div class="card" id="after"><h2><span class="n">3</span>После имплантации ИРС</h2>{BUY}
<p style="margin:0 0 4px"><b>Закапывать следующие капли:</b></p><ol>
<li><b>Флоксал</b> по 1–2 капли 3 р/д, 7 дней</li>
<li><b>Офтан-Дексаметазон</b> 3 р/д — 14 дней, далее 2 р/д — 14 дней, далее 1 р/д — 7 дней</li>
<li><b>Систейн Ультра</b> по 1–2 капли 3–5 р/д, 1 месяц*</li></ol><p>{html.escape(STAR)}</p></div>"""),
}

def op_page(o):
    return page(o["title"], "Памятка для пациента", before_day() + o["drops"] + after_block() + contacts(), steps=True)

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
FIOL = "Имплантация факичной отрицательной линзы (ФИОЛ)"

def analyses_page():
    rows = "".join(f"<tr><td>{n}</td><td>{t}</td><td>{s}</td></tr>" for n, t, s in ANALYSES)
    body = f"""<div class="card hero"><b class="big">Обратите внимание</b>
Изготовление факичной линзы занимает от <b>1 до 3 месяцев</b>. Анализы сдавайте только после того, как мы сообщим, что линза пришла в клинику.
<div class="flow">
<div><i>1</i><span>Линза изготавливается: от 1 до 3 месяцев</span></div>
<div><i>2</i><span>Мы сообщаем вам, что линза поступила в клинику</span></div>
<div><i>3</i><span>С этого момента вы готовите анализы по списку ниже</span></div></div></div>
<div class="card"><h2>Список анализов и консультаций</h2><table><tr><th>№</th><th>Анализы и консультации</th><th>Срок действия</th></tr>{rows}</table>
<p style="font-size:14px;color:#4b5f86">Список для пациентов старше 18 лет. Срок давности анализов — не более 1 месяца.</p></div>
<div class="card"><h2>В день операции</h2><ul class="dash"><li>Подойти к <b>8:45</b> в кабинет <b>77</b>.</li></ul>
<h3>Что взять с собой</h3>{BRING.replace('</ul>', '<li>Всё необходимое для госпитализации</li></ul>')}</div>
{contacts()}"""
    return page(FIOL, "Список анализов для госпитализации", body)

def index_page():
    items = [("analizy.html", FIOL, "Список анализов для госпитализации")]
    items += [(o["file"], o["title"], o["menu"]) for o in OPS.values()]
    links = "".join(f'<a href="{f}"><b>{html.escape(t)}</b><span>{html.escape(s)}</span></a>' for f, t, s in items)
    return page("Памятки для пациентов", "", f'<div class="pick">Выберите вашу операцию:<small>Нажмите на свою — откроется памятка</small></div><div class="menu">{links}</div>' + contacts(), back=False)

out = {"index.html": index_page(), "analizy.html": analyses_page()}
for o in OPS.values():
    out[o["file"]] = op_page(o)
for name, text in out.items():
    open(os.path.join(HERE, name), "w", encoding="utf-8").write(text)
print("OK:", ", ".join(out))
