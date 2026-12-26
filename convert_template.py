"""python convert_template.py <published-framer-url> <outdir>: static, script-free, editable copy of a Framer site.

Lost without scripts: animations, mobile menu, copy buttons, forms. Only convert sites you may use."""
import hashlib, html, pathlib, posixpath, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

ASSET = re.compile(r"https://(?:framerusercontent\.com/(?:images|assets|third-party-assets)|fonts\.gstatic\.com/s/|app\.framerstatic\.com/)[^\s\"'()<>,\\]+")
RATE_LIMIT = 10  # requests a second, shared by all threads
_rate_lock, _next_slot = threading.Lock(), 0.0


def rate_limit():
    """Wait for a turn, so no more than RATE_LIMIT requests start in a second."""
    global _next_slot
    with _rate_lock:
        now = time.monotonic()
        wait = max(_next_slot - now, 0)
        _next_slot = now + wait + 1 / RATE_LIMIT
    if wait: time.sleep(wait)


def open_url(request):
    """urlopen at a limited rate, that waits and retries when the server says it is busy (429 or 503)."""
    for attempt in (1, 2, 3):
        rate_limit()
        try:
            return urllib.request.urlopen(request, timeout=30)
        except urllib.error.HTTPError as e:
            if attempt == 3 or e.code not in (429, 503): raise
            after = (e.headers or {}).get("Retry-After", "")
            time.sleep(min(int(after), 10) if after.isdigit() else 2 ** attempt)
def get(url):
    for attempt in (1, 2, 3):
        try:
            with open_url(urllib.request.Request(url, headers={"User-Agent": "framer-convert/1.0"})) as r:
                return r.read()
        except OSError as e:
            if attempt == 3 or getattr(e, "code", 0) in (404, 429, 503): raise

def static(page):
    page = re.sub(r"<script\b[\s\S]*?</script>|<link[^>]+rel=\"modulepreload\"[^>]*>", "", page)
    # Framer's scripts reveal these on load or scroll; without them they stay invisible.
    def reveal(tag):
        t = tag[0]
        if "opacity:0" not in t or ("data-framer-appear-id" not in t and "will-change" not in t and "filter:" not in t):
            return t
        t = re.sub(r"opacity:0(\.001)?(?=[;\"])", "opacity:1", t)
        t = re.sub(r"filter:blur\([^)]*\)", "filter:none", t)
        return re.sub(r"translate[XY]\(-?[\d.]+px\)", "translate(0)", t)
    return re.sub(r"<[a-z][^>]*>", reveal, page)

def local(name):  # "/work" -> work.html
    path = urllib.parse.unquote(name).strip("/")
    path = re.sub(r"[^A-Za-z0-9/_-]", "-", path)
    return (path or "index") + ".html"


def main(start, out):
    start, out = start.rstrip("/") + "/", pathlib.Path(out)
    host = urllib.parse.urlsplit(start).netloc
    pages, seen, queue = {}, set(), [""]
    while queue and len(pages) < 40:  # shortcut: 40-page cap, raise for big CMS sites
        path = queue.pop()
        if path in seen: continue
        seen.add(path)
        try: body = get(urllib.parse.urljoin(start, path)).decode("utf-8")
        except OSError as e: print("skip", path, e); continue
        pages[path] = body
        for href in re.findall(r'<a\b[^>]*\bhref="([^"#?]*)', body):
            url = urllib.parse.urlsplit(urllib.parse.urljoin(urllib.parse.urljoin(start, path), href))
            if url.netloc == host and url.path.strip("/") not in seen and "." not in posixpath.basename(url.path):
                queue.append(url.path.strip("/"))

    pages = {p: static(b) for p, b in pages.items()}
    urls = sorted({m for b in pages.values() for m in ASSET.findall(b)})

    def asset(url):
        real = html.unescape(url)
        ext = posixpath.splitext(urllib.parse.urlsplit(real).path)[1]
        name = hashlib.sha1(real.encode()).hexdigest()[:16] + (ext if re.fullmatch(r"\.[a-z0-9]{2,5}", ext) else "")
        try: data = get(real)
        except OSError as e: print("asset failed", real, e); return url, None
        (out / "assets" / name).write_bytes(data)
        return url, "assets/" + name

    (out / "assets").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as pool: saved = {u: n for u, n in pool.map(asset, urls) if n}

    for path, body in pages.items():
        file = out / local(path); file.parent.mkdir(parents=True, exist_ok=True)
        up = "../" * local(path).count("/")
        body = ASSET.sub(lambda m: up + saved[m[0]] if m[0] in saved else m[0], body)
        def link(m):
            url = urllib.parse.urlsplit(urllib.parse.urljoin(urllib.parse.urljoin(start, path), m[2]))
            target = url.path.strip("/")
            if url.netloc != host or target not in pages: return m[0]
            return m[1] + up + local(target) + ("#" + url.fragment if url.fragment else "") + '"'
        body = re.sub(r'(<a\b[^>]*\bhref=")([^"]*)"', link, body)
        file.write_text(body, encoding="utf-8")

    left = sum(len(ASSET.findall((out / local(p)).read_text(encoding="utf-8"))) for p in pages)
    print(f"{len(pages)} pages, {len(saved)}/{len(urls)} assets, {left} remote asset links left")


if __name__ == "__main__":
    if len(sys.argv) != 3 or not sys.argv[1].startswith("https://"):
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
