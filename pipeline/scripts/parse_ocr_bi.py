#!/usr/bin/env python3
"""Parse OCR text (eng+hin) of bilingual MCQ booklets: each question number is followed by a
Hindi version and an English version, each with options (1)-(4) or (a)-(d).
Keeps the English version only.  Usage: parse_ocr_bi.py ocr.txt [--debug] -> JSON"""
import sys, re, json
from wordfreq import zipf_frequency

DEV = re.compile(r"[\u0900-\u097F]")
QN = re.compile(r"^\s*(\d{1,3})\s*[.,]\s+(.*)$")
OPTM = re.compile(r"^\s*[\(\[{]?\s*([1-4IlL|]|[a-dA-D])\s*[\)\]}]\s*(.*)$")
JUNK = re.compile(r"^.{0,40}\d{2}\s*/\s*[A-Z]{3}\s*/\s*PT\s*-\s*\d{4}|^\s*(.{0,12}series\s*.{0,6}$|\[?\s*series|\[?js\s*\d|page\s*\d|=====PAGE|space for rough|rough work|p\.?\s*t\.?\s*o|\d{1,2}\s*$|[\[\]|_\-—=\s.,]*$)", re.I)


def en_ok(s):
    toks = [t.lower() for t in re.findall(r"[A-Za-z]{3,}", s)]
    if not toks:
        return bool(re.search(r"[A-Za-z0-9]", s)) and not DEV.search(s)
    good = sum(1 for t in toks if zipf_frequency(t, "en") >= 1.5)
    return good / len(toks) >= 0.6


def optnum(c):
    c = {"I": "1", "l": "1", "L": "1", "|": "1"}.get(c, c)
    return "abcd"[int(c) - 1] if c.isdigit() else c.lower()


RESTART = True  # --norestart: the text starts at question 1 (cover cut off), so '1.' inside a question is a statement


def parse(path, debug=False):
    lines = [l.rstrip() for l in open(path, encoding="utf-8", errors="ignore")]
    blocks, cur, expect = [], None, 1
    for l in lines:
        if not l.strip() or JUNK.match(l):
            continue
        m = QN.match(l)
        if m:
            n = int(m.group(1))
            if n == 1 and cur is not None and cur["qno"] < 20 and len(blocks) < 20 and RESTART:
                blocks, cur, expect = [], None, 1  # numbered instructions on the cover: start again
            if n == expect or (cur is not None and expect < n <= expect + 2):
                if cur:
                    blocks.append(cur)
                cur = {"qno": n, "lines": []}
                expect = n + 1
                rest = m.group(2)
                if rest.strip():
                    cur["lines"].append(rest)
                continue
        if cur is not None:
            cur["lines"].append(l)
    if cur:
        blocks.append(cur)
    out = []
    for b in blocks:
        en = [l for l in b["lines"] if not DEV.search(l) and (en_ok(l) or OPTM.match(l))]
        # tag lines
        tagged = []
        for l in en:
            om = OPTM.match(l)
            if om:
                tagged.append(("o", optnum(om.group(1)), om.group(2)))
            else:
                tagged.append(("t", None, l.strip()))
        # find last complete a..d sequence
        idx = [i for i, t in enumerate(tagged) if t[0] == "o" and t[1] == "a"]
        best = None
        for i in idx:
            want, seq = "b", [i]
            for j in range(i + 1, len(tagged)):
                if tagged[j][0] == "o":
                    if tagged[j][1] == want:
                        seq.append(j); want = chr(ord(want) + 1)
                        if want == "e":
                            break
                    elif tagged[j][1] == "a":
                        break
            if len(seq) == 4:
                best = seq
        opts, stem = {}, ""
        if best:
            for k, i in enumerate(best):
                end = best[k + 1] if k < 3 else len(tagged)
                txt = [tagged[i][2]] + [t[2] for t in tagged[i + 1:end] if t[0] == "t"]
                if k == 3:  # last option: stop at first line that looks like a new sentence block (rare)
                    txt = txt[:3]
                opts["abcd"[k]] = re.sub(r"\s+", " ", " ".join(txt)).strip()
            # stem: text lines before best[0], back to previous option line
            j = best[0] - 1
            st = []
            while j >= 0 and tagged[j][0] == "t":
                st.append(tagged[j][2]); j -= 1
            stem = " ".join(reversed(st)).strip()
        if debug:
            print(b["qno"], "|", stem[:80], "|", list(opts.values())[:2], file=sys.stderr)
        out.append({"qno": b["qno"], "stem": stem, "options": opts, "ans": None, "section": "", "page": 0})
    return out


if __name__ == "__main__":
    RESTART = "--norestart" not in sys.argv
    json.dump(parse(sys.argv[1], "--debug" in sys.argv), sys.stdout, ensure_ascii=False, indent=1)
