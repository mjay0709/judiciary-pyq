#!/usr/bin/env python3
"""Parse MCQ papers saved from web pages (text/html/<hash>.txt, made by fetch_post.py).

Handles the usual layouts of transcribed papers:
  '1. stem' / 'Q1. stem' / 'Q 1. stem' question lines;
  options as '(a) ..', 'a. ..', 'A) ..', '(1) ..' lines or as list items '<li:N:T> ..';
  answers inline ('Answer: (d)', 'Ans. 3', 'Correct Answer: B') or in an 'Answer Key' list at the end.
Anything after an inline answer (explanations) is dropped.

Usage: parse_html_mcq.py text/html/<hash>.txt [--debug] [--from N] -> JSON list on stdout
Each record: {qno, stem, options:{a,b,c,d[,e]}, ans, section, page}
"""
import sys, re, json

QSTART = re.compile(r"^\s*(?:Q(?:uestion)?\s*\.?\s*(?:No\.?)?\s*)?(\d{1,3})\s*[.):]\s*(\S.*)?$", re.I)
QSTART_STRICT = re.compile(r"^\s*Q(?:uestion)?\s*\.?\s*(?:No\.?)?\s*(\d{1,3})\s*[.):]?\s*(\S.*)?$", re.I)
ANS = re.compile(r"^\s*(?:correct\s+)?(?:ans(?:wer)?|key)\s*(?:key)?\s*(?:is)?\s*[:.\-–—]*\s*(?:option\s*)?[\(\[]?\s*([a-eA-E1-5])\s*[\)\]]?(?=$|[\s.,:;\-–—)])", re.I)
EXPL = re.compile(r"^\s*(explanation|explaination|solution|reason|hint|note|rationale)\b\s*[:.\-–—]", re.I)
KEYHDR = re.compile(r"^\s*(answer\s*key|answers?\s*:?\s*$|key\s*:?\s*$|answer\s+sheet)", re.I)
OPT = re.compile(r"^\s*(?:\(\s*([a-eA-E1-5])\s*\)|([a-eA-E1-5])\s*[.)]|\[\s*([a-eA-E])\s*\])\s*(.*)$")
LI = re.compile(r"^\s*<li:(\d+):([1aAiIu])>\s*(.*)$")
JUNK = re.compile(r"^\s*(click here|download|read more|important links|also read|join |practice |find the|subscribe|share this|telegram|whatsapp|advertisement|last updated|related|you may also|explore|\[?\s*toc|table of contents)", re.I)


def norm_ans(a):
    a = a.strip().lower()
    return "abcde"[int(a) - 1] if a.isdigit() else a


def letter(c):
    c = c.lower()
    return "abcde"[int(c) - 1] if c.isdigit() else c


def parse(path, debug=False, start_at=1, after=None):
    lines = [l.rstrip() for l in open(path, encoding="utf-8")]
    if after:  # only the part of the page after this heading (e.g. 'Paper 2: Law')
        k = next((i for i, l in enumerate(lines) if l.strip().lower().startswith(after.lower())), None)
        if k is None:
            sys.exit(f"heading not found: {after}")
        lines = lines[k + 1:]
    # find the answer-key section at the end (only if it looks like a list of 'n. x' pairs)
    keymap, key_from = {}, len(lines)
    for i in range(len(lines) - 1, -1, -1):
        if KEYHDR.match(lines[i]):
            pairs = {}
            for l in lines[i + 1:]:
                for n_, a_ in re.findall(r"\b(\d{1,3})\s*[.):\-–]?\s*\(?\s*([a-dA-D1-4])\s*\)?(?=$|[\s.,;|])", l.replace("\t", " ")):
                    pairs.setdefault(int(n_), norm_ans(a_))
            if len(pairs) < 10:  # table read column by column: '19', 'D', '39', 'D', ...
                toks = " ".join(lines[i + 1:]).replace("\t", " ").split()
                pairs = {}
                for a_, b_ in zip(toks, toks[1:]):
                    if re.fullmatch(r"\d{1,3}\.?", a_) and re.fullmatch(r"\(?[a-dA-D]\)?\.?", b_):
                        pairs.setdefault(int(a_.rstrip(".")), norm_ans(b_.strip("().")))
            if len(pairs) >= 10:
                keymap, key_from = pairs, i
            break
    body_lines = lines[:key_from]
    strict = sum(1 for l in body_lines if QSTART_STRICT.match(l)) >= 10   # 'Q1.' style: ignore bare '1.' lines
    inline = sum(1 for l in body_lines if ANS.match(l)) >= 10              # answers printed after each question
    NODOT = re.compile(r"^\s*(\d{1,3})\s+([A-Z\u2018'\"(].{15,})$")

    def has_opts(c):
        return sum(1 for x in c["lines"] if LI.match(x) or OPT.match(x)) >= 4

    blocks, cur, expect = [], None, start_at
    for i, l in enumerate(body_lines):
        if not l.strip():
            continue
        m = (QSTART_STRICT if strict else QSTART).match(l)
        if not (m and m.group(2)) and not strict:
            m2 = NODOT.match(l)
            if m2 and int(m2.group(1)) == expect and (cur is None or cur["done"] or has_opts(cur)):
                m = m2
        if m and m.group(2) and not LI.match(l):
            n = int(m.group(1))
            body = m.group(2)
            ok = n == expect or (cur is not None and expect < n <= expect + 3) or (cur is None and n == start_at)
            if ok and not strict and cur is not None and not cur["done"]:
                # inside a question whose options have not all appeared yet: this is a numbered statement
                if not has_opts(cur) and (inline or re.match(r"^\s*\d{1,3}\s*\)", l)):
                    ok = False
            # a bare 'N. x' answer-like line is not a question
            if ok and not re.fullmatch(r"\(?[a-dA-D1-4]\)?\.?", body.strip()):
                if cur:
                    blocks.append(cur)
                cur = {"qno": n, "lines": [body], "ans": None, "done": False}
                expect = n + 1
                continue
        if cur is None:
            continue
        if cur["done"]:
            continue  # explanation text after the answer
        a = ANS.match(l)
        if a:
            cur["ans"] = norm_ans(a.group(1))
            cur["done"] = True
            continue
        if EXPL.match(l) or JUNK.match(l):
            if EXPL.match(l):
                cur["done"] = True
            continue
        cur["lines"].append(l)
    if cur:
        blocks.append(cur)
    out = []
    for b in blocks:
        rec = finish(b)
        if rec["ans"] is None and rec["qno"] in keymap:
            rec["ans"] = keymap[rec["qno"]]
        if debug:
            print(rec["qno"], "|", rec["stem"][:70], "|", list(rec["options"].values())[:2], rec["ans"], file=sys.stderr)
        out.append(rec)
    return out


def finish(b):
    """Split a question block into stem and options."""
    items = []  # (kind, label, text): kind o=option-marked line, l=list item, t=text
    for l in b["lines"]:
        lm = LI.match(l)
        if lm:
            items.append(("l", (int(lm.group(1)), lm.group(2)), lm.group(3).strip()))
            continue
        om = OPT.match(l)
        if om and (om.group(4) or "").strip():
            lab = om.group(1) or om.group(2) or om.group(3)
            items.append(("o", lab, om.group(4).strip()))
        else:
            items.append(("t", None, l.strip()))
    opts, stem_items = {}, items
    # 1) last complete run of letter-marked options a..d(e)
    best = last_run(items, lambda it: it[0] == "o" and it[1].isalpha(), lambda it: it[1].lower())
    if not best:  # 2) numbered (1)..(4)
        best = last_run(items, lambda it: it[0] == "o" and it[1].isdigit(), lambda it: letter(it[1]))
    if best:
        for k, idx in enumerate(best):
            end = best[k + 1] if k + 1 < len(best) else len(items)
            txt = [items[idx][2]] + [items[j][2] for j in range(idx + 1, end) if items[j][0] == "t"][: (3 if k + 1 == len(best) else 9)]
            opts["abcde"[k]] = re.sub(r"\s+", " ", " ".join(txt)).strip()
        stem_items = items[: best[0]]
    else:  # 3) the last list (4 or 5 items numbered 1..n) holds the options
        runs, run = [], []
        for idx, it in enumerate(items):
            if it[0] == "l" and (not run or it[1][0] == items[run[-1]][1][0] + 1) and (run or it[1][0] == 1):
                run.append(idx)
            elif it[0] == "l" and it[1][0] == 1:
                if run:
                    runs.append(run)
                run = [idx]
            else:
                if run:
                    runs.append(run)
                run = []
        if run:
            runs.append(run)
        runs = [r for r in runs if len(r) in (4, 5)]
        if runs:
            r = runs[-1]
            for k, idx in enumerate(r):
                opts["abcde"[k]] = re.sub(r"\s+", " ", items[idx][2]).strip()
            stem_items = items[: r[0]]
    stem_lines = []
    for it in stem_items:
        if it[0] == "l":
            n, ty = it[1]
            lab = {"1": str(n), "a": "abcdefghij"[n - 1] if n <= 10 else str(n), "A": "ABCDEFGHIJ"[n - 1] if n <= 10 else str(n),
                   "i": roman(n), "I": roman(n).upper(), "u": "•"}[ty]
            stem_lines.append(("\n" if ty == "u" else "\n") + (f"{lab}. " if ty != "u" else "• ") + it[2])
        elif it[0] == "o":
            stem_lines.append(f"\n({it[1]}) {it[2]}")
        else:
            stem_lines.append(("\n" if stem_lines and re.match(r"^(List|Codes?|Assertion|Reason|Statements?\b|Column|Select|Choose|Which of the|[A-D]\.|\d+\.|\(\d+\)|[ivx]+\.)", it[2], re.I) else " ") + it[2])
    stem = "".join(stem_lines).strip()
    stem = re.sub(r"[ \t]+", " ", stem)
    if "e" in opts and not opts["e"]:
        del opts["e"]
    return {"qno": b["qno"], "stem": stem, "options": opts, "ans": b["ans"] if b["ans"] in opts else None, "section": "", "page": 0}


def last_run(items, isopt, lab):
    idx = [i for i, it in enumerate(items) if isopt(it)]
    best = None
    for s in idx:
        if lab(items[s]) != "a":
            continue
        seq, want = [s], "b"
        for j in idx:
            if j <= seq[-1]:
                continue
            if lab(items[j]) == want:
                seq.append(j)
                want = chr(ord(want) + 1)
                if want == "f":
                    break
            elif lab(items[j]) == "a":
                break
        if len(seq) >= 4:
            best = seq[:5]
    return best


def roman(n):
    return ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"][n - 1] if n <= 10 else str(n)


if __name__ == "__main__":
    st = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 1
    af = sys.argv[sys.argv.index("--after") + 1] if "--after" in sys.argv else None
    json.dump(parse(sys.argv[1], "--debug" in sys.argv, st, af), sys.stdout, ensure_ascii=False, indent=1)
