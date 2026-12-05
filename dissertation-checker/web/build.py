"""Упаковывает пакет checker в checker.zip для браузерной версии. Запуск: python web/build.py"""
import os, zipfile
here = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(os.path.dirname(here), "checker")
out = os.path.join(here, "checker.zip")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for f in sorted(files):
            if f.endswith(".pyc"):
                continue
            p = os.path.join(root, f)
            z.write(p, os.path.join("checker", os.path.relpath(p, src)))
print("OK", out, os.path.getsize(out), "байт")
