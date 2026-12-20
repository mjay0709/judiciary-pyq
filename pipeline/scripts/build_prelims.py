#!/usr/bin/env python3
"""Merge parsed typeset prelims papers into data/questions_prelims.json + answers."""
import json, os, re, sys, csv
sys.path.insert(0, os.path.dirname(__file__))
from catalog import from_filename, load_downloads, ref, EXAM, STATE_NAME
from classify import classify_paper

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
dl = load_downloads()
# registry: data/prelims_files.tsv (one row per paper)
files, manual, papername, SKIPF, idyears = [], {}, {}, set(), {}
for l in open(os.path.join(ROOT, "data", "prelims_files.tsv")):
    if not l.strip() or l.startswith("#"):
        continue
    h, st, yr, var, paper, kind, status, idyear = (l.rstrip("\n").split("\t") + [""] * 8)[:8]
    files.append(h); manual[h] = (st, int(yr), "Prelims", var); papername[h] = paper
    if idyear:
        idyears[h] = int(idyear)  # paper relabelled after publishing: keep the year its question ids were made with
    if status == "skip":
        SKIPF.add(h)
qs_out, ans_out, papers = [], {}, []
for h in files:
    if h in SKIPF:
        continue
    st, yr, stage, var = manual[h]
    if not st or not yr:
        print("skip (no meta)", fn); continue
    recs = json.load(open(os.path.join(ROOT, "data", "parsed", h + ".json")))
    ocr_src = os.path.exists(os.path.join(ROOT, "text", "ocr", h + ".txt"))
    recs = [r for r in recs if (r["stem"] or r["options"]) and (not ocr_src or (len(r["stem"]) > 10 and len(r["options"]) == 4))]
    classify_paper(recs, keep_all_law=(st == "UP"), state=st)
    r_ = ref(st, yr, var)
    kept = 0
    seen = {}
    for r in recs:
        if r.get("excluded"):
            continue
        n = r["qno"]
        seen[n] = seen.get(n, 0) + 1
        pc = re.sub(r"[^A-Za-z0-9]", "", papername.get(h, ""))[:10]
        qid = f"{st}-{idyears.get(h, yr)}{var}-P-{pc + '-' if pc else ''}{n:03d}" + (f"-{seen[n]}" if seen[n] > 1 else "")
        stem = r["stem"]
        mh = re.search(r"(PRELIMS|PAPER|EXAMINATION)[^\n]{0,40}\n\s*\d{1,3}\s*[.)]\s*", stem)
        if mh and mh.start() < 120:
            stem = stem[mh.end():]
        if ocr_src:
            stem = re.sub(r"^[\W_]{1,6}", "", stem)
            r["options"] = {k: re.sub(r"\s*\d{2}/[A-Z]{3}/PT-\d{4}\S*.*$|[\s|]+$", "", v).strip() for k, v in r["options"].items()}
        r["stem"] = stem.strip()
        q = {"id": qid, "ref": r_, "state": STATE_NAME[st], "exam": EXAM[st], "year": yr, "stage": "Prelims",
             "qno": n, "ocr": 1 if ocr_src else 0, "paper": papername.get(h, ""), "subject": r["subject"], "stem": r["stem"], "options": r["options"], "src": h}
        qs_out.append(q); kept += 1
        if r.get("ans") and r["ans"] in "abcde" and r["ans"] in r["options"]:
            ans_out[qid] = {"ans": r["ans"], "src": "published key (compiled)"}
    papers.append({"ref": r_, "file": h, "parsed": len(recs), "kept": kept, "excluded": len(recs) - kept})
dupids = {q["id"] for q in qs_out if sum(1 for x in qs_out if x["id"] == q["id"]) > 1} if len(qs_out) != len({q["id"] for q in qs_out}) else set()
if dupids:
    sys.exit(f"duplicate question ids (two papers with the same state/year/variant/paper?): {sorted(dupids)[:10]}")
json.dump(qs_out, open(os.path.join(ROOT, "data", "q_prelims.json"), "w"), ensure_ascii=False)
json.dump(ans_out, open(os.path.join(ROOT, "data", "a_prelims.json"), "w"), ensure_ascii=False)
json.dump(papers, open(os.path.join(ROOT, "data", "papers_prelims.json"), "w"), indent=1)
print("questions", len(qs_out), "with answers", len(ans_out))
