#!/usr/bin/env python3
"""Print the README coverage table and totals from docs/questions.json."""
import json, os, collections
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
d = json.load(open(os.path.join(ROOT, "..", "docs", "questions.json")))
sys_ = __import__("sys"); sys_.path.insert(0, os.path.dirname(__file__))
from catalog import EXAM, STATE_NAME
order = ["UP", "RJ", "BR", "DL", "MP", "HR", "PB", "UK", "CG", "JH", "HP", "MH", "OD", "WB"]
order += [s for s in EXAM if s not in order]
years = collections.defaultdict(lambda: {"P": set(), "M": set()})
for q in d["q"]:
    years[d["meta"]["states"][q["s"]]][q["g"]].add(q["y"])


def span(ys):
    ys = sorted(ys)
    if not ys:
        return "–"
    out, run = [], [ys[0]]
    for y in ys[1:]:
        if y == run[-1] + 1:
            run.append(y)
        else:
            out.append(run); run = [y]
    out.append(run)
    return ", ".join(f"{r[0]}–{r[-1]}" if len(r) > 2 else ", ".join(map(str, r)) for r in out)


print("| Exam | Prelims | Mains |\n|---|---|---|")
for s in order:
    nm = STATE_NAME[s]
    if nm not in years:
        continue
    label = EXAM[s] + ("" if EXAM[s].startswith(nm.split()[0][:2].upper()) and False else f" ({nm})")
    print(f"| {label} | {span(years[nm]['P'])} | {span(years[nm]['M'])} |")
m = d["meta"]
np_ = sum(1 for q in d["q"] if q["g"] == "P")
print(f"\n{m['count']} questions ({np_} prelims, {m['count'] - np_} mains), {m['papers']} papers, {len(m['states'])} states, {m['years'][0]}–{m['years'][1]}")
