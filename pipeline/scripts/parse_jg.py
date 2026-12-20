#!/usr/bin/env python3
"""Parse typeset two-column MCQ papers (Judiciary-Gold style: 'N. stem (a)..(d) Ans. x')
into question records.

Usage: parse_jg.py file.pdf [--debug]  -> JSON list on stdout
Each record: {qno, stem, options:{a,b,c,d}, ans, section, page}
"""
import sys, re, json
import pdfplumber

HDR = re.compile(r"space for rough|rough wo?r?k|judiciary\s*gold|replication or other|prohibited by the copyright|copyright laws|page \d+ of \d+|^\s*\d{1,3}\s*$|official paper|@judiciary|toprankers|^\s*prelims\s*$|judiciarygold|www\.|\.com\b", re.I)
SECTION = re.compile(r"^\s*(?:part|section)?\s*[-–:]?\s*(general knowledge|general studies|english( language)?|computer|current affairs|reasoning|law|hindi|elementary|aptitude|legal aptitude|general english|gk)\b[^a-z]{0,20}$", re.I)
QSTART = re.compile(r"^\s*(\d{1,3})\s*[.)]\s*(.*)$")
ANS = re.compile(r"^\s*Ans(?:wer)?\s*[.:\-]*\s*\(?\s*([a-eA-E1-5])\s*\)?\s*\.?\s*(.*)$")
OPT = re.compile(r"(?:(?<=\s)|^)\(\s*([a-dA-D])\s*\)\s*")


def page_lines(page):
    words = page.extract_words(keep_blank_chars=False, use_text_flow=False, x_tolerance=1.5, y_tolerance=3)
    if not words:
        return []
    w = page.width
    best = None
    # 1) right-column question numbers: tokens like '14.' sitting in the middle band
    nums = [wd["x0"] for wd in words if re.match(r"^\d{1,3}[.)]$", wd["text"]) and w * 0.33 < wd["x0"] < w * 0.67]
    cands = []
    for x0 in set(round(n, 1) for n in nums):
        x = x0 - 0.5
        cross = sum(1 for wd in words if wd["x0"] < x < wd["x1"])
        cnt = sum(1 for n in nums if abs(n - x0) < 3)
        cands.append((cross, -cnt, x))
    ok_c = sorted([c for c in cands if c[0] <= 2], key=lambda c: c[2])
    if ok_c:
        best = (0, ok_c[0][2], "num")
    # 2) otherwise a clean vertical gap near the middle
    if best is None:
        for x in range(int(w * 0.38), int(w * 0.62), 2):
            cross = sum(1 for wd in words if wd["x0"] < x < wd["x1"])
            if cross == 0:
                left = sum(1 for wd in words if wd["x1"] <= x)
                right = sum(1 for wd in words if wd["x0"] >= x)
                if left > 15 and right > 15:
                    score = abs(x - w / 2)
                    if best is None or score < best[0]:
                        best = (score, x)
    if best is None:
        cols = [words]
    else:
        sp = best[1]
        L = [wd for wd in words if (wd["x0"] + wd["x1"]) / 2 < sp]
        R = [wd for wd in words if (wd["x0"] + wd["x1"]) / 2 >= sp]
        # right-column question numbers that sit just left of the split belong to the right column
        mv = [] if len(best) > 2 else [wd for wd in L if re.match(r"^\d{1,3}[.)]$", wd["text"]) and wd["x0"] > sp - 45 and wd["x0"] > w * 0.33]
        if mv:
            L = [wd for wd in L if wd not in mv]
            R = R + mv
        cols = [L, R]
    out = []
    for col in cols:
        if not col:
            continue
        numx = [wd["x0"] for wd in col if re.match(r"^\d{1,3}[.)]$", wd["text"])]
        minx = min(numx) if numx else min(wd["x0"] for wd in col)
        col.sort(key=lambda d: (round(d["top"]), d["x0"]))
        lines = []
        for wd in col:
            if lines and abs(wd["top"] - lines[-1]["top"]) <= 3:
                lines[-1]["words"].append(wd)
            else:
                lines.append({"top": wd["top"], "words": [wd]})
        for ln in lines:
            ws = sorted(ln["words"], key=lambda d: d["x0"])
            txt = ""
            prev = None
            for wd in ws:
                if prev is not None:
                    gap = wd["x0"] - prev["x1"]
                    txt += "   " if gap > 12 else " "
                txt += wd["text"]
                prev = wd
            out.append((ws[0]["x0"] - minx, txt))
    return out


def norm(s):
    s = s.translate(str.maketrans("аеосрх", "aeocpx"))
    s = re.sub(r"[\u0900-\u097F]+", "", s)
    s = s.replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u2013", "-").replace("\u2014", "-").replace("\ufb01", "fi").replace("\ufb02", "fl")
    return s


def parse(path, debug=False):
    stream = []
    with pdfplumber.open(path) as pdf:
        for pno, page in enumerate(pdf.pages, 1):
            for indent, txt in page_lines(page):
                txt = norm(txt)
                if HDR.search(txt) and len(txt) < 140:
                    continue
                stream.append((pno, indent, txt))
    qs = []
    cur = None
    expect = 1
    section = ""
    keymode = False
    keymap = {}
    for pno, indent, txt in stream:
        if re.search(r"Q\.?\s*No\.?\s*Ans", txt) or re.search(r"^\s*ANSWER\s+KEY\s*:?\s*$", txt):
            keymode = True
        if keymode:
            for n_, a_ in re.findall(r"\b(\d{1,3})\s*[.)-]?\s*\(?\s*([a-dA-D])\s*\)", txt):
                keymap.setdefault(int(n_), a_.lower())
            continue
        if debug:
            print(f"[{pno:>2} {indent:5.1f}] {txt}", file=sys.stderr)
        sm = SECTION.match(txt)
        if sm and (cur is None or cur.get("ans")):
            section = sm.group(1).title()
            continue
        m = QSTART.match(txt)
        if m and -6 < indent < 14:
            n = int(m.group(1))
            if n == 1 and cur is not None and cur["qno"] < 20 and len(qs) < 20 and not any(q.get("ans") for q in qs + [cur]):
                qs, cur, expect = [], None, 1  # numbered cover instructions: start again
            ok = (n == expect) or (cur is not None and cur.get("ans") and expect - 2 <= n <= expect + 3)
            if ok:
                if cur:
                    qs.append(cur)
                cur = {"qno": n, "lines": [m.group(2)] if m.group(2).strip() else [], "ans": None, "section": section, "page": pno, "tail": []}
                expect = max(expect, n + 1)
                continue
        m2 = re.match(r"^\s*(\d{1,3})\s+([A-Z'\"].*)$", txt)
        if m2 and cur is not None and int(m2.group(1)) == expect and -6 < indent < 14 and any(re.match(r"^\s*\(?[dD][.)]", l) for l in cur["lines"]):
            qs.append(cur)
            n = int(m2.group(1))
            cur = {"qno": n, "lines": [m2.group(2)], "ans": None, "section": section, "page": pno, "tail": []}
            expect = n + 1
            continue
        if cur is None:
            continue
        a = ANS.match(txt)
        if a and cur["ans"] is None:
            cur["ans"] = a.group(1).lower()
            if a.group(2).strip():
                cur["tail"].append(a.group(2))
            continue
        if cur["ans"] is not None:
            cur["tail"].append(txt)  # explanation / stray text after answer
        else:
            cur["lines"].append(txt)
    if cur:
        qs.append(cur)
    if keymap:
        for q in qs:
            if q["ans"] is None and q["qno"] in keymap:
                q["ans"] = keymap[q["qno"]]
    return [finish(q) for q in qs]


STRUCT = re.compile(r"^\s*(\(?[ivx]{1,4}[.)]|\(?\d{1,2}[.)]|[A-D][.)]|List|Codes?\s*:|Code\s*:|Assertion|Reason|Statement|Column|[A-D]\s{2,}|\(?[A-D]\)?\s+\S.*\s{3,})", re.I)


def finish(q):
    lines = [l.rstrip() for l in q["lines"] if l.strip()]
    # split stem vs options: first line containing (a)
    body = []
    for l in lines:
        if body and (STRUCT.match(l) or re.match(r"^\s*\(\s*[a-dA-D]\s*\)", l)):
            body.append("\n" + l.strip())
        else:
            body.append((" " if body else "") + l.strip())
    text = "".join(body)
    # locate options: last occurrence sequence of (a) ... (b) ... (c) ... (d)
    opts = {}
    stem = text
    idx = [(m.start(), m.end(), m.group(1).lower()) for m in OPT.finditer(text)]
    # choose the last 'a' that is followed by b, c, d in order
    best = None
    for i, (s, e, l) in enumerate(idx):
        if l != "a":
            continue
        seq = [idx[i]]
        want = "b"
        for j in range(i + 1, len(idx)):
            if idx[j][2] == want:
                seq.append(idx[j])
                want = chr(ord(want) + 1)
                if want == "e":
                    break
        if len(seq) == 4:
            best = seq
    if not best:
        idx2 = [(m.start(), m.end(), m.group(1).lower()) for m in re.finditer(r"(?:^|\n)\s*([A-Da-d])[.)]\s+", text)]
        for i, (s_, e_, l_) in enumerate(idx2):
            if l_ == "a" and i + 3 < len(idx2) and [x[2] for x in idx2[i:i + 4]] == ["a", "b", "c", "d"]:
                best = idx2[i:i + 4]
    if not best and len(idx) >= 4:
        # source typo (e.g. two '(b)'): take the last four markers in order
        cand = idx[-4:]
        if cand[0][2] in "ab" and text[cand[0][0]:].count("(") < 12:
            best = [(a_, b_, "abcd"[k]) for k, (a_, b_, _) in enumerate(cand)]
    if best:
        stem = text[: best[0][0]]
        for k, (s, e, l) in enumerate(best):
            end = best[k + 1][0] if k + 1 < 4 else len(text)
            opts[l] = re.sub(r"\s+", " ", text[e:end]).strip()
    if "d" in opts:
        me = re.search(r"\(\s*[eE]\s*\)\s*", opts["d"])
        if me:
            opts["e"] = opts["d"][me.end():].strip()
            opts["d"] = opts["d"][: me.start()].strip()
    stem = re.sub(r"[ \t]+", " ", stem).strip()
    stem = re.sub(r"\n\s+", "\n", stem)
    rec = {"qno": q["qno"], "stem": stem, "options": opts, "ans": q["ans"], "section": q["section"], "page": q["page"]}
    tail = " ".join(q["tail"]).strip()
    if tail:
        rec["tail"] = tail[:400]
    return rec


if __name__ == "__main__":
    recs = parse(sys.argv[1], debug="--debug" in sys.argv)
    json.dump(recs, sys.stdout, ensure_ascii=False, indent=1)
