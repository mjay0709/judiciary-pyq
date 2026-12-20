#!/usr/bin/env python3
import json, os, collections
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
qp = json.load(open(f"{ROOT}/data/q_prelims.json")); qm = json.load(open(f"{ROOT}/data/q_mains.json"))
ap = json.load(open(f"{ROOT}/data/a_prelims.json"))
extra = f"{ROOT}/data/a_official.json"
ao = json.load(open(extra)) if os.path.exists(extra) else {}
qp = [q for q in qp if len(q["options"]) >= 4]
qs = qp + qm
MERGE = {"Interpretation of Statutes", "Legal Ethics & Advocates Act", "Labour & Industrial Law", "Family & Succession (Other)"}
for q in qs:
    if q["subject"] in MERGE:
        q["subject"] = "Other Statutes (Interpretation, Ethics, Labour, Family)"
ORDER = ["Constitution of India","Criminal Law (IPC / BNS)","Criminal Procedure (CrPC / BNSS)","Evidence (IEA / BSA)","Civil Procedure Code",
 "Contract Act","Specific Relief Act","Transfer of Property Act","Limitation Act","Hindu Law","Muslim Law",
 "Law of Torts","Mercantile & Commercial Law","Registration, Stamp & Court Fees","Special Criminal & Social Laws","Jurisprudence",
 "Administrative Law & Governance","Other Statutes (Interpretation, Ethics, Labour, Family)",
 "International Law & Organisations","International Affairs & General (UP law paper)","Legal Maxims & Terminology","UP Local Laws","Miscellaneous Law"]
subs = ORDER + sorted({q["subject"] for q in qs} - set(ORDER))
states = sorted({q["state"] for q in qs})
qs.sort(key=lambda q: (q["state"], q["year"], q["stage"], q.get("paper", ""), q["qno"], q.get("part", "")))
rows = []
for q in qs:
    rows.append({"i": q["id"], "r": q["ref"], "s": states.index(q["state"]), "y": q["year"], "g": q["stage"][0],
                 "n": q["qno"], "p": (q.get("paper", "") + (" · Q" + str(q["qno"]) + ("(" + q["part"] + ")" if q.get("part") else "") if q["stage"] == "Mains" else "")).strip(" ·"),
                 "j": subs.index(q["subject"]), **({"x": 1} if q.get("ocr") else {}), "t": q["stem"], "o": [q["options"].get(k, "") for k in ("abcde" if q["options"].get("e") else "abcd")] if q["options"] else []})
ans = {}
for k, v in ap.items():
    ans[k] = [v["ans"], "c"]
for k, v in ao.items():  # official keys override compiled ones
    ans[k] = [v["ans"], "o"]
papers = collections.Counter(q["ref"] + "|" + q["stage"] for q in qs)
meta = {"subjects": subs, "states": states, "count": len(rows), "papers": len(papers),
        "years": [min(q["year"] for q in qs), max(q["year"] for q in qs)], "built": __import__("datetime").date.today().isoformat()}
json.dump({"meta": meta, "q": rows}, open(f"{ROOT}/app/questions.json", "w"), ensure_ascii=False, separators=(",", ":"))
json.dump(ans, open(f"{ROOT}/app/answers.json", "w"), separators=(",", ":"))
print(meta, "answers", len(ans), os.path.getsize(f"{ROOT}/app/questions.json"))
