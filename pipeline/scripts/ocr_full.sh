#!/bin/bash
# Full OCR (eng+hin) of a scanned PDF -> text/ocr/<hash>.txt with page markers
cd "$(dirname "$0")/.."
h=$1; out=text/ocr/$h.txt
[ -s $out ] && exit 0
d=$(mktemp -d)
pdftoppm -r 220 -gray sources/raw/$h.pdf $d/p >/dev/null 2>&1
for f in $(ls $d/p*.pgm | sort); do echo "=====PAGE $(basename $f)"; tesseract $f - -l eng+hin --psm 6 2>/dev/null; done > $out.tmp
mv $out.tmp $out; rm -rf $d
