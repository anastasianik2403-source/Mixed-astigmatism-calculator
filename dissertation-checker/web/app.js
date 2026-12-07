"use strict";
const $ = id => document.getElementById(id);
const logBox = $("log");
let pyodide = null, file = null, urls = [];

function log(m){ logBox.textContent += (logBox.textContent === "Журнал появится здесь." ? "" : "\n") + m; logBox.scrollTop = logBox.scrollHeight; }
function progress(p){ $("bar").style.width = p + "%"; }
logBox.textContent = "Журнал появится здесь.";

$("words").value = localStorage.getItem("dc_words") || "";
$("words").addEventListener("input", () => localStorage.setItem("dc_words", $("words").value));

async function init(){
  try {
    log("Загружаю Python…"); progress(5);
    pyodide = await loadPyodide();
    progress(25);
    log("Устанавливаю библиотеки…");
    await pyodide.loadPackage(["micropip", "lxml", "typing-extensions", "cryptography", "charset-normalizer"]);
    progress(45);
    const mp = pyodide.pyimport("micropip");
    await mp.install(["python-docx", "pymorphy3", "pymorphy3-dicts-ru", "pdfminer.six"]);
    progress(80);
    log("Загружаю программу проверки…");
    const buf = await (await fetch("checker.zip", {cache: "no-cache"})).arrayBuffer();
    pyodide.unpackArchive(buf, "zip", {extractDir: "/home/pyodide"});
    pyodide.runPython(`
import sys, os, json
sys.path.insert(0, "/home/pyodide")
from checker.runner import RunOptions, run_file
from checker.models import CATEGORY_LABELS

def web_run(path, highlight, comments, strict, words):
    wf = "/tmp/my_words.txt"
    with open(wf, "w", encoding="utf-8") as f:
        f.write(words)
    logs = []
    out = run_file(path, RunOptions(highlight=highlight, comments=comments, strict=strict, words_file=wf), logs.append)
    counts = out.result.counts()
    return json.dumps({
        "logs": logs,
        "annotated": out.annotated_path,
        "report": out.report_path,
        "total": len(out.result.issues),
        "counts": [[label, counts.get(c, 0)] for c, label in CATEGORY_LABELS.items()],
    }, ensure_ascii=False)
`);
    progress(100);
    log("Готово к работе.");
    $("state").textContent = "Модуль загружен.";
    $("run").disabled = !file;
  } catch (e) {
    console.error(e);
    log("Ошибка загрузки: " + e);
    $("state").textContent = "Не удалось загрузить модуль. Проверьте интернет и обновите страницу.";
  }
}

function setFile(f){
  if(!f) return;
  file = f;
  $("fname").textContent = f.name + " (" + Math.round(f.size/1024) + " КБ)";
  $("run").disabled = !pyodide;
}
const drop = $("drop");
drop.addEventListener("click", () => $("file").click());
drop.addEventListener("keydown", e => { if(e.key === "Enter" || e.key === " ") $("file").click(); });
$("file").addEventListener("change", e => setFile(e.target.files[0]));
["dragenter","dragover"].forEach(t => drop.addEventListener(t, e => { e.preventDefault(); drop.classList.add("over"); }));
["dragleave","drop"].forEach(t => drop.addEventListener(t, e => { e.preventDefault(); drop.classList.remove("over"); }));
drop.addEventListener("drop", e => setFile(e.dataTransfer.files[0]));

function mkLink(bytes, name, mime, label, sec){
  const url = URL.createObjectURL(new Blob([bytes], {type: mime}));
  urls.push(url);
  const a = document.createElement("a");
  a.href = url; a.download = name; a.textContent = label;
  if(sec) a.className = "sec";
  return a;
}

$("run").addEventListener("click", async () => {
  if(!file || !pyodide) return;
  $("run").disabled = true; $("result").hidden = true;
  urls.forEach(URL.revokeObjectURL); urls = [];
  $("state").textContent = "Проверяю… крупный документ может занять несколько минут.";
  try {
    const ext = (file.name.match(/\.[^.]+$/) || [".docx"])[0].toLowerCase();
    const inPath = "/tmp/input" + ext;
    pyodide.FS.writeFile(inPath, new Uint8Array(await file.arrayBuffer()));
    // даём браузеру отрисовать статус перед тяжёлой работой
    await new Promise(r => setTimeout(r, 50));
    const fn = pyodide.globals.get("web_run");
    const res = JSON.parse(fn(inPath, $("hl").checked, $("cm").checked, $("strict").checked, $("words").value));
    res.logs.forEach(log);
    const stem = file.name.replace(/\.[^.]+$/, "");
    const links = $("links"); links.textContent = "";
    if(res.annotated){
      links.appendChild(mkLink(pyodide.FS.readFile(res.annotated), stem + "_проверено.docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "Скачать документ с пометками"));
    }
    links.appendChild(mkLink(pyodide.FS.readFile(res.report), stem + "_отчёт.html", "text/html", "Скачать отчёт (HTML)", !!res.annotated));
    const t = $("counts"); t.textContent = "";
    res.counts.forEach(([label, n]) => {
      const tr = t.insertRow(); tr.insertCell().textContent = label; tr.insertCell().textContent = n;
    });
    $("result").hidden = false;
    $("state").textContent = "Найдено замечаний: " + res.total;
  } catch (e) {
    console.error(e);
    log("Ошибка: " + e);
    $("state").textContent = "Не получилось обработать файл.";
  } finally {
    $("run").disabled = false;
  }
});

init();
