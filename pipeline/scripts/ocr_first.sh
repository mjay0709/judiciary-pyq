#!/bin/bash
# OCR page 1 (and 2) of scanned PDFs to identify them
cd "$(dirname "$0")/.."
for h in "$@"; do
  [ -s text/ocr1/$h.txt ] && continue
  pdftoppm -r 150 -gray -f 1 -l 2 sources/raw/$h.pdf /tmp/o_$h >/dev/null 2>&1
  for f in /tmp/o_$h*; do tesseract $f - -l eng --psm 3 2>/dev/null; done > text/ocr1/$h.txt
  rm -f /tmp/o_$h*
done
