#!/usr/bin/env python3
"""Fetch listing pages and pull out PDF links with their surrounding labels.

Usage: harvest.py URL [URL ...]   -> prints TSV: page_url, label, pdf_url
Label = table-row text (if the link sits in a table) else anchor text + nearby heading.
"""
import sys, re, hashlib, os, requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
CACHE = os.path.join(os.path.dirname(__file__), "..", "pages")


def fetch(url):
    h = hashlib.md5(url.encode()).hexdigest()[:12]
    p = os.path.join(CACHE, h + ".html")
    if os.path.exists(p):
        return open(p, encoding="utf-8", errors="ignore").read()
    r = requests.get(url, headers=UA, timeout=40)
    r.raise_for_status()
    open(p, "w", encoding="utf-8").write(r.text)
    return r.text


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def harvest(url):
    soup = BeautifulSoup(fetch(url), "lxml")
    out = []
    for a in soup.find_all("a", href=True):
        href = urljoin(url, a["href"].strip())
        if not re.search(r"\.pdf($|\?)", href, re.I) and "drive.google" not in href:
            continue
        label = clean(a.get_text(" "))
        tr = a.find_parent("tr")
        if tr is not None:
            label = clean(tr.get_text(" | "))
            table = tr.find_parent("table")
            # preceding heading for context
            h = table.find_previous(["h2", "h3", "h4"]) if table else None
            if h:
                label = clean(h.get_text(" ")) + " :: " + label
        else:
            h = a.find_previous(["h2", "h3", "h4"])
            if h:
                label = clean(h.get_text(" ")) + " :: " + label
        out.append((url, label[:300], href))
    return out


if __name__ == "__main__":
    seen = set()
    for u in sys.argv[1:]:
        try:
            for row in harvest(u):
                if row[2] in seen:
                    continue
                seen.add(row[2])
                print("\t".join(row))
        except Exception as e:
            print(f"{u}\tERROR {e}\t", file=sys.stderr)
