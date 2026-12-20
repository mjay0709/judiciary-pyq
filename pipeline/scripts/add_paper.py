#!/usr/bin/env python3
"""Add one paper to the bank: download, read (text layer or OCR), parse, register.

  python3 scripts/add_paper.py --url URL --state RJ --year 2013 --stage prelims
  python3 scripts/add_paper.py --url URL --state UP --year 2018 --stage mains --paper "Law Paper I - Substantive Law"
  python3 scripts/add_paper.py --file local.pdf --state DL --year 2023 --stage prelims --parser ocr

State codes: UP RJ BR DL MP HR PB UK CG JH HP MH OD WB GJ KA (add more in catalog.py).
Then run ./build.sh to rebuild the site, and check the printed counts before committing.
"""
import argparse, hashlib, os, shutil, subprocess, sys, json, requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from catalog import EXAM

ap = argparse.ArgumentParser()
g = ap.add_mutually_exclusive_group(required=True)
g.add_argument("--url"); g.add_argument("--file")
ap.add_argument("--state", required=True, choices=sorted(EXAM))
ap.add_argument("--year", required=True, type=int)
ap.add_argument("--stage", required=True, choices=["prelims", "mains"])
ap.add_argument("--paper", default="", help="paper name, e.g. 'Civil Law-I' (prelims booklets) or mains paper label")
ap.add_argument("--variant", default="", help="e.g. I / II when a state held two exams in one year")
ap.add_argument("--parser", default="auto", choices=["auto", "text", "ocr"])
a = ap.parse_args()

raw = os.path.join(ROOT, "sources", "raw"); os.makedirs(raw, exist_ok=True)
if a.url:
    r = requests.get(a.url, headers={"User-Agent": "Mozilla/5.0"}, timeout=120)
    r.raise_for_status(); b = r.content
else:
    b = open(a.file, "rb").read()
if not b.startswith(b"%PDF"):
    sys.exit("not a PDF")
h = hashlib.sha1(b).hexdigest()[:16]
pdf = os.path.join(raw, h + ".pdf")
open(pdf, "wb").write(b)
with open(os.path.join(ROOT, "data", "downloads.tsv"), "a") as f:
    f.write(f"ADD-{a.state}\t{a.url or 'file:' + os.path.basename(a.file)}\t{h}\tok\n")

txt = subprocess.run(["pdftotext", "-l", "4", pdf, "-"], capture_output=True, text=True).stdout
kind = a.parser if a.parser != "auto" else ("text" if len(txt.strip()) > 2000 else "ocr")
print(f"{h}: {kind} ({len(txt)} chars of text on first pages)")

if a.stage == "prelims":
    if kind == "ocr":
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "ocr_cols.py"), h], check=True)
        out = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "parse_ocr_bi.py"), os.path.join(ROOT, "text", "ocr", h + ".txt")], capture_output=True, text=True).stdout
    else:
        out = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "parse_jg.py"), pdf], capture_output=True, text=True).stdout
    open(os.path.join(ROOT, "data", "parsed", h + ".json"), "w").write(out)
    recs = json.loads(out or "[]")
    ok = [x for x in recs if x["stem"] and len(x["options"]) >= 4]
    print(f"parsed {len(recs)} questions, {len(ok)} complete, {sum(1 for x in recs if x.get('ans'))} with an answer printed")
    reg = os.path.join(ROOT, "data", "prelims_files.tsv")
    if h not in open(reg).read():
        with open(reg, "a") as f:
            f.write(f"{h}\t{a.state}\t{a.year}\t{a.variant}\t{a.paper}\t{kind}\t\n")
else:
    args = [sys.executable, os.path.join(ROOT, "scripts", "parse_mains.py"), pdf] + (["--ocr"] if kind == "ocr" else [])
    out = subprocess.run(args, capture_output=True, text=True).stdout
    open(os.path.join(ROOT, "data", "parsed", f"m_{h}.json"), "w").write(out)
    print(f"parsed {len(json.loads(out or '[]'))} mains questions/parts")
    reg = os.path.join(ROOT, "data", "mains_files.tsv")
    if h not in open(reg).read():
        with open(reg, "a") as f:
            f.write(f"{h}\t{a.state}\t{a.year}\t{a.paper}\t{1 if kind == 'ocr' else 0}\n")
print("registered. Run ./build.sh to rebuild the site.")
