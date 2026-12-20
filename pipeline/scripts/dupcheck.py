#!/usr/bin/env python3
"""dupcheck.py HASH [HASH...]: how many questions of a parsed paper already appear in the bank, by ref.
Use it to spot a paper that duplicates one already in (same exam from another source) or to confirm
the year of an unlabelled copy. Compares normalised stems+options (word 5-gram overlap)."""
import json, re, sys, os, collections
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
qs = json.load(open(f"{ROOT}/data/q_prelims.json"))


def grams(t):
    w = re.findall(r"[a-z0-9]+", t.lower())
    return {" ".join(w[i:i + 5]) for i in range(max(1, len(w) - 4))}


bank = [(q["ref"], q["src"], grams(q["stem"] + " " + " ".join(q["options"].values()))) for q in qs]
for h in sys.argv[1:]:
    recs = json.load(open(f"{ROOT}/data/parsed/{h}.json"))
    hits = collections.Counter()
    n = 0
    for r in recs:
        g = grams(r["stem"] + " " + " ".join(r["options"].values()))
        if len(g) < 4:
            continue
        n += 1
        best = max(((len(g & b) / len(g), ref) for ref, src, b in bank if src != h), default=(0, None))
        if best[0] >= 0.6:
            hits[best[1]] += 1
    print(h, f"{n} questions checked;", "matches:", dict(hits.most_common(5)) or "none")
