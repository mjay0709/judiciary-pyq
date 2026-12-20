#!/usr/bin/env python3
"""Extract English descriptive questions from (often bilingual, OCR'd) mains papers.

Usage: parse_mains.py file.pdf [--ocr] [--debug] -> JSON list of
  {qno, part, text, marks}
Hindi / garbled lines are dropped; English lines are grouped under the current
question number and sub-part ((a), (b), (i) ...).
"""
import sys, re, json, subprocess, os, tempfile
from wordfreq import zipf_frequency

SKIP = re.compile(r"roll no|answer.?book|legib|identif|candidature|ambiguity|one language|supplementary sheet|calculator|rough work|total no\.? of questions|printed pages|time allowed|maximum marks|^\s*note\b|candidates? (should|have to|must)|attempt (any|six|five|all)|marks carried|word limit|specific instructions|question-cum-answer|struck off|sequential order|replication or other|copyright laws|judiciary\s*gold|page \d+ of|toprankers|all questions are compulsory|^\s*section\s*[-–—]?\s*[a-d]\s*$|^\s*(part|section)\b.{0,20}$|answer (any|all)|^\s*p\.?\s*t\.?\s*o\.?\s*$|english version|hindi version|in case of any|shall prevail|^\s*[A-Z]{2,}[-/ ]?[A-Z]*-\d+\s*$", re.I)
QNUM = re.compile(r"^\s{0,12}(?:Q\.?\s*)?(\d{1,2})\s*[.)]\s*(.*)$")
PART = re.compile(r"^\s*\(\s*([a-hA-H]|i{1,3}|iv|v|vi{0,3}|ix|x)\s*\)\s*(.*)$")
TRAIL_MARKS = re.compile(r"\s+(\d{1,2})\s*$")


def english_score(line):
    toks = re.findall(r"[A-Za-z][A-Za-z'’\-]*", line)
    if not toks:
        return 0.0, 0
    long = [t.lower().strip("'’-") for t in toks if len(t.strip("'’-")) >= 3]
    if not long:
        return 0.0, 0
    good = sum(1 for t in long if zipf_frequency(t, "en") >= 2.3)
    junk = len(re.findall(r"[^\x00-\x7f]", line)) + len(re.findall(r"\b[A-Za-z]*\d+[A-Za-z]+\w*\b", line))
    return good / (len(long) + junk * 0.5), good


def get_text(path, ocr=False):
    if not ocr:
        return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout
    # OCR text is cached in text/ocr/m_<hash>.txt (committed) so the parser can be re-run cheaply
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    cache = os.path.join(root, "text", "ocr", "m_" + os.path.basename(path).rsplit(".", 1)[0] + ".txt")
    if os.path.exists(cache) and os.path.getsize(cache) > 0:
        return open(cache, encoding="utf-8").read()
    out = []
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["pdftoppm", "-r", "300", "-gray", path, os.path.join(td, "p")], check=True)
        for f in sorted(os.listdir(td)):
            r = subprocess.run(["tesseract", os.path.join(td, f), "-", "-l", "eng", "--psm", "4"], capture_output=True, text=True)
            out.append(r.stdout)
    t = "\n".join(out)
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    open(cache, "w", encoding="utf-8").write(t)
    return t


def parse(path, ocr=False, debug=False):
    text = get_text(path, ocr)
    items, cur_q, cur_p, buf, marks = [], None, "", [], None
    last_en = False
    paper, skip_paper = "", False
    closed = False

    def nxt(lab):
        if not lab:
            return "a"
        base = lab.split(".")[0]
        if len(base) == 1 and base in "abcdefg":
            return chr(ord(base) + 1)
        return lab + "'"

    def setpart(lab):
        nonlocal cur_p
        if re.fullmatch(r"i{1,3}|iv|v|vi{0,3}|ix|x", lab) and cur_p and cur_p[0] in "abcdefgh" and not (lab == "i" and cur_p.split(".")[0] == "h"):
            cur_p = cur_p.split(".")[0] + "." + lab
        else:
            cur_p = lab

    def flush():
        nonlocal buf, marks
        t = " ".join(buf).strip()
        t = re.sub(r"\s+", " ", t)
        if cur_q is not None and len(t) > 12:
            if english_score(t)[0] >= 0.75:
                items.append({"qno": cur_q, "part": cur_p, "text": t, "marks": marks, "paper": paper})
        buf, marks = [], None

    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        pp = re.match(r"^\s*(LAW\s+)?PAPER\s*[-–—:－]?\s*([IVX]{1,4}|\d)\b\s*[-–—:]?\s*[({\[]?\s*([A-Za-z ,&\-()]{0,80})", line)
        if pp and len(line.strip()) < 120:
            flush()
            nm = pp.group(3).strip(" ({[]})-")
            paper = (("Law " if pp.group(1) else "") + "Paper " + pp.group(2) + (" - " + nm.title() if nm else "")).strip()
            skip_paper = bool(re.search(r"general knowledge|general studies|language|english|hindi|essay|translation|precis|judgment writing", paper, re.I))
            cur_q, cur_p = None, ""
            continue
        if skip_paper:
            continue
        if SKIP.search(line):
            continue
        m = QNUM.match(line)
        if m:
            n = int(m.group(1))
            if 1 <= n <= 15 and (cur_q is None or n == cur_q + 1 or (n > cur_q and n <= cur_q + 2)):
                flush()
                cur_q, cur_p = n, ""
                closed = False
                line = m.group(2)
                if not line.strip():
                    last_en = False
                    continue
        sc, good = english_score(line)
        is_en = (sc >= 0.75 and good >= 3) or (last_en and sc >= 0.8 and good >= 1)
        if debug:
            print(f"{'EN' if is_en else '--'} {sc:.2f} q={cur_q}{cur_p} | {line[:110]}", file=sys.stderr)
        if not is_en:
            pmh = PART.match(line.strip())
            if pmh and cur_q is not None:
                flush()
                setpart(pmh.group(1).lower())
                closed = False
            last_en = False
            continue
        last_en = True
        pm = PART.match(line)
        if pm:
            flush()
            if cur_q is None:
                cur_q = 1
            setpart(pm.group(1).lower())
            closed = False
            line = pm.group(2)
            # nested '(b) (i)' -> part b.i
            pm2 = PART.match(line) if pm else None
            if pm2:
                cur_p += "." + pm2.group(1).lower()
                line = pm2.group(2)
        if closed and not pm and buf:
            flush()
            cur_p = nxt(cur_p)
        closed = False
        mk = TRAIL_MARKS.search(line)
        if mk and int(mk.group(1)) in (2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 16, 20, 25, 30, 40):
            marks = int(mk.group(1))
            line = line[: mk.start()]
            closed = True
        buf.append(line.strip())
    flush()
    # merge stem-only items (no part) into following parts of same question
    out = []
    stems = {}
    for it in items:
        if it["part"] == "":
            stems.setdefault(it["qno"], []).append(it)
    for it in items:
        if it["part"] == "" and any(o["qno"] == it["qno"] and o["part"] for o in items):
            continue
        rec = dict(it)
        if it["part"] and it["qno"] in stems:
            st = " ".join(s["text"] for s in stems[it["qno"]])
            if len(st) < 260 and english_score(st)[0] >= 0.8:
                rec["lead"] = st
        out.append(rec)
    return out


if __name__ == "__main__":
    recs = parse(sys.argv[1], ocr="--ocr" in sys.argv, debug="--debug" in sys.argv)
    json.dump(recs, sys.stdout, ensure_ascii=False, indent=1)
