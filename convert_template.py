"""python convert_template.py <published-framer-url> <outdir> [static]: local copy of a published Framer site.

The default copy keeps Framer's own scripts, so animations, tickers, menus and page changes work as on the
original. Serve its folder from the root over HTTP: browsers do not run module scripts from a file:// page.
static removes the scripts instead: plain HTML that is simpler to edit, without animations, tickers, menus or forms.

Only convert sites you may use."""
import bisect, hashlib, html, json, pathlib, posixpath, re, sys, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

ASSET = re.compile(
    r"https://(?:framerusercontent\.com/(?:images|assets|third-party-assets|sites/icons)/|fonts\.gstatic\.com/s/"
    r"|app\.framerstatic\.com/)(?:(?!&(?:quot|#34|#x22|apos|#39|#x27);)[^\s\"'`()<>,\\{}$])+"
)
# Kept as Framer serves them: the CMS data the scripts start from, whose items come from Framer anyway, and
# <meta> tags, whose image links must stay absolute for link previews.
KEEP = re.compile(r'(<script type="framer/handover"[^>]*>[\s\S]*?</script>|<meta\b[^>]*>)')
MODULE_HOSTS = ("https://framerusercontent.com/", "https://framer.com/m/", "https://app.framerstatic.com/")
# Framer's on-page editor for the site's owner. It only works on Framer's hosting, and on load it fetches
# about 500 files and asks api.framer.com who the visitor is, so the copy gets a stub that shows nothing.
EDITOR, STUB = "https://framer.com/edit/init.mjs", "framer-edit-stub.mjs"
STUB_CODE = "// Framer's on-page editor only works on Framer's hosting.\nexport const createEditorBar = () => () => null\n"
HIDE_BADGE = "<style>#__framer-badge-container{display:none!important}</style>"
MAX_MODULES = 400  # shortcut: module cap, raise if a real site needs more
# Framer's image server can send the full-size JPEG instead of the size an image address asks for, unless the
# request accepts WebP or AVIF. Asked for AVIF, the format it sends changes between requests while it makes the
# AVIF, so two copies would differ. Asked for WebP, it sent the same file at the asked size every time.
IMAGE_ACCEPT = "image/webp,*/*"
EXTENSIONS = {"image/avif": ".avif", "image/webp": ".webp", "image/jpeg": ".jpg", "image/png": ".png",
              "image/gif": ".gif", "image/svg+xml": ".svg"}
# import and export statements, side-effect imports and import() calls; group 3 is the module address
SPECIFIER = re.compile(
    r"""((?:(?<![\w$.])(?:import|export)\b[^;"'`()=]*?(?<![\w$])from|(?<![\w$.])import\s*\(?)\s*)(["'`])([^"'`\s$]+)\2"""
)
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
def download(url, accept=None):
    """Body and media type of url. Network errors are tried again, a missing file or a busy server is not."""
    headers = {"User-Agent": "framer-convert/1.0", **({"Accept": accept} if accept else {})}
    for attempt in (1, 2, 3):
        try:
            with open_url(urllib.request.Request(url, headers=headers)) as r:
                return r.read(), r.headers.get_content_type()
        except OSError as e:
            if attempt == 3 or getattr(e, "code", 0) in (404, 429, 503): raise


def get(url):
    return download(url)[0]


def wanted(url):
    """Asset links worth saving: not folder prefixes the code builds on, not scripts or their source maps."""
    return not urllib.parse.urlsplit(html.unescape(url)).path.endswith(("/", ".js", ".mjs", ".map"))


def links(code, start=0, end=None):
    """Whole asset links in code[start:end]. A link the code finishes at run time, as in `...?width=${w}` or
    "...?width="+w, is skipped: only the code knows the rest of it."""
    for m in ASSET.finditer(code, start, len(code) if end is None else end):
        if wanted(m[0]) and not m[0].endswith(("=", "&", "?")) and not code.startswith("${", m.end()):
            yield m


def settled(page):
    """Opacity and transform each on-load appear effect ends with, from the effect data Framer puts in the page."""
    data = re.search(r'<script type="framer/appear" id="__framer__appearAnimationsContent">([\s\S]*?)</script>', page)
    try:
        effects = json.loads(data[1]) if data else {}
    except ValueError:
        return {}
    finals = {}
    for appear_id, variants in effects.items():
        try:
            end = (variants.get("default") or next(iter(variants.values())))["animate"]
        except (AttributeError, KeyError, StopIteration, TypeError):
            continue
        parts = []  # in framer-motion's order
        for key, function, unit, rest in (("x", "translateX", "px", 0), ("y", "translateY", "px", 0),
                                          ("scale", "scale", "", 1), ("scaleX", "scaleX", "", 1),
                                          ("scaleY", "scaleY", "", 1), ("rotate", "rotate", "deg", 0),
                                          ("rotateX", "rotateX", "deg", 0), ("rotateY", "rotateY", "deg", 0),
                                          ("skewX", "skewX", "deg", 0), ("skewY", "skewY", "deg", 0)):
            value = end.get(key, rest)
            if value != rest:
                parts.append(f"{function}({value}{unit if isinstance(value, (int, float)) else ''})")
        finals[appear_id] = str(end.get("opacity", 1)), " ".join(parts) or "none"
    return finals


def static(page):
    finals = settled(page)
    page = re.sub(r"<script\b[\s\S]*?</script>|<link[^>]+rel=\"modulepreload\"[^>]*>", "", page)
    # Framer's scripts reveal these on load or scroll; without them they stay invisible.
    def reveal(tag):
        t = tag[0]
        appear = re.search(r'\bdata-framer-appear-id="([^"]+)"', t)
        if appear and appear[1] in finals:  # the effect's own end state
            opacity, transform = finals[appear[1]]
            t = re.sub(r"(?<![\w-])opacity:[\d.]+", "opacity:" + opacity, t)
            return re.sub(r"(?<![\w-])transform:[^;\"]*", "transform:" + transform, t)
        if "opacity:0" not in t or ("data-framer-appear-id" not in t and "will-change" not in t and "filter:" not in t):
            return t
        t = re.sub(r"opacity:0(\.001)?(?=[;\"])", "opacity:1", t)
        t = re.sub(r"filter:blur\([^)]*\)", "filter:none", t)
        return re.sub(r"translate[XY]\(-?[\d.]+px\)", "translate(0)", t)
    page = re.sub(r"<[a-z][^>]*>", reveal, page)
    # A ticker's script measures and starts it; without the script its list stays hidden, so show it standing still.
    def ticker(tag):
        t = re.sub(r"(?<![\w-])opacity:0(?=[;\"])", "opacity:1", tag[0])
        return re.sub(r"(?<![\w-])transform:[^;\"]*", "transform:none", t)
    page = re.sub(r'<ul\b[^>]*>(?=<li\b[^>]*\bclass="ticker-item")', ticker, page)
    return page.replace("</head>", HIDE_BADGE + "</head>", 1)


def runnable(page):
    """The page with its scripts, minus Framer's analytics and editor, and with the 'Made in Framer' badge hidden."""
    def keep(m):
        return "" if re.search(r'\bsrc="https://events\.framer\.com/', m[1]) or "framer.com/edit/" in m[2] else m[0]
    page = re.sub(r"(<script\b[^>]*>)([\s\S]*?)</script>", keep, page)
    page = re.sub(r'<link\b[^>]*\bhref="https://framer\.com/edit/[^"]*"[^>]*>', "", page)
    return page.replace("</head>", HIDE_BADGE + "</head>", 1)


def entries(page):
    """Addresses of the module scripts a page starts or preloads."""
    for tag in re.findall(r"<(?:script|link)\b[^>]*>", page):
        found = re.search(r'\b(?:src|href)="(https://[^"]+)"', tag)
        if found and found[1].startswith(MODULE_HOSTS) and ('type="module"' in tag or 'rel="modulepreload"' in tag):
            yield found[1]


BEFORE_EXPRESSION = {"return", "typeof", "instanceof", "in", "of", "new", "delete", "void", "throw", "case", "do",
                     "else", "yield", "await", "extends"}


def literals(code):
    """(start, end, quote, tagged) for each string in JavaScript source, where code[start:end] is the text between
    its delimiters. A template literal gives one entry per text part. None if the code cannot be read this way."""
    spans, templates, parens = [], [], []  # templates: (brace depth, tagged) of each open ${
    depth, i, n = 0, 0, len(code)
    regex_ok, word, after_dot = True, "", False  # regex_ok: a / here starts a regular expression, not a division

    def text_part(i, tagged):
        j = i
        while j < n and code[j] != "`" and not code.startswith("${", j):
            j += 2 if code[j] == "\\" else 1
        if j < n:
            spans.append((i, j, "`", tagged))
            return j

    while i < n:
        c = code[i]
        if c.isspace() or c == "\ufeff":
            i += 1
            continue
        if code.startswith("//", i):
            j = code.find("\n", i)
            i = n if j < 0 else j
            continue
        if code.startswith("/*", i):
            j = code.find("*/", i + 2)
            if j < 0: return None
            i = j + 2
            continue
        last_word, word, was_dot, after_dot = word, "", after_dot, False
        if c in "'\"":
            j = i + 1
            while j < n and code[j] != c:
                if code[j] == "\n": return None
                j += 2 if code[j] == "\\" else 1
            if j >= n: return None
            spans.append((i + 1, j, c, False))
            i, regex_ok = j + 1, False
        elif c == "`" or (c == "}" and templates and depth == templates[-1][0] + 1):
            if c == "`":
                tagged = not regex_ok  # tag`...`: the tag function gets the text parts
            else:
                depth, tagged = templates.pop()
            j = text_part(i + 1, tagged)
            if j is None: return None
            if code[j] == "`":
                i, regex_ok = j + 1, False
            else:
                templates.append((depth, tagged))
                depth += 1
                i, regex_ok = j + 2, True
        elif c.isalnum() or c in "_$#\\" or ord(c) > 127:
            j = i
            while j < n and (code[j].isalnum() or code[j] in "_$#\\" or ord(code[j]) > 127):
                j += 2 if code[j] == "\\" else 1
            if c.isdigit():  # 1e+5 and 1.5 as one number
                while j < n and (code[j].isalnum() or code[j] == "." or code[j] in "+-" and code[j - 1] in "eE"
                                 and not code[i:i + 2].lower() == "0x"):
                    j += 1
                regex_ok = False
            else:
                word = code[i:j]
                regex_ok = word in BEFORE_EXPRESSION and not was_dot
            i = j
        elif c == "." and code[i + 1:i + 2].isdigit():
            j = i + 1
            while j < n and (code[j].isalnum() or code[j] == "."):
                j += 1
            i, regex_ok = j, False
        elif c == "/" and regex_ok:
            j, in_class = i + 1, False
            while j < n and (in_class or code[j] != "/"):
                if code[j] == "\n": return None
                if code[j] == "\\":
                    j += 2
                    continue
                in_class = code[j] != "]" if in_class else code[j] == "["
                j += 1
            j += 1
            while j < n and (code[j].isalnum() or code[j] in "_$"):
                j += 1
            if j > n: return None
            i, regex_ok = j, False
        elif c in "+-" and code.startswith(c * 2, i):
            i += 2  # ++ and -- keep what came before: after a++ comes a division
        elif c == ".":
            dots = 3 if code.startswith("...", i) else 1
            after_dot = dots == 1
            i, regex_ok = i + dots, True
        else:
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            elif c == "(":
                parens.append(last_word in ("if", "while", "for", "with"))
            elif c == ")":
                if not parens: return None
            if depth < 0: return None
            # after ) a / divides, unless the ) closes the condition of if, while, for or with
            i, regex_ok = i + 1, (parens.pop() if c == ")" else c != "]")
    return None if templates or parens or depth else spans


def inside(spans, starts, start, end):
    """Index of the string span that holds code[start:end], or None."""
    k = bisect.bisect_right(starts, start) - 1
    return k if k >= 0 and spans[k][0] <= start and end <= spans[k][1] else None


def mirror(urls):
    """Every module the pages load, and the modules those import, by address. Each holds its code, its strings
    and where its imports are, so they can point at the local copies once everything is downloaded."""
    modules, kept, queue = {}, set(), [(url, True) for url in dict.fromkeys(urls)]
    home = posixpath.dirname(queue[0][0]) if queue else ""
    while queue:
        url, needed = queue.pop(0)
        if url in modules: continue
        if len(modules) >= MAX_MODULES:
            raise RuntimeError(f"the site loads more than {MAX_MODULES} scripts")
        try: code = get(url).decode("utf-8")
        except (OSError, UnicodeDecodeError) as e:
            if needed: raise
            print("script left online", url, e); kept.add(url); continue
        base = posixpath.basename(urllib.parse.urlsplit(url).path)
        if posixpath.dirname(url) == home and "?" not in url and re.fullmatch(r"[\w.@-]+\.m?js", base):
            name = base  # the site's own modules keep their names
        else:
            ext = posixpath.splitext(base)[1]
            name = hashlib.sha1(url.encode()).hexdigest()[:12] + (ext if ext in (".mjs", ".json") else ".js")
        spans = literals(code)
        starts = [span[0] for span in spans or ()]
        imports = []
        for m in SPECIFIER.finditer(code):
            if spans is not None:  # an address counts only as a whole string after a real import, not inside text
                k = inside(spans, starts, m.start(3), m.end(3))
                if k is None or spans[k][0] != m.start(3) or inside(spans, starts, m.start(1), m.start(1) + 1) is not None:
                    continue
            if not m[3].startswith(("./", "../", "/", "https://")): continue
            target = urllib.parse.urljoin(url, m[3])
            if target == EDITOR and "createEditorBar" in code:
                imports.append((m.start(3), m.end(3), STUB))
            elif target.startswith(MODULE_HOSTS):
                imports.append((m.start(3), m.end(3), target))
                queue.append((target, spans is not None))
            else:
                kept.add(target)  # another host: it loads from there, as on the original
        modules[url] = {"name": name, "code": code, "spans": spans, "imports": imports}
    return modules, kept


def localized(module, modules, saved):
    """A module's code with its imports and asset links pointed at the local copies, and the number of asset
    links it still has to Framer."""
    code, spans, edits, left = module["code"], module["spans"], [], 0
    for start, end, target in module["imports"]:
        name = STUB if target == STUB else modules.get(target, {}).get("name")
        edits.append((start, end, "./" + name if name else target))  # not saved: load it from Framer, as before

    def link(url):  # absolute, because Framer's code passes image addresses to new URL()
        return f'new URL("../{saved[url]}",import.meta.url).href'

    if spans is None:
        left = sum(1 for _ in links(code))
    for start, end, quote, tagged in spans or ():
        found = [m for m in links(code, start, end) if m[0] in saved]
        if not found: continue
        # an object key such as {"https://...":1} cannot become an expression
        key = (quote != "`" and code[end + 1:end + 80].lstrip()[:1] == ":"
               and code[max(0, start - 80):start - 1].rstrip()[-1:] in ("{", ","))
        if quote == "`" and not tagged:
            edits += [(m.start(), m.end(), "${" + link(m[0]) + "}") for m in found]
        elif quote != "`" and not key:  # "a URL b" becomes ("a "+new URL(...).href+" b")
            edits += [(start - 1, start - 1, "(")] + [(m.start(), m.end(), quote + "+" + link(m[0]) + "+" + quote)
                                                      for m in found] + [(end + 1, end + 1, ")")]
        else:
            left += len(found)
    pieces, at = [], 0
    for start, end, text in sorted(edits):
        pieces += [code[at:start], text]
        at = end
    code = "".join(pieces) + code[at:]
    return re.sub(r"//# sourceMappingURL=\S*\s*$", "", code), left


def local(name):  # "/work" -> work.html
    path = urllib.parse.unquote(name).strip("/")
    path = re.sub(r"[^A-Za-z0-9/_-]", "-", path)
    return (path or "index") + ".html"


def main(start, out, mode="exact"):
    if mode not in ("exact", "static"):
        raise ValueError("mode must be exact or static")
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

    exact = mode == "exact"
    pages = {p: runnable(b) if exact else static(b) for p, b in pages.items()}
    modules, kept = mirror([url for b in pages.values() for url in entries(b)]) if exact else ({}, set())
    # A link in HTML has &amp; where the same link in a script has &, so both are saved by the real address.
    real = {m[0]: html.unescape(m[0]) for b in pages.values() for part in KEEP.split(b)[::2] for m in links(part)}
    real.update({m[0]: m[0] for module in modules.values() for m in links(module["code"])})

    def asset(url):
        image = url.startswith("https://framerusercontent.com/images/")
        try: data, kind = download(url, IMAGE_ACCEPT if image else None)
        except OSError as e: print("asset failed", url, e); return url, None
        ext = posixpath.splitext(urllib.parse.urlsplit(url).path)[1].lower()
        ext = EXTENSIONS.get(kind, ext) if image else ext  # a .jpg address brings WebP
        name = hashlib.sha1(url.encode()).hexdigest()[:16] + (ext if re.fullmatch(r"\.[a-z0-9]{2,5}", ext) else "")
        (out / "assets" / name).write_bytes(data)
        return url, "assets/" + name

    (out / "assets").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as pool: files = {u: n for u, n in pool.map(asset, sorted(set(real.values()))) if n}
    saved = {link: files[url] for link, url in real.items() if url in files}

    left = 0
    if modules:
        (out / "modules").mkdir(exist_ok=True)
        for module in modules.values():
            code, rest = localized(module, modules, saved)
            left += rest
            (out / "modules" / module["name"]).write_bytes(code.encode("utf-8"))
            if STUB in [target for *_, target in module["imports"]]:
                (out / "modules" / STUB).write_bytes(STUB_CODE.encode())
    for path, body in pages.items():
        file = out / local(path); file.parent.mkdir(parents=True, exist_ok=True)
        # exact: from the root, as the router needs anyway; the runtime also imports some script addresses
        # from the page itself, from inside a module. static: relative, so it opens from a file:// folder too.
        up = "/" if exact else "../" * local(path).count("/")
        parts = KEEP.split(body)
        for k in range(0, len(parts), 2):
            parts[k] = ASSET.sub(lambda m: up + saved[m[0]] if m[0] in saved else m[0], parts[k])
            left += sum(1 for _ in links(parts[k]))
        body = "".join(parts)
        if exact:
            name = lambda m: "/modules/" + modules[m[0]]["name"] if m[0] in modules else m[0]
            body = re.sub(r'(?<=")https://[^"]+(?=")', name, body)
        else:
            def link(m):
                url = urllib.parse.urlsplit(urllib.parse.urljoin(urllib.parse.urljoin(start, path), m[2]))
                target = url.path.strip("/")
                if url.netloc != host or target not in pages: return m[0]
                return m[1] + up + local(target) + ("#" + url.fragment if url.fragment else "") + '"'
            body = re.sub(r'(<a\b[^>]*\bhref=")([^"]*)"', link, body)
        file.write_bytes(body.encode("utf-8"))  # as served: no \r\n on Windows

    scripts = f"{len(modules)} scripts, " if exact else ""
    unread = sum(1 for module in modules.values() if module["spans"] is None)
    scripts += f"{unread} of them unread, so their links stay online, " if unread else ""
    print(f"{len(pages)} pages, {scripts}{len(files)}/{len(set(real.values()))} assets, {left} remote asset links left")
    return {"cms": any(".framercms" in m["code"] for m in modules.values()), "kept": sorted(kept)}


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4) or not sys.argv[1].startswith("https://") or sys.argv[3:] not in ([], ["static"]):
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], "static" if sys.argv[3:] else "exact")
