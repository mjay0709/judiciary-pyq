#!/usr/bin/env python3
"""Run the mains extractor over catalogued mains papers -> data/q_mains.json"""
import json, os, sys, subprocess, re
sys.path.insert(0, os.path.dirname(__file__))
from catalog import ref, EXAM, STATE_NAME
from classify import score, LOCAL_OTHER, LOCAL_GENERIC
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
# one row per mains paper: hash, state, year, paper label (blank = from headings), ocr flag
M = []
for l in open(os.path.join(ROOT, "data", "mains_files.tsv")):
    if l.strip() and not l.startswith("#"):
        h, st, yr, pl, ocr, parser = (l.rstrip("\n").split("\t") + ["", "", "", "", "0", ""])[:6]
        M.append((h, st, int(yr), pl or None, int(ocr or 0), parser))
out = []
for h, st, yr, plabel, ocr, parser in M:
    cache = os.path.join(ROOT, "data", "parsed", f"m_{h}.json")
    if not os.path.exists(cache) or os.path.getsize(cache) < 5:
        html_src = os.path.join(ROOT, "text", "html", h + ".txt")
        if parser in ("h", "t") and not os.path.exists(html_src):  # OCR text (h) or a PDF's text layer (t) read by the web-page parser
            args = ["python3", os.path.join(ROOT, "scripts", "parse_html_mains.py"), os.path.join(ROOT, "text", "ocr", f"m_{h}.txt")] + (["--ocr"] if parser == "h" else []) + (["--paper", plabel] if plabel else [])
        elif os.path.exists(html_src):
            args = ["python3", os.path.join(ROOT, "scripts", "parse_html_mains.py"), html_src] + (["--paper", plabel] if plabel else [])
        else:
            args = ["python3", os.path.join(ROOT, "scripts", "parse_mains.py"), os.path.join(ROOT, "sources", "raw", h + ".pdf")] + (["--ocr"] if ocr else [])
        open(cache, "w").write(subprocess.run(args, capture_output=True, text=True).stdout or "[]")
    recs = json.load(open(cache))
    n = 0
    for r in recs:
        paper = plabel or r.get("paper") or "Mains"
        text = (r.get("lead", "") + " " if r.get("lead") else "") + r["text"]
        if st != "UP" and (LOCAL_OTHER.search(text) or LOCAL_GENERIC.search(text)):
            continue
        sc = score(text)
        subj = max(sc.items(), key=lambda kv: kv[1])[0] if sc else "Miscellaneous Law"
        part = r["part"]
        qid = f"{st}-{yr}-M-{re.sub(r'[^A-Za-z0-9]', '', paper)[:18]}-{r['qno']:02d}{part.replace('.', '')}"
        out.append({"id": qid, "ref": ref(st, yr), "state": STATE_NAME[st], "exam": EXAM[st], "year": yr, "stage": "Mains",
                    "paper": paper, "qno": r["qno"], "part": part, "subject": subj, "stem": text.strip(), "options": {}, "src": h,
                    **({"ocr": 1} if ocr else {})})
        n += 1
    print(f"{ref(st, yr):16s} {paper[:40]:40s} {n}")
ids = {}
for q in out:
    ids[q["id"]] = ids.get(q["id"], 0) + 1
    if ids[q["id"]] > 1:
        q["id"] += f"-{ids[q['id']]}"
json.dump(out, open(os.path.join(ROOT, "data", "q_mains.json"), "w"), ensure_ascii=False)
print("mains total", len(out))
