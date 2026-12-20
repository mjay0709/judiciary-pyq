#!/usr/bin/env python3
"""Assemble the static site (GitHub Pages) into site/: app + data + subject PDFs."""
import os, shutil, json, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
S = os.path.join(ROOT, "..", "docs")  # GitHub Pages serves this folder
shutil.rmtree(S, ignore_errors=True); os.makedirs(os.path.join(S, "pdf"))
html = open(f"{ROOT}/app/index.html").read()
html = html.replace('<meta name="viewport"', '<meta name="robots" content="noindex,nofollow">\n<meta name="viewport"', 1)
# PDF download list in the sidebar (site only; the file list is loaded from pdfs.json)
html = html.replace('''    <button class="btn" id="wipe" style="margin-top:6px">Reset my progress</button>''','''    <button class="btn" id="wipe" style="margin-top:6px">Reset my progress</button>
    <div id="pdfs"></div>''')
html = html.replace('''load().catch(''','''fetch('pdfs.json').then(r=>r.ok?r.json():[]).then(l=>{if(!l.length)return;$('pdfs').innerHTML='<h2 style="font-size:18px;margin:18px 0 8px">Printable PDFs</h2><p class="note" style="margin-top:0">Questions by subject, answer key at the back.</p>'+l.map(p=>`<a class="row" style="display:grid;text-decoration:none;color:inherit" href="pdf/${encodeURIComponent(p.f)}" target="_blank" rel="noopener"><span>${esc(p.s)}</span><span>${p.n}</span></a>`).join('')}).catch(()=>{});
load().catch(''')
open(f"{S}/index.html", "w").write(html)
for f in ("questions.json", "answers.json"):
    shutil.copy(f"{ROOT}/app/{f}", S)
meta = json.load(open(f"{ROOT}/app/questions.json"))["meta"]
lst = []
for f in sorted(os.listdir(f"{ROOT}/pdf")):
    shutil.copy(f"{ROOT}/pdf/{f}", f"{S}/pdf/{f}")
    i = int(f[:2]) - 1
    lst.append({"f": f, "s": meta["subjects"][i], "n": 0})
q = json.load(open(f"{ROOT}/app/questions.json"))["q"]
for p in lst:
    p["n"] = sum(1 for r in q if meta["subjects"][r["j"]] == p["s"])
json.dump(lst, open(f"{S}/pdfs.json", "w"))
open(f"{S}/.nojekyll", "w").write("")
print("site ready:", len(lst), "pdfs,", meta["count"], "questions")
