#!/usr/bin/env python3
"""Fetch a question paper published as a web page (legal60.com / legalbites.in posts) and save
its text to text/html/<hash>.txt (committed: pages change). Prints the hash.

  python3 scripts/fetch_post.py URL [--print]

legal60.com posts are read through the WordPress REST API; other pages are fetched directly.
Only the question text, options and answer letters are used later; explanations are dropped
by the parsers (parse_html_mcq.py, parse_mains.py)."""
import sys, re, html, hashlib, os, requests

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}


def label_lists(c):
    """Mark list items as '<li:N:T> ' (N = number in its list, T = list type) so that parsers can tell
    option lists from statement lists (WordPress posts often put MCQ options in <ol>)."""
    out, stack, pos = [], [], 0
    for m in re.finditer(r"(?is)<(/?)(ol|ul|li)\b([^>]*)>", c):
        out.append(c[pos:m.start()]); pos = m.end()
        close, tag, attrs = m.group(1), m.group(2).lower(), m.group(3)
        if tag in ("ol", "ul"):
            if close:
                if stack: stack.pop()
                out.append("\n")
            else:
                ty = re.search(r'type="?([1aAiI])', attrs)
                st = re.search(r'start="?(\d+)', attrs)
                stack.append([("1" if not ty else ty.group(1)) if tag == "ol" else "u", (int(st.group(1)) - 1) if st else 0])
                out.append("\n")
        elif tag == "li" and not close:
            if stack:
                stack[-1][1] += 1
                out.append(f"\n<li:{stack[-1][1]}:{stack[-1][0]}> ")
            else:
                out.append("\n")
        elif tag == "li":
            out.append("\n")
    out.append(c[pos:])
    return "".join(out)


def html_to_text(c):
    c = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", "", c)
    c = label_lists(c)
    c = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</h\d>|</tr>|</table>|</blockquote>", "\n", c)
    c = re.sub(r"(?i)</t[dh]>", " \t ", c)
    c = re.sub(r"<(?!li:\d+:[1aAiIu]>)[^>]+>", " ", c)
    c = html.unescape(c).replace("\xa0", " ").replace("\u200b", "")
    lines = [re.sub(r"[ \t]+", " ", l).strip() for l in c.splitlines()]
    out = []
    for l in lines:
        if l or (out and out[-1]):
            out.append(l)
    return "\n".join(out).strip() + "\n"


def fetch(url):
    m = re.match(r"https?://(?:www\.)?legal60\.com/(?:\?p=(\d+)|([^/?#]+))", url)
    if m:
        api = "https://legal60.com/wp-json/wp/v2/posts"
        r = requests.get(f"{api}/{m.group(1)}" if m.group(1) else api,
                         params=None if m.group(1) else {"slug": m.group(2)}, headers=UA, timeout=60)
        r.raise_for_status()
        js = r.json()
        js = js[0] if isinstance(js, list) else js
        title = html.unescape(js["title"]["rendered"])
        return title, js["content"]["rendered"]
    if "legalbites.in" in url:
        # legacy slugs answer without the trailing slash; category paths can loop between '/' and '//'
        url = url.rstrip("/")
    r = requests.get(url, headers=UA, timeout=60)
    r.raise_for_status()
    t = r.text
    title = re.search(r"(?is)<title>(.*?)</title>", t)
    if "legalbites.in" in url:
        i = t.find('<div class="story_content')
        if i >= 0:  # article body only (drop navigation, related posts, comments)
            j = t.find('<div class="entry-main-content', i)
            end = min([k for k in (t.find('class="tags', j), t.find('<footer', j), t.find('id="comments', j), t.find('class="related', j)) if k > 0] or [len(t)])
            t = t[j if j > 0 else i:end]
    return html.unescape(title.group(1).strip()) if title else "", t


if __name__ == "__main__":
    url = sys.argv[1]
    title, content = fetch(url)
    text = "TITLE: " + title + "\nSOURCE: " + url + "\n\n" + html_to_text(content)
    h = hashlib.sha1(text.encode()).hexdigest()[:16]
    os.makedirs(os.path.join(ROOT, "text", "html"), exist_ok=True)
    open(os.path.join(ROOT, "text", "html", h + ".txt"), "w", encoding="utf-8").write(text)
    if "--print" in sys.argv:
        print(text)
    print(h)
