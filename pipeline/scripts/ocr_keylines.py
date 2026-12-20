#!/usr/bin/env python3
"""OCR answer-key tables whose ruling is faint or broken: erase long horizontal/vertical dark runs (table
lines), then OCR each page as a block and print the text (one table row per line).
Usage: ocr_keylines.py HASH > data/keys/HASH.txt"""
import sys, os, subprocess, tempfile, glob
import numpy as np
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def erase_runs(dark, maxlen):
    """clear horizontal runs of True longer than maxlen (row-wise)"""
    out = dark.copy()
    for i, r in enumerate(dark):
        d = np.diff(np.concatenate(([0], r.astype(np.int8), [0])))
        st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
        for s, e in zip(st, en):
            if e - s > maxlen:
                out[i, s:e] = False
    return out


h = sys.argv[1]
with tempfile.TemporaryDirectory() as td:
    subprocess.run(["pdftoppm", "-r", "300", "-gray", f"{ROOT}/sources/raw/{h}.pdf", f"{td}/p"], check=True)
    for pg in sorted(glob.glob(f"{td}/p*")):
        a = np.asarray(Image.open(pg))
        dark = a < 160
        d = erase_runs(dark, 45)              # horizontal rules
        d = erase_runs(d.T, 70).T             # vertical rules
        clean = np.where(d, 0, 255).astype(np.uint8)
        Image.fromarray(clean).save(f"{td}/c.png")
        print(subprocess.run(["tesseract", f"{td}/c.png", "-", "--psm", "6"], capture_output=True, text=True).stdout)
