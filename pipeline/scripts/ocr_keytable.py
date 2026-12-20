#!/usr/bin/env python3
"""OCR answer-key notices printed as ruled tables (Rajasthan HC style): find the grid lines, OCR every cell,
print each table row as tab-separated cells, with '=== Series X' markers taken from the text above tables.
Usage: ocr_keytable.py HASH > data/keys/HASH.txt"""
import sys, os, re, subprocess, tempfile, glob
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def runs(mask, minlen=1):
    out, s = [], None
    for i, v in enumerate(list(mask) + [False]):
        if v and s is None:
            s = i
        elif not v and s is not None:
            if i - s >= minlen:
                out.append((s + i - 1) // 2)
            s = None
    return out


def longest_run(m):
    """longest run of True per row of a 2-D boolean array"""
    out = np.zeros(m.shape[0], dtype=int)
    for i, r in enumerate(m):
        d = np.diff(np.concatenate(([0], r.astype(np.int8), [0])))
        st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
        if len(st):
            out[i] = (en - st).max()
    return out


def ocr(img, psm="7", wl=None):
    with tempfile.NamedTemporaryFile(suffix=".png") as f:
        img.save(f.name)
        args = ["tesseract", f.name, "-", "--psm", psm] + (["-c", f"tessedit_char_whitelist={wl}"] if wl else [])
        return subprocess.run(args, capture_output=True, text=True).stdout.strip()


h = sys.argv[1]
with tempfile.TemporaryDirectory() as td:
    subprocess.run(["pdftoppm", "-r", "300", "-gray", f"{ROOT}/sources/raw/{h}.pdf", f"{td}/p"], check=True)
    for pg in sorted(glob.glob(f"{td}/p*")):
        im = Image.open(pg)
        # deskew: the angle that makes table rules most horizontal (sharpest row profile)
        small = im.resize((im.size[0] // 4, im.size[1] // 4))
        best = max((np.square((np.asarray(small.rotate(ang, fillcolor=255)) < 160).sum(1).astype(float)).sum(), ang)
                   for ang in np.arange(-2.0, 2.01, 0.1))[1]
        if abs(best) > 0.05:
            im = im.rotate(best, fillcolor=255)
        a = np.asarray(im)
        dark = a < 140
        H, W = a.shape
        hl = runs(longest_run(dark) > W * 0.2)     # horizontal rules: long unbroken dark runs
        # group horizontal rules into tables (gaps > 2x median row height end a table)
        if len(hl) < 3:
            print(ocr(im, "6"))
            continue
        tables, cur = [], [hl[0]]
        gaps = np.diff(hl)
        med = np.median(gaps) if len(gaps) else 0
        for y0, y1 in zip(hl, hl[1:]):
            if y1 - y0 > 2.5 * med:
                tables.append(cur); cur = [y1]
            else:
                cur.append(y1)
        tables.append(cur)
        top = 0
        for t in tables:
            if len(t) < 3:
                continue
            # text above the table (series label)
            above = ocr(im.crop((0, top, W, max(top + 10, t[0] - 2))), "6")
            for s in re.findall(r"Series\s*['‘’`\"]?\s*([A-D])", above):
                print(f"=== Series {s}")
            band = dark[t[0]:t[-1], :]
            vl = runs(longest_run(band.T) > (t[-1] - t[0]) * 0.6)
            for y0, y1 in zip(t, t[1:]):
                if y1 - y0 < 20:
                    continue
                cells = []
                for x0, x1 in zip(vl, vl[1:]):
                    if x1 - x0 < 20:
                        continue
                    c = im.crop((x0 + 6, y0 + 5, x1 - 6, y1 - 5))
                    cells.append(ocr(c, "7", "0123456789()*").replace(" ", "") or "?")
                print("\t".join(cells))
            top = t[-1]
