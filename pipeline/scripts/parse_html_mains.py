#!/usr/bin/env python3
"""Parse descriptive (mains) papers saved from web pages (text/html/<hash>.txt, from fetch_post.py)
or from clean text layers. Keeps English text only (Hindi/Devanagari and other scripts dropped).

Question headings understood: 'Question 1:', 'Question No. 1', 'Q.1', 'Q1.', 'Q. No. 1', '1.' (sequential).
Sub-parts: '(a)', '(b)', '(i)', 'a.', 'A.'; 'OR' switches to the alternative ('a-or', ...).
Marks: '[20 Marks]', '(10 marks)', trailing '10'.

Usage: parse_html_mains.py file.txt [--paper LABEL] [--debug] -> JSON list of {qno, part, text, marks, paper}
"""
import sys, re, json

NONLATIN = re.compile(r"[\u0900-\u097F\u0980-\u09FF\u0A00-\u0A7F\u0A80-\u0AFF\u0B00-\u0B7F\u0B80-\u0BFF\u0C00-\u0C7F\u0C80-\u0CFF\u0D00-\u0D7F]")
QHEAD = re.compile(r"^\s*(?:Question\s*(?:No\.?)?|Q\s*\.?\s*(?:No\.?)?|Ques\.?)\s*(\d{1,2})\s*[.:)\-–—]?\s*(.*)$", re.I)
QNUM = re.compile(r"^\s*(\d{1,2})\s*[.)]\s*(\S.*)?$")
PART = re.compile(r"^\s*(?:\(\s*([a-hA-H]|i{1,3}|iv|v|vi{0,3}|ix|x)\s*\)|([a-hA-H])\s*[.)]\s+|(i{1,3}|iv|vi{0,3}|ix|x)\s*[.)]\s+)\s*(.*)$")
LI = re.compile(r"^\s*<li:(\d+):([1aAiIu])>\s*(.*)$")
MARKS = re.compile(r"\s*[\[(]\s*(\d{1,2}(?:\.\d)?)\s*(?:marks?|m)\s*[\])]\s*$|\s*[\[(]\s*marks?\s*[:\-]?\s*(\d{1,2})\s*[\])]\s*$|\s+(\d{1,2})\s*$", re.I)
OR = re.compile(r"^\s*(OR|Or|अथवा)\s*$")
SKIP = re.compile(r"^\s*(time\s*(allowed)?\s*:|maximum\s+marks|max\.?\s*marks|full marks|total marks|note\s*[:\-]|attempt\b|answer\s+(any|all)\b|all questions|candidates?\b|marks carried|the figures|figures in the|instructions?\b|section\s*[-–—]?\s*[a-d]?\s*$|part\s*[-–—]?\s*[a-d1-4i]*\s*$|paper\s*[-–—]?\s*[ivx\d]*\s*$|title:|source:|click here|download|read more|important links|also read|practice\b|find the|candidates preparing|only practising|here[’']?s\b|join\b|subscribe|share\b|last updated|roll no|no\. of (printed )?pages|\(?\s*english version|in case of any|shall prevail|ii?nd language|time\s*:|marks\s*:)", re.I)


def is_english(s):
    if NONLATIN.search(s):
        return False
    return len(re.findall(r"[A-Za-z]{2,}", s)) >= 2


def parse(path, paper="", debug=False):
    lines = [l.rstrip() for l in open(path, encoding="utf-8")]
    # start at the first question heading
    start = next((i for i, l in enumerate(lines) if QHEAD.match(l) and int(QHEAD.match(l).group(1)) == 1), None)
    qstyle = "head"
    if start is None:
        start = next((i for i, l in enumerate(lines) if QNUM.match(l) and int(QNUM.match(l).group(1)) == 1 and is_english(l)), len(lines))
        qstyle = "num"
    items, cur_q, cur_p, buf, marks, alt = [], None, "", [], None, False

    def flush():
        nonlocal buf, marks
        t = re.sub(r"\s+", " ", " ".join(buf)).strip()
        if cur_q is not None and len(t) > 12:
            items.append({"qno": cur_q, "part": cur_p, "text": t, "marks": marks, "paper": paper})
        buf, marks = [], None

    for l in lines[start:]:
        s = l.strip()
        if not s:
            continue
        lm = LI.match(s)
        if lm:  # list item: treat as a sub-part label
            n, ty, rest = int(lm.group(1)), lm.group(2), lm.group(3)
            s = (f"({'abcdefgh'[n - 1]}) " if ty in "aA1" and n <= 8 else f"({['i','ii','iii','iv','v','vi','vii','viii'][n - 1]}) " if n <= 8 else "") + rest
        m = QHEAD.match(s) if qstyle == "head" else QNUM.match(s)
        if m and not NONLATIN.search(s[:20]):
            n = int(m.group(1))
            if cur_q is None or cur_q < n <= cur_q + 2:
                flush()
                cur_q, cur_p, alt = n, "", False
                s = (m.group(2) or "").strip()
                if not s:
                    continue
        if OR.match(s):
            if cur_q is not None:
                flush(); alt = True
                cur_p = "or"
            continue
        if not is_english(s):
            continue
        if SKIP.match(s) and len(s) < 160:
            continue
        pm = PART.match(s)
        if pm and cur_q is not None:
            lab = (pm.group(1) or pm.group(2) or pm.group(3)).lower()
            rest = pm.group(4)
            flush()
            if re.fullmatch(r"i{1,3}|iv|vi{0,3}|ix|x", lab) and cur_p and cur_p[0] in "abcdefgh" and not (lab == "i" and cur_p.split(".")[0].rstrip("-or") == "h"):
                cur_p = cur_p.split(".")[0] + "." + lab
            else:
                cur_p = lab + ("-or" if alt else "")
            s = rest
            pm2 = PART.match(s)
            if pm2 and re.fullmatch(r"i{1,3}|iv|vi{0,3}|ix|x", (pm2.group(1) or pm2.group(3) or "").lower()):
                cur_p = cur_p.split("-")[0] + "." + (pm2.group(1) or pm2.group(3)).lower() + ("-or" if alt else "")
                s = pm2.group(4)
            if not s.strip():
                continue
        elif alt and cur_p in ("", "or") and not buf:
            cur_p = "or"
        mk = MARKS.search(s)
        if mk:
            v = mk.group(1) or mk.group(2) or mk.group(3)
            try:
                v = int(float(v))
            except ValueError:
                v = None
            if v and (mk.group(1) or mk.group(2) or v in (2, 3, 4, 5, 6, 8, 10, 12, 15, 16, 20, 25, 30, 40)):
                marks = v
                s = s[: mk.start()]
        if debug:
            print(f"q={cur_q}{cur_p} | {s[:100]}", file=sys.stderr)
        buf.append(s.strip())
    flush()
    # a question's stem (no part) followed by parts: attach as 'lead'
    out, stems = [], {}
    for it in items:
        if it["part"] == "":
            stems.setdefault(it["qno"], []).append(it["text"])
    for it in items:
        if it["part"] == "" and any(o["qno"] == it["qno"] and o["part"] for o in items):
            continue
        rec = dict(it)
        if it["part"] and it["qno"] in stems:
            st = " ".join(stems[it["qno"]])
            if len(st) < 400:
                rec["lead"] = st
        out.append(rec)
    # merge duplicate (qno, part) records
    seen, final = {}, []
    for r in out:
        k = (r["qno"], r["part"])
        if k in seen:
            seen[k]["text"] += " " + r["text"]
            seen[k]["marks"] = seen[k]["marks"] or r["marks"]
            continue
        seen[k] = r
        final.append(r)
    return final


if __name__ == "__main__":
    paper = sys.argv[sys.argv.index("--paper") + 1] if "--paper" in sys.argv else ""
    json.dump(parse(sys.argv[1], paper, "--debug" in sys.argv), sys.stdout, ensure_ascii=False, indent=1)
