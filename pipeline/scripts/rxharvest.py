#!/usr/bin/env python3
"""Regex-harvest every PDF URL from pages (incl. ones embedded in JS/JSON).
Usage: rxharvest.py TAG pagelist.txt  -> prints TAG<TAB>page<TAB>pdfurl (deduped)"""
import sys, re
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from harvest import fetch

JUNK = re.compile(r"strategy|brochure|notes|syllabus|notification|toppers|timetable|time-table|admit|result|cut-?off|merit|prospectus|booklist|book-list|ebook|e-book|guide|tips|calendar|schedule|vacanc|advert|recruitment-rules|study-plan|current-affairs|monthly|magazine", re.I)


def main(tag, listfile):
    seen = set()
    for page in [l.strip() for l in open(listfile) if l.strip()]:
        try:
            h = fetch(page).replace("\\/", "/").replace("\\u002F", "/")
        except Exception as e:
            print(f"ERR {page} {e}", file=sys.stderr)
            continue
        for u in re.findall(r"https?://[^\"'\s<>\\()]+?\.pdf", h, re.I):
            if u in seen or JUNK.search(u.rsplit("/", 1)[-1]):
                continue
            seen.add(u)
            print(f"{tag}\t{page}\t{u}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
