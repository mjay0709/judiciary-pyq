#!/usr/bin/env python3
"""Column-aware OCR: split each page at the gutter, OCR left then right (eng+hin).
Usage: ocr_cols.py HASH  -> text/ocr/HASH.txt"""
import sys, os, subprocess, tempfile
from PIL import Image
import numpy as np
h = sys.argv[1]; root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); out = f"{root}/text/ocr/{h}.txt"
if os.path.exists(out) and os.path.getsize(out) > 0 and "--force" not in sys.argv:
    sys.exit(0)
with tempfile.TemporaryDirectory() as td:
    subprocess.run(["pdftoppm", "-r", "220", "-gray", f"{root}/sources/raw/{h}.pdf", f"{td}/p"], check=True, capture_output=True)
    res = []
    for f in sorted(os.listdir(td)):
        im = Image.open(os.path.join(td, f)); a = np.asarray(im)
        H, W = a.shape
        band = a[int(H * .08):int(H * .92), int(W * .35):int(W * .65)]
        dark = (band < 140).sum(axis=0)
        x = int(np.argmin(np.convolve(dark, np.ones(9) / 9, mode="same"))) + int(W * .35)
        two = dark.min() < (H * .84) * 0.004
        parts = [im.crop((0, 0, x, H)), im.crop((x, 0, W, H))] if two else [im]
        res.append(f"=====PAGE {f}")
        for k, p in enumerate(parts):
            pp = os.path.join(td, f"c{k}.png"); p.save(pp)
            r = subprocess.run(["tesseract", pp, "-", "-l", "eng+hin", "--psm", "6"], capture_output=True, text=True)
            res.append(r.stdout)
    open(out, "w").write("\n".join(res))
