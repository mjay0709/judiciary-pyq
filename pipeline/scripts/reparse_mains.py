#!/usr/bin/env python3
"""Re-run the web-page/OCR-text mains parser for papers registered with it (text/html/<hash>.txt, or
parser column 'h' in data/mains_files.tsv). Refuses to change the question ids of a paper unless --force.
Usage: reparse_mains.py [HASH ...]   (default: all such papers)"""
import json, os, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
want = [a for a in sys.argv[1:] if not a.startswith("--")]
for l in open(os.path.join(ROOT, "data", "mains_files.tsv")):
    if not l.strip() or l.startswith("#"):
        continue
    h, st, yr, pl, ocr, parser = (l.rstrip("\n").split("\t") + ["", "", "", "", "0", ""])[:6]
    if want and h not in want:
        continue
    html = os.path.join(ROOT, "text", "html", h + ".txt")
    if os.path.exists(html):
        args = [html]
    elif parser in ("h", "t"):
        args = [os.path.join(ROOT, "text", "ocr", f"m_{h}.txt")] + (["--ocr"] if parser == "h" else [])
    else:
        continue
    out = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "parse_html_mains.py")] + args + (["--paper", pl] if pl else []), capture_output=True, text=True).stdout
    new = json.loads(out or "[]")
    cache = os.path.join(ROOT, "data", "parsed", f"m_{h}.json")
    old = json.load(open(cache)) if os.path.exists(cache) else []
    ko, kn = [(r["qno"], r["part"]) for r in old], [(r["qno"], r["part"]) for r in new]
    if old and ko != kn and not set(ko) <= set(kn) and "--force" not in sys.argv:
        print(f"{h} {st} {yr} {pl}: parts would change ({len(ko)} -> {len(kn)}); kept old (use --force)")
        continue
    open(cache, "w").write(out)
    print(f"{h} {st} {yr} {pl}: {len(new)} parts" + (f" (was {len(old)}; earlier parts kept)" if old and ko != kn else ""))
