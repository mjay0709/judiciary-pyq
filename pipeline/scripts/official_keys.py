#!/usr/bin/env python3
"""Cross-check compiled answers against official commission keys -> data/a_official.json
For each (paper prefix, key file, booklet) the official answer is recorded when available."""
import json, re, subprocess, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
qs = json.load(open(f"{ROOT}/data/q_prelims.json")); ap = json.load(open(f"{ROOT}/data/a_prelims.json"))


def keytext(h):
    """Text of an official key file: cached in data/keys/<hash>.txt (committed), else extracted from the PDF."""
    c = f"{ROOT}/data/keys/{h}.txt"
    if not os.path.exists(c):
        open(c, "w").write(subprocess.run(["pdftotext", "-layout", f"{ROOT}/sources/raw/{h}.pdf", "-"], capture_output=True, text=True).stdout)
    return open(c).read()
out, report = {}, []

def upkey(h):
    t = keytext(h)
    keys = {}
    for blk in re.split(r"BOOKLET\s*:\s*", t)[1:]:
        keys[blk[0]] = {int(n): a.lower() for n, a in re.findall(r"(\d{1,3})\s+([A-D])\b", blk)}
    return keys

def apply(prefix, key, label):
    ids = [q for q in qs if q["id"].startswith(prefix)]
    agree = dis = 0
    for q in ids:
        k = key.get(q["qno"])
        if not k:
            continue
        c = ap.get(q["id"], {}).get("ans")
        if c is None or c == k:
            out[q["id"]] = {"ans": k, "src": label}; agree += 1
        else:
            dis += 1  # keep compiled answer; the published final key may differ from the provisional one
    report.append((prefix, len(ids), agree, dis))

def norm_tok(t):
    t = t.strip(",.;:'\"|")
    t = re.sub(r"[LtTIl]", "1", t).replace(",", "")
    return t


def rjs_key(h):
    t = keytext(h)
    keys = {"A": {}, "B": {}, "C": {}, "D": {}}
    for line in t.splitlines():
        toks = [norm_tok(x) for x in line.split()]
        toks = [x for x in toks if x]
        if len(toks) >= 5 and toks[0].isdigit() and all(x in "1234" for x in toks[1:5]):
            n = int(toks[0])
            if 1 <= n <= 150:
                for s_, a_ in zip("ABCD", toks[1:5]):
                    keys[s_].setdefault(n, "abcd"[int(a_) - 1])
    return keys

def bpsc_key(h):
    t = keytext(h)
    keys = {"A": {}, "B": {}, "C": {}, "D": {}}
    for a, b, c, d, ans in re.findall(r"^\s*(\d{1,3})\s+(\d{1,3})\s+(\d{1,3})\s+(\d{1,3})\s+([A-D])\b", t, re.M):
        for s_, n in zip("ABCD", (a, b, c, d)):
            keys[s_][int(n)] = ans.lower()
    return keys


FORMATS = {"uppsc": upkey, "rhc": rjs_key, "bpsc": bpsc_key}
for l in open(f"{ROOT}/data/official_keys.tsv"):
    if not l.strip() or l.startswith("#"):
        continue
    prefix, h, fmt, series, label = l.rstrip("\n").split("\t")[:5]
    k = FORMATS[fmt](h)
    if series == "auto":
        ids = [q for q in qs if q["id"].startswith(prefix)]
        series = max(k, key=lambda s_: sum(1 for q in ids if ap.get(q["id"], {}).get("ans") == k[s_].get(q["qno"])))
        print(prefix, "compiled copy matches series", series)
    apply(prefix, k[series], label)

json.dump(out, open(f"{ROOT}/data/a_official.json", "w"))
for r in report: print(r)
