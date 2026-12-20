#!/usr/bin/env python3
"""One printable PDF per subject: questions (prelims, then mains) in two columns,
answer key at the back in its own section."""
import json, os, re, sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, KeepTogether, FrameBreak, NextPageTemplate, PageBreak, Table, TableStyle

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
D = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", D + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", D + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVS", D + "DejaVuSerif-Bold.ttf"))
from reportlab.lib.fonts import addMapping
addMapping("DV", 0, 0, "DV"); addMapping("DV", 1, 0, "DVB")

ACC = colors.HexColor("#e8483a"); INK = colors.HexColor("#16181d"); MUTE = colors.HexColor("#5b6270")
st_q = ParagraphStyle("q", fontName="DV", fontSize=8.6, leading=11.2, textColor=INK, spaceAfter=1.5)
st_o = ParagraphStyle("o", parent=st_q, leftIndent=9, firstLineIndent=-9, spaceAfter=0.5)
st_h = ParagraphStyle("h", fontName="DVS", fontSize=20, leading=23, textColor=INK, spaceAfter=4)
st_h2 = ParagraphStyle("h2", fontName="DVS", fontSize=13, leading=16, textColor=ACC, spaceBefore=6, spaceAfter=5)
st_n = ParagraphStyle("n", fontName="DV", fontSize=8.5, leading=11, textColor=MUTE, spaceAfter=8)
st_k = ParagraphStyle("k", fontName="DV", fontSize=7.6, leading=9.6, textColor=INK)


def x(s):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return s.replace("\n", "<br/>")


def build(subject, items, ans, outpath):
    W, H = A4
    m = 14 * mm
    gap = 7 * mm
    cw = (W - 2 * m - gap) / 2

    def deco(c, doc):
        c.saveState()
        c.setFont("DV", 7.5); c.setFillColor(MUTE)
        c.drawString(m, 8 * mm, f"Judiciary PYQ bank · {subject}")
        c.drawRightString(W - m, 8 * mm, str(doc.page))
        c.setStrokeColor(ACC); c.setLineWidth(1.2); c.line(m, H - 10 * mm, W - m, H - 10 * mm)
        c.restoreState()

    doc = BaseDocTemplate(outpath, pagesize=A4, leftMargin=m, rightMargin=m, topMargin=13 * mm, bottomMargin=13 * mm,
                          title=f"{subject} — judiciary previous-year questions", author="Judiciary PYQ bank")
    f1 = Frame(m, 13 * mm, cw, H - 26 * mm, id="c1", leftPadding=0, rightPadding=0)
    f2 = Frame(m + cw + gap, 13 * mm, cw, H - 26 * mm, id="c2", leftPadding=0, rightPadding=0)
    doc.addPageTemplates([PageTemplate("two", [f1, f2], onPage=deco)])
    pre = [q for q in items if q["stage"] == "Prelims"]
    mai = [q for q in items if q["stage"] == "Mains"]
    story = [Paragraph(x(subject), st_h),
             Paragraph(f"{len(pre)} prelims MCQs and {len(mai)} mains questions from state judicial service exams. "
                       f"Each question shows its exam reference. The answer key is at the back, numbered to match.", st_n)]
    key = []
    n = 0
    if pre:
        story.append(Paragraph("Prelims (MCQ)", st_h2))
        for q in pre:
            n += 1
            a = ans.get(q["id"])
            pl = (q["paper"] + " ") if q.get("paper") else ""
            key.append((n, q["ref"], f"{pl}Q{q['qno']}", (a[0] if a else "–"), (a[1] if a else "")))
            blk = [Paragraph(f"<b>{n}.</b> <font color='#e8483a'><b>{x(q['ref'])}</b></font> <font color='#5b6270'>{x(pl)}Q{q['qno']}</font>  {x(q['stem'])}", st_q)]
            for k in "abcde":
                if q["options"].get(k):
                    blk.append(Paragraph(f"({k}) {x(q['options'][k])}", st_o))
            blk.append(Spacer(1, 4))
            story.append(KeepTogether(blk))
    if mai:
        story.append(Paragraph("Mains (descriptive)", st_h2))
        for q in mai:
            n += 1
            lab = f"{q.get('paper', '')} · Q{q['qno']}" + (f"({q['part']})" if q.get("part") else "")
            story.append(KeepTogether([Paragraph(f"<b>{n}.</b> <font color='#e8483a'><b>{x(q['ref'])}</b></font> <font color='#5b6270'>{x(lab)}</font>  {x(q['stem'])}", st_q), Spacer(1, 4)]))
    if key:
        story += [PageBreak(), Paragraph("Answer key", st_h),
                  Paragraph("o = official key · c = key printed with a published copy of the paper (not yet checked against the official key) · – = no key found yet. Mains questions have no key.", st_n)]
        rows = []
        for k in key:
            rows.append([f"{k[0]}.", f"{k[1]} {k[2]}", f"({k[3]})" if k[3] != "–" else "–", k[4]])
        t = Table(rows, colWidths=[11 * mm, 55 * mm, 9 * mm, 5 * mm], repeatRows=0, hAlign="LEFT")
        t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "DV", 7.6), ("TEXTCOLOR", (3, 0), (3, -1), MUTE), ("TEXTCOLOR", (0, 0), (0, -1), MUTE),
                               ("FONT", (2, 0), (2, -1), "DVB", 7.6), ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#e3e5ea")),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 1), ("TOPPADDING", (0, 0), (-1, -1), 1), ("LEFTPADDING", (0, 0), (-1, -1), 1)]))
        story.append(t)
    doc.build(story)
    return n


if __name__ == "__main__":
    data = json.load(open(f"{ROOT}/app/questions.json")); ans = json.load(open(f"{ROOT}/app/answers.json"))
    meta = data["meta"]
    by = {}
    for r in data["q"]:
        q = {"id": r["i"], "ref": r["r"], "stage": "Prelims" if r["g"] == "P" else "Mains", "qno": r["n"], "stem": r["t"],
             "options": dict(zip("abcde", r["o"])) if r["o"] else {}, "paper": r["p"].split(" · ")[0] if r["g"] == "M" else r["p"],
             "part": (re.search(r"\(([^)]*)\)$", r["p"]).group(1) if r["g"] == "M" and re.search(r"\(([^)]*)\)$", r["p"]) else "")}
        by.setdefault(meta["subjects"][r["j"]], []).append(q)
    out = f"{ROOT}/pdf"; os.makedirs(out, exist_ok=True)
    only = sys.argv[1:]
    for i, s in enumerate(meta["subjects"]):
        if s not in by or (only and s not in only):
            continue
        fn = f"{i + 1:02d} " + re.sub(r"[^A-Za-z0-9 .\-_]", "", s.replace("&", "and").replace("/", "-")).strip() + ".pdf"
        fn = re.sub(r"\s+", " ", fn)
        n = build(s, by[s], ans, os.path.join(out, fn))
        print(fn, n)
