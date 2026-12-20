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

def match(prefix, qid):
    """question-id prefix, or a regular expression when it starts with '^'"""
    return re.match(prefix, qid) if prefix.startswith("^") else qid.startswith(prefix)


def apply(prefix, key, label):
    ids = [q for q in qs if match(prefix, q["id"])]
    agree = dis = 0
    for q in ids:
        k = key.get(q["qno"])
        if not k:
            continue
        c = ap.get(q["id"], {}).get("ans")
        if c is None or c == k:
            out[q["id"]] = {"ans": k, "src": label}; agree += 1
        elif "final" in label.lower():
            out[q["id"]] = {"ans": k, "src": label}; dis += 1  # a final key overrides the compiled answer
        else:
            dis += 1  # keep compiled answer; a provisional key may differ from the final one
    report.append((prefix, len(ids), agree, dis))

def norm_tok(t):
    t = t.strip(",.;:'\"|")
    t = re.sub(r"[LtTIl]", "1", t).replace(",", "")
    return t


def rjs_key(h):
    t = keytext(h)
    keys = {"A": {}, "B": {}, "C": {}, "D": {}}
    last = 0
    for line in t.splitlines():
        toks = [norm_tok(x) for x in line.split()]
        toks = [x for x in toks if x]
        if len(toks) >= 5 and toks[0].isdigit() and all(x in "1234" for x in toks[1:5]):
            n = int(toks[0])
            if n <= last and n != 1:
                continue  # out of sequence: a misread question number (e.g. '12' read as '2')
            last = n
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


def rhc_series_key(h):
    """Rajasthan HC final keys printed per series: "(Series 'A')" then 'Q (ans)' pairs (answers 1-4)."""
    t = keytext(h)
    keys = {}
    parts = re.split(r"\(Series\s*'([A-D])'\)", t)
    for i in range(1, len(parts), 2):
        keys[parts[i]] = {int(n): "abcd"[int(a) - 1] for n, a in re.findall(r"\b(\d{1,3})\s+\(([1-4])\)", parts[i + 1])}
    return keys


def rhc_table_key(h):
    """OCR of ruled key tables (scripts/ocr_keytable.py): '=== Series X' then rows 'Q<TAB>(ans)<TAB>Q<TAB>(ans)'.
    Question numbers are checked against their position (rows run 1..50 and 51..100); unreadable cells are skipped."""
    keys, cur, row = {}, None, 0
    for line in keytext(h).splitlines():
        m = re.match(r"=== Series ([A-D])", line)
        if m:
            cur, row = keys.setdefault(m.group(1), {}), 0
            continue
        cells = line.split("\t")
        if cur is None or len(cells) != 4:
            continue
        if not re.search(r"\d", cells[0] + cells[2]) or "?" in cells[0] and "?" in cells[2] and "?" in cells[1]:
            if row == 0:
                continue  # header row
        row += 1
        for qc, ac, base in ((cells[0], cells[1], 0), (cells[2], cells[3], 50)):
            q = base + row
            a = re.sub(r"[^0-9*]", "", ac)
            if qc.strip("()") not in (str(q), "?") and not str(q).endswith(qc.strip("()")[-1:] or "x"):
                continue  # row misaligned
            if len(a) == 1 and a in "1234":
                cur[q] = "abcd"[int(a) - 1]
    return keys


def rhc_map_key(h):
    """Rajasthan HC final keys printed as one table: question numbers in series A, B, C, D and the answer
    (rows 'a b c d ans', '*' = deleted). OCR'd text layers read 1 as L/t/I/l."""
    keys = {"A": {}, "B": {}, "C": {}, "D": {}}
    for line in keytext(h).splitlines():
        toks = [norm_tok(x) for x in line.split()]
        toks = [x for x in toks if x]
        if len(toks) == 5 and all(x.isdigit() for x in toks[:4]) and toks[4] in ("1", "2", "3", "4"):
            nums = [int(x) for x in toks[:4]]
            if all(1 <= n <= 150 for n in nums):
                for s_, n in zip("ABCD", nums):
                    keys[s_].setdefault(n, "abcd"[int(toks[4]) - 1])
    return keys


def dhc_key(h):
    """Delhi HC model keys: "... SERIES 'A'" headings, then rows of 'Q ans' pairs (answers 1-4; others skipped)."""
    t = keytext(h)
    keys = {}
    parts = re.split(r"(?i)series\s*[,'‘’`I|]\s*([A-H])\s*[,'‘’`I|]", t)
    for i in range(1, len(parts), 2):
        k = keys.setdefault(parts[i], {})
        for line in parts[i + 1].splitlines():
            toks = line.split()
            j = 0
            while j + 1 < len(toks):
                if re.fullmatch(r"\d{1,3}", toks[j]):
                    a = toks[j + 1]
                    m = re.fullmatch(r"\(?([1-4])\)?[^0-9A-Za-z]*", a)
                    if m and (a[0] == "(" or len(a) == 1):
                        k.setdefault(int(toks[j]), "abcd"[int(m.group(1)) - 1])
                    j += 2
                else:
                    j += 1
    return keys


FORMATS = {"dhc": dhc_key, "rhcmap": rhc_map_key, "uppsc": upkey, "rhc": rjs_key, "bpsc": bpsc_key, "rhcseries": rhc_series_key, "rhctable": rhc_table_key}
for l in open(f"{ROOT}/data/official_keys.tsv"):
    if not l.strip() or l.startswith("#"):
        continue
    prefix, h, fmt, series, label = l.rstrip("\n").split("\t")[:5]
    k = FORMATS[fmt](h)
    if series == "auto":
        ids = [q for q in qs if match(prefix, q["id"])]
        series = max(k, key=lambda s_: sum(1 for q in ids if ap.get(q["id"], {}).get("ans") == k[s_].get(q["qno"])))
        print(prefix, "compiled copy matches series", series)
    apply(prefix, k[series], label)

json.dump(out, open(f"{ROOT}/data/a_official.json", "w"))
for r in report: print(r)
