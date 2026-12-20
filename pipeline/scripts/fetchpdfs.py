#!/usr/bin/env python3
"""Download PDFs listed (one URL per line, optional TSV 'state<TAB>url') into sources/raw/,
named by sha1 of content. Records url -> file in data/downloads.tsv. Skips URLs already fetched.
After download, prints a fingerprint line per new file: file, pages, chars-of-text, first words.
"""
import sys, os, hashlib, subprocess, requests, re, csv, concurrent.futures as cf

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(ROOT, "sources", "raw")
LOG = os.path.join(ROOT, "data", "downloads.tsv")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36"}
os.makedirs(RAW, exist_ok=True)

done = {}
if os.path.exists(LOG):
    for row in csv.reader(open(LOG), delimiter="\t"):
        if len(row) >= 3:
            done[row[1]] = row[2]


def get(item):
    tag, url = item
    if url in done:
        return None
    try:
        r = requests.get(url, headers=UA, timeout=90)
        b = r.content
        if r.status_code != 200 or not b.startswith(b"%PDF"):
            return (tag, url, "", f"bad {r.status_code} {b[:20]!r}")
        h = hashlib.sha1(b).hexdigest()[:16]
        p = os.path.join(RAW, h + ".pdf")
        if not os.path.exists(p):
            open(p, "wb").write(b)
        return (tag, url, h, "ok")
    except Exception as e:
        return (tag, url, "", f"err {e}")


def fingerprint(h):
    p = os.path.join(RAW, h + ".pdf")
    try:
        info = subprocess.run(["pdfinfo", p], capture_output=True, text=True, timeout=30).stdout
        pages = re.search(r"Pages:\s+(\d+)", info)
        txt = subprocess.run(["pdftotext", "-l", "2", "-layout", p, "-"], capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return f"{h}\t?\t?\t"
    eng = " ".join(re.findall(r"[A-Za-z][A-Za-z0-9.,:()\-/]{1,}", txt))
    return f"{h}\t{pages.group(1) if pages else '?'}\t{len(txt)}\t{eng[:260]}"


if __name__ == "__main__":
    items = []
    for line in open(sys.argv[1]):
        line = line.strip()
        if not line:
            continue
        parts = line.split("\t")
        items.append((parts[0], parts[-1]) if len(parts) > 1 else ("", parts[0]))
    new = []
    with cf.ThreadPoolExecutor(4) as ex, open(LOG, "a") as log:
        for res in ex.map(get, items):
            if res is None:
                continue
            tag, url, h, status = res
            log.write(f"{tag}\t{url}\t{h}\t{status}\n")
            if status == "ok":
                new.append(h)
            else:
                print("FAIL", url[:120], status[:80], file=sys.stderr)
    for h in sorted(set(new)):
        print(fingerprint(h))
