#!/usr/bin/env python3
"""Parse descriptive (mains) papers saved from web pages (text/html/<hash>.txt, from fetch_post.py)
or from clean text layers. Keeps English text only (Hindi/Devanagari and other scripts dropped).

Question headings understood: 'Question 1:', 'Question No. 1', 'Q.1', 'Q1.', 'Q. No. 1', '1.' (sequential).
Sub-parts: '(a)', '(b)', '(i)', 'a.', 'A.'; 'OR' switches to the alternative ('a-or', ...).
Marks: '[20 Marks]', '(10 marks)', trailing '10'.

Usage: parse_html_mains.py file.txt [--paper LABEL] [--ocr] [--debug] -> JSON list of {qno, part, text, marks, paper}
  --ocr: the text is English-only OCR of a bilingual paper (text/ocr/m_<hash>.txt); Hindi lines come out as
         Latin gibberish, so lines are kept only if most of their words are English (wordfreq).
"""
import sys, re, json, os

NONLATIN = re.compile(r"[\u0900-\u097F\u0980-\u09FF\u0A00-\u0A7F\u0A80-\u0AFF\u0B00-\u0B7F\u0B80-\u0BFF\u0C00-\u0C7F\u0C80-\u0CFF\u0D00-\u0D7F]")
QHEAD = re.compile(r"^\s*(?:Question\s*(?:No[.,]?)?|Q\s*\.?\s*(?:No[.,]?)?|Ques\.?)\s*[-–:]?\s*((?:\d|(?<=No\.)[!lI|]|(?<=No\. )[!lI|])\d?)\s*[.:)\-–—]?\s*(.*)$", re.I)
QNUM = re.compile(r"^\s*(\d{1,2})\s*[.)]\s*(\S.*)?$")
QNUM_OCR = re.compile(r"^\s*(\d{1,2}|[Il|]L?)\s*[.,]\s*(\(.*|[A-Z].*)?$")  # '1. (A) <Hindi>' headings; OCR reads 1 as l/I/lL
QCOMBO = re.compile(r"^\s*(?:Q\.?\s*(?:No\.?)?\s*)?([0-9Il]{1,2})\s*[.]?\s*\(\s*([a-hA-H]|i{1,3}|iv|vi{0,3})\s*\)\s*(.*)$")
PART = re.compile(r"^\s*(?:[\(\{]\s*([a-hA-H]|i{1,3}|iv|v|vi{0,3}|ix|x)\s*\)|([a-hA-H])\s*[.)]\s+|(i{1,3}|iv|vi{0,3}|ix|x)\s*[.)]\s+)\s*(.*)$")
LI = re.compile(r"^\s*<li:(\d+):([1aAiIu])>\s*(.*)$")
MARKS = re.compile(r"\s*[\[(]\s*(\d{1,2}(?:\.\d)?)\s*(?:marks?|m)\s*[\])]\s*$|\s*[\[(]\s*marks?\s*[:\-]?\s*(\d{1,2})\s*[\])]\s*$|\s+(\d{1,2})\s*$", re.I)
OR = re.compile(r"^\s*(OR|Or|अथवा)\s*$")
STOP = re.compile(r"^\s*(important links|law library\b|legal bites academy|law aspirants\s*[:–-]|spread the love|read more\s*$|related (posts|articles)|also read\s*:)", re.I)
SKIP = re.compile(r"^\s*(time\s*(allowed)?\s*:|maximum\s+marks|max\.?\s*marks|full marks|total marks|note\s*[:\-]|attempt\b|answer\s+(any|all)\b|all questions|candidates?\b|marks carried|the figures|figures in the|instructions?\b|section\s*[-–—]?\s*[a-d]?\s*$|part\s*[-–—]?\s*[a-d1-4i]*\s*$|paper\s*[-–—]?\s*[ivx\d]*\s*$|title:|source:|click here|download|read more|important links|also read|practice\b|find the|candidates preparing|only practising|here[’']?s\b|join\b|subscribe|share\b|last updated|roll no|no\. of (printed )?pages|\(?\s*english version|in case of any|shall prevail|ii?nd language|time\s*:|marks\s*:|.{0,30}page \d+ of \d+|[A-Z]{2,}[-/ ]?(?:[A-Z]{1,3}[-/ ]?)?\d[-\d/ ]*\s*(page.*)?$|total (no\.? of )?pages)", re.I)


TWO = set("of to in is it be by on or as at an if no so do he we my me up us am".split())


def _good(t):
    from wordfreq import zipf_frequency
    w = t.lower().strip("'’-.,;:()[]“”\"")
    if len(w) == 2:
        return w in TWO
    if len(w) < 2 or not w.replace("'", "").replace("’", "").isalpha():
        return False
    return zipf_frequency(w, "en") >= (3.2 if len(w) == 3 else 2.6)


OCR_MODE = False


def qn(x):
    return int(re.sub(r"[!lI|]", "1", x))


def is_english(s):
    if NONLATIN.search(s):
        return False
    if OCR_MODE:
        toks = re.findall(r"[A-Za-z][A-Za-z'’]*", s)
        toks = [t for t in toks if len(t) >= 2]
        if not toks:
            return False
        good = sum(1 for t in toks if _good(t))
        junk = len(re.findall(r"[^\x00-\x7f“”‘’–—]", s)) + len(re.findall(r"[#@|{}~^]", s))
        sc = good / (len(toks) + junk * 0.5)
        return (sc >= 0.7 and good >= 3) or (sc >= 0.99 and good >= 1 and len(toks) <= 3 and re.match(r"^\s*\(?[A-Ha-h]\)", s) is not None)
    return len(re.findall(r"[A-Za-z]{2,}", s)) >= 2


def trim_tail(s):
    """OCR of bilingual papers sometimes puts the Hindi version on the same line: cut a gibberish tail."""
    toks = s.split()
    if len(toks) < 5:
        return s
    for k in range(len(toks) - 3, 0, -1):  # earliest cut whose tail is mostly gibberish
        pass
    best = len(toks)
    for k in range(2, len(toks) - 2):
        tail = [t for t in toks[k:] if re.search(r"[A-Za-z]{3,}", t)]
        head = [t for t in toks[:k] if re.search(r"[A-Za-z]{3,}", t)]
        if len(tail) >= 3 and head and sum(map(_good, tail)) / len(tail) <= 0.3 and sum(map(_good, head)) / len(head) >= 0.7:
            best = k
            break
    return " ".join(toks[:best])


def parse(path, paper="", debug=False):
    lines = [l.rstrip() for l in open(path, encoding="utf-8")]
    if any(l.startswith("=== PAPER:") for l in lines):
        # a file holding several papers, split by '=== PAPER: <label>' lines ('=== PAPER: SKIP' drops a section)
        import tempfile
        out, label, chunk = [], None, []

        def run():
            if label and label != "SKIP" and chunk:
                with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
                    f.write("\n".join(chunk))
                out.extend(parse(f.name, label, debug))
                os.unlink(f.name)
        for l in lines:
            if l.startswith("=== PAPER:"):
                run()
                label, chunk = l.split(":", 1)[1].strip(), []
            else:
                chunk.append(l)
        run()
        return out
    # start at the first question heading
    start = next((i for i, l in enumerate(lines) if QHEAD.match(l) and qn(QHEAD.match(l).group(1)) == 1), None)
    qstyle = "head"
    combo = [i for i, l in enumerate(lines) if QCOMBO.match(l)]
    if len(combo) >= 3 and (start is None or combo[0] < start) and any(QCOMBO.match(lines[i]).group(1) in ("1", "I", "l") for i in combo):
        # '1(a) text' style (MP mains): question number and part on one line
        start, qstyle = next(i for i in combo if QCOMBO.match(lines[i]).group(1) in ("1", "I", "l")), "combo"
    if start is None and OCR_MODE:
        # bilingual OCR: '1. (A) <Hindi>' then the English parts; take the first '1.' after the 'Note' instructions
        note = next((i for i, l in enumerate(lines) if re.match(r"^\s*Note\s*[:.\-]", l)), 0)
        cand = [i for i, l in enumerate(lines) if i > note and QNUM_OCR.match(l) and re.sub(r"[Il|]L?", "1", QNUM_OCR.match(l).group(1)) == "1"]
        if cand:
            start, qstyle = cand[0], "ocrnum"
    if start is None:
        start = next((i for i, l in enumerate(lines) if QNUM.match(l) and int(QNUM.match(l).group(1)) == 1 and is_english(l)), len(lines))
        qstyle = "num"
    items, cur_q, cur_p, buf, marks, alt = [], None, "", [], None, False
    last_en = False
    prev_bare, skip_block = False, False

    def flush():
        nonlocal buf, marks
        t = re.sub(r"\s+", " ", " ".join(buf)).strip()
        if OCR_MODE:  # section headings in capitals ('CIVIL PROCEDURE CODE, 1908') run into the text before them
            t = re.sub(r"\s+(?:[A-Z][A-Z&().,'\-]+\s+){1,7}[A-Z][A-Z&().,'\-]+(?:,?\s*\d{4})?\.?\s*$", "", t)
        if OCR_MODE:  # stray instruction fragments merged into the text
            t = re.sub(r"(?:\S{1,6}\s+){0,3}(?:question\s+no\.?\s*\d+\s*(?:to\s*\d+)?\s*)?(?:each\s+)?carr(?:y|ies)\s+\d+\s*marks?\.?", "", t, flags=re.I)
            t = re.sub(r"\s*\[?\s*question\s+no\.?\s*\d+\s*\]", "", t, flags=re.I).strip()
        t = re.sub(r"^[.\-–—:)\]]+\s*", "", t)
        if cur_q is not None and len(t) > 12:
            items.append({"qno": cur_q, "part": cur_p, "text": t, "marks": marks, "paper": paper})
        buf, marks = [], None

    for l in lines[start:]:
        s = l.strip()
        if not s:
            continue
        if STOP.match(re.sub(r"^<li:\d+:[1aAiIu]>\s*", "", s)):
            break
        lm = LI.match(s)
        if lm:  # list item: treat as a sub-part label
            n, ty, rest = int(lm.group(1)), lm.group(2), lm.group(3)
            s = (f"({'abcdefgh'[n - 1]}) " if ty in "aA1" and n <= 8 else f"({['i','ii','iii','iv','v','vi','vii','viii'][n - 1]}) " if n <= 8 else "") + rest
        if qstyle == "combo":
            mc = QCOMBO.match(s)
            mn = None if mc else re.match(r"^\s*([0-9Il]{1,2})\s*[.)]?\s+([A-Z\u201c\"'].*)$", s)
            if mn and cur_q is not None and cur_q < int(mn.group(1).replace("I", "1").replace("l", "1")) <= cur_q + 2 and is_english(mn.group(2)):
                # a question without parts ('6. What are ...') in a paper numbered '1(a)', '1(b)'
                flush()
                cur_q, cur_p, alt = int(mn.group(1).replace("I", "1").replace("l", "1")), "", False
                skip_block, prev_bare = False, False
                s = mn.group(2).strip()
                last_en = True
                buf.append(s)
                continue
            if mc and not NONLATIN.search(s[:20]):
                n = int(mc.group(1).replace("I", "1").replace("l", "1"))
                if cur_q is None or cur_q <= n <= cur_q + 2:
                    flush()
                    if n != cur_q:
                        alt = False
                    cur_q, cur_p = n, mc.group(2).lower() + ("-or" if alt else "")
                    s = mc.group(3).strip()
                    bare = not s
                    skip_block = bool(OCR_MODE and bare and prev_bare)
                    prev_bare = bare
                    if skip_block:
                        continue
                    last_en = True
                    mk = MARKS.search(s)
                    if mk and (mk.group(1) or mk.group(2) or mk.group(3)):
                        v = mk.group(1) or mk.group(2) or mk.group(3)
                        if v and int(float(v)) in (2, 3, 4, 5, 6, 8, 10, 12, 15, 16, 20, 25, 30, 40, 50):
                            marks = int(float(v)); s = s[: mk.start()]
                    if s:
                        buf.append(s)
                    continue
        if qstyle == "ocrnum":
            mo = QNUM_OCR.match(s)
            if mo:
                n = int(re.sub(r"[Il|]L?", "1", mo.group(1)))
                if cur_q is None or cur_q < n <= cur_q + 2:
                    flush()
                    cur_q, cur_p, alt = n, "", False
                    s = (mo.group(2) or "").strip()
                    if not s or not is_english(s):
                        last_en = False
                        continue
        m = (QHEAD.match(s) if qstyle == "head" else QNUM.match(s)) if qstyle not in ("combo", "ocrnum") else None
        if m and not NONLATIN.search(s[:20]):
            n = qn(m.group(1))
            rest0 = re.sub(r"^[\]).;:,|\s]+", "", (m.group(2) or "").strip())
            if (qstyle == "head" and cur_q is not None and not (cur_q < n <= cur_q + 2)
                    and re.match(r"^\s*(?:Question|Q\.)", s, re.I) and (not rest0 or re.match(r"^[\[(]?\s*\d{1,2}\s*marks?\s*[\])]?\s*$", rest0, re.I))):
                n = cur_q + 1  # garbled number in a bare 'Question No. x' heading (OCR): it is the next question
            if cur_q is None or cur_q < n <= cur_q + 2 or (skip_block and rest0 and n > cur_q):
                flush()
                bare = not rest0
                # OCR put the numbers of several questions in a column of their own ('Q.1', 'Q.2', ... then all the
                # texts): the texts cannot be matched to numbers, so skip them until a heading with its own text
                skip_block = bool(OCR_MODE and bare and prev_bare)
                prev_bare = bare
                cur_q, cur_p, alt = n, "", False
                s = (m.group(2) or "").strip()
                mk0 = re.match(r"^[\[(]?\s*(\d{1,2})\s*marks?\s*[\])]?\s*$", s, re.I)
                if mk0:
                    marks = int(mk0.group(1)); s = ""
                if not s:
                    continue
        else:
            if m is None and s and not NONLATIN.search(s) and re.search(r"[A-Za-z]{3}", s):
                prev_bare = False if not skip_block else prev_bare
        if skip_block:
            if skip_block and m is None:
                continue
        if OR.match(s):
            if cur_q is not None:
                flush(); alt = True
                cur_p = "or"
            continue
        if not is_english(s):
            # OCR: a short all-English line right after English text is a continuation ('national emergency.')
            toks = [t for t in re.findall(r"[A-Za-z][A-Za-z'’]*", s) if len(t) >= 2]
            if not (OCR_MODE and last_en and toks and len(toks) <= 4 and all(_good(t) for t in toks) and not NONLATIN.search(s)):
                last_en = False
                continue
        last_en = True
        if OCR_MODE:
            s = trim_tail(s)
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
            if len(st) < 3000:  # fact patterns shared by sub-questions are needed to answer them
                rec["lead"] = st
        out.append(rec)
    # OCR lost the number of a short-notes question that follows an unparted one: split it off as the next question
    if OCR_MODE:
        extra = []
        nums = {r["qno"] for r in out}
        for r in out:
            m_ = re.search(r"(?<=[?.|])\s+(Write\s+short[- ]?notes?\s+on\b.*)$", r["text"], re.I)
            if m_ and r["part"] == "" and r["qno"] + 1 not in nums:
                r["text"] = r["text"][: m_.start()].strip()
                extra.append({**r, "qno": r["qno"] + 1, "text": m_.group(1), "marks": None})
        out = sorted(out + extra, key=lambda r: r["qno"])
    # judgment/order-writing questions: the 'parts' are drafting instructions around one fact pattern -> one question
    DRAFT = re.compile(r"(?i)\b(draft|write|prepare|deliver)\b.{0,25}\b(judg(e)?ment|order|charge|plaint|written statement)")
    merged = []
    for q_ in sorted({r["qno"] for r in out}, key=lambda x: [r["qno"] for r in out].index(x)):
        grp = [r for r in out if r["qno"] == q_]
        lead = grp[0].get("lead", "")
        if len(grp) > 1 and lead and DRAFT.search(lead) and sum(len(r["text"]) < 160 for r in grp) >= len(grp) - 1:
            rec = dict(grp[0]); rec.pop("lead", None)
            rec["part"] = ""
            rec["text"] = lead + " " + " ".join(f"({r['part']}) {r['text']}" for r in grp)
            rec["marks"] = next((r["marks"] for r in grp if r["marks"]), None)
            merged.append(rec)
        else:
            merged.extend(grp)
    out = merged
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
    OCR_MODE = "--ocr" in sys.argv
    paper = sys.argv[sys.argv.index("--paper") + 1] if "--paper" in sys.argv else ""
    json.dump(parse(sys.argv[1], paper, "--debug" in sys.argv), sys.stdout, ensure_ascii=False, indent=1)
