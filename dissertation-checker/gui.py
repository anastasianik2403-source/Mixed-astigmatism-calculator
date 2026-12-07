"""Простое окно: выбрать файл Word, нажать «Проверить»."""
import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from checker.models import CATEGORY_LABELS
from checker.runner import RunOptions, run_file


def open_path(path: str) -> None:
    if sys.platform.startswith("win"):
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def run_gui():
    root = tk.Tk()
    root.title("Проверка диссертации")
    root.geometry("720x560")
    root.minsize(620, 480)

    state = {"path": "", "annotated": None, "report": None}
    pad = {"padx": 14, "pady": 6}

    ttk.Label(root, text="Проверка орфографии и пунктуации", font=("Segoe UI", 16, "bold")).pack(anchor="w", **pad)
    ttk.Label(root, text="Выберите файл диссертации: Word (.docx) или PDF. Исходный файл не изменится: "
                         "программа создаст рядом копию с пометками и отчёт.", wraplength=680).pack(anchor="w", **pad)

    row = ttk.Frame(root)
    row.pack(fill="x", **pad)
    path_var = tk.StringVar()
    ttk.Entry(row, textvariable=path_var).pack(side="left", fill="x", expand=True)

    def choose():
        p = filedialog.askopenfilename(title="Файл диссертации",
                                       filetypes=[("Документы Word и PDF", "*.docx *.pdf"), ("Текст", "*.txt")])
        if p:
            path_var.set(p)

    ttk.Button(row, text="Выбрать файл…", command=choose).pack(side="left", padx=(8, 0))

    hl = tk.BooleanVar(value=True)
    cm = tk.BooleanVar(value=True)
    strict = tk.BooleanVar(value=False)
    opts_f = ttk.Frame(root)
    opts_f.pack(anchor="w", **pad)
    ttk.Checkbutton(opts_f, text="Выделять цветом", variable=hl).pack(anchor="w")
    ttk.Checkbutton(opts_f, text="Добавлять комментарии Word", variable=cm).pack(anchor="w")
    ttk.Checkbutton(opts_f, text="Строго: выделять и часто повторяющиеся незнакомые слова (термины)",
                    variable=strict).pack(anchor="w")

    log_box = scrolledtext.ScrolledText(root, height=12, state="disabled", font=("Consolas", 10))
    log_box.pack(fill="both", expand=True, **pad)

    def log(msg):
        def _do():
            log_box.configure(state="normal")
            log_box.insert("end", msg + "\n")
            log_box.see("end")
            log_box.configure(state="disabled")
        root.after(0, _do)

    btns = ttk.Frame(root)
    btns.pack(fill="x", **pad)
    run_btn = ttk.Button(btns, text="Проверить")
    run_btn.pack(side="left")
    open_doc = ttk.Button(btns, text="Открыть документ с пометками", state="disabled",
                          command=lambda: open_path(state["annotated"]))
    open_doc.pack(side="left", padx=8)
    open_rep = ttk.Button(btns, text="Открыть отчёт", state="disabled",
                          command=lambda: open_path(state["report"]))
    open_rep.pack(side="left")

    def work(path):
        try:
            out = run_file(path, RunOptions(highlight=hl.get(), comments=cm.get(), strict=strict.get()), log)
            counts = out.result.counts()
            log("")
            log("Готово.")
            for c, label in CATEGORY_LABELS.items():
                log(f"  {label}: {counts.get(c, 0)}")
            state["annotated"], state["report"] = out.annotated_path, out.report_path
            root.after(0, lambda: (
                open_doc.configure(state="normal" if out.annotated_path else "disabled"),
                open_rep.configure(state="normal"),
                run_btn.configure(state="normal")))
        except BaseException as e:  # noqa: BLE001
            log(f"Ошибка: {e}")
            root.after(0, lambda: (run_btn.configure(state="normal"),
                                   messagebox.showerror("Не получилось", str(e))))

    def start():
        p = path_var.get().strip()
        if not p or not os.path.exists(p):
            messagebox.showwarning("Нет файла", "Сначала выберите файл диссертации.")
            return
        run_btn.configure(state="disabled")
        open_doc.configure(state="disabled")
        open_rep.configure(state="disabled")
        threading.Thread(target=work, args=(p,), daemon=True).start()

    run_btn.configure(command=start)
    root.mainloop()
