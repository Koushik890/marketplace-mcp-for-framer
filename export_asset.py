"""Save a free marketplace vector as .svg, or a free component as React files. Nothing downloaded is executed."""
import hashlib
import pathlib
import posixpath
import re
import urllib.parse
import xml.etree.ElementTree

import convert_template

HOSTS = ("https://framerusercontent.com/", "https://framer.com/m/")
RUNTIME = {"framer": "unframer", "framer-motion": "unframer"}
# import/export statements, side-effect imports and import() calls; group 3 is the module address
SPECIFIER = re.compile(
    r"""((?:(?<![\w$.])(?:import|export)\b[^;"'`()=]*?(?<![\w$])from|(?<![\w$.])import\s*\(?)\s*)(["'])([^"'\s]+)\2"""
)
BARE = re.compile(r"(?:@[\w.-]+/)?\w[\w.-]*(?:/[\w.-]+)*")

WRAPPER = """import Component from './%(slug)s/%(entry)s'

// Framer's editor normally fills these in from the component's settings.
const defaults = (controls) =>
  Object.fromEntries(
    Object.entries(controls ?? {})
      .map(([key, c]) => [key, c?.type === 'object' ? { ...defaults(c.controls), ...c.defaultValue } : c?.defaultValue])
      .filter(([, value]) => value !== undefined),
  )
const base = { ...defaults(Component.propertyControls), ...Component.defaultProps }

// A published Framer site loads the component's fonts; here we do it.
if (typeof document !== 'undefined') {
  for (const font of (Component.fonts ?? []).flatMap((group) => group.fonts ?? [group])) {
    const family = font.cssFamilyName ?? font.family
    if (!family || !font.url) continue
    const { weight = '400', style = 'normal', unicodeRange } = font
    document.fonts.add(new FontFace(family, `url(${font.url})`, { weight, style, ...(unicodeRange && { unicodeRange }) }))
  }
}

export default function %(name)s(props) {
  return <Component {...base} {...props} />
}
"""


def fetch(url):
    return convert_template.get(url).decode("utf-8")


def modules(entry):
    """The entry module and everything it imports, rewritten to import each other locally."""
    def name(url):
        ext = posixpath.splitext(urllib.parse.urlsplit(url).path)[1]
        return hashlib.sha1(url.encode()).hexdigest()[:12] + (ext if ext in (".mjs", ".json") else ".js")

    files, packages, queue, seen = {}, set(), [entry], {entry}
    while queue:
        url = queue.pop()
        if not url.startswith(HOSTS):
            raise ValueError(f"not exported: it loads code from outside Framer: {url}")
        if len(seen) > 200:  # shortcut: 200-module cap, raise if a real component needs more
            raise ValueError("not exported: it imports more than 200 modules")

        def rewrite(match):
            start, quote, target = match.groups()
            if target in RUNTIME:
                return start + quote + RUNTIME[target] + quote
            if target.startswith(("https://", "http://", "./", "../", "/")):
                full = urllib.parse.urljoin(url, target)
                if full not in seen:
                    seen.add(full)
                    queue.append(full)
                return start + quote + "./" + name(full) + quote
            if BARE.fullmatch(target):
                parts = target.split("/")
                packages.add("/".join(parts[: 2 if target.startswith("@") else 1]))
            return match[0]

        files[name(url)] = SPECIFIER.sub(rewrite, fetch(url))
    return name(entry), files, sorted(packages)


def svg_from(code):
    if code.count("<svg") != 1:
        raise ValueError(f"not exported: expected one SVG in the vector, found {code.count('<svg')}")
    found = re.search(r"<svg\b.*?</svg>", code, re.S)
    if not found:
        raise ValueError("not exported: the SVG is incomplete")
    escapes = {"n": "\n", "t": "\t", "r": "\r"}
    svg = re.sub(
        r"\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)",
        lambda m: chr(int(m[1][1:], 16)) if len(m[1]) > 1 else escapes.get(m[1], m[1]),
        found[0],
        flags=re.S,
    )
    # An SVG opened on its own can run code, so refuse anything that could.
    if re.search(r"<(script|foreignObject|!DOCTYPE|!ENTITY)|\son\w+\s*=|javascript:", svg, re.I):
        raise ValueError("not exported: the SVG contains script-like content")
    try:
        xml.etree.ElementTree.fromstring(svg)
    except xml.etree.ElementTree.ParseError as error:
        raise ValueError(f"not exported: the SVG is not valid XML ({error})") from error
    return svg


def export(kind, slug, module_url, out):
    """slug comes from a validated marketplace URL, so it is safe as a file name."""
    targets = [out / f"{slug}.svg"] if kind == "vectors" else [out / f"{slug}.jsx", out / slug]
    taken = [str(path) for path in targets if path.exists()]
    if taken:
        raise ValueError(f"already exists, nothing overwritten: {', '.join(taken)}")

    # Download everything first, so a failure leaves no half-written export.
    if kind == "vectors":
        entry, files, _ = modules(module_url)
        with_svg = [code for code in files.values() if "<svg" in code]
        svg = svg_from("".join(with_svg))
        out.mkdir(parents=True, exist_ok=True)
        with targets[0].open("x", encoding="utf-8") as file:
            file.write(svg)
        return {"file": str(targets[0])}

    entry, files, packages = modules(module_url)
    name = "".join(part.capitalize() for part in slug.split("-"))
    name = name if name[:1].isalpha() else "Framer" + name
    targets[1].mkdir(parents=True)
    for file_name, code in files.items():
        (targets[1] / file_name).write_text(code, encoding="utf-8")
    with targets[0].open("x", encoding="utf-8") as file:
        file.write(WRAPPER % {"slug": slug, "entry": entry, "name": name})
    return {
        "file": str(targets[0]),
        "modules": len(files),
        "install": "npm install " + " ".join(dict.fromkeys(["unframer", "react", "react-dom", *packages])),
        "use": f"import {name} from './{slug}.jsx' (adjust the path), then <{name} />",
        "warning": "This is third-party code that runs inside your app. Review it before you ship.",
    }
