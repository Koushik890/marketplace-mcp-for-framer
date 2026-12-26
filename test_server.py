"""Offline self-check: python test_server.py"""
import inspect
import json
import pathlib
import sqlite3
import tempfile
import urllib.error
import urllib.request

import build_index
import server

server.INDEX = pathlib.Path("no-index.db")


def page(attributes):
    record = json.dumps({"resource": {"id": "x", "title": "T", "attributes": attributes}}, separators=(",", ":"))
    return f"<script>self.__next_f.push([1,{json.dumps(record)}])</script>"


def info(kind, **attributes):
    return server.describe(server.parse_item(page(attributes)), kind)


assert info("components", url="https://framer.com/m/A.js", price=None)["module_url"].endswith("A.js")
assert info("templates", remixUrl="https://framer.link/a", price=None)["remix_url"] == "https://framer.link/a"

paid = info("components", url="https://framer.com/m/A.js", price="9", paymentUrl="https://buy.example")
assert paid["paid"] and paid["buy"] and "module_url" not in paid
assert "remix_url" not in info("templates", price="29", remixUrl="https://framer.link/a")
assert "module_url" not in info("plugins", paid=True)

server._slugs.update({kind: [] for kind in server.KINDS})
server._slugs["components"] = ["arc-carousel", "timed-popup", "carousel"]
assert server.search_marketplace("Carousel arc", type="components")["results"][0].endswith("/arc-carousel/")
assert server.search_marketplace("carousel")["total"] == 2
server._slugs["plugins"] = ["carousel-plugin"]
assert server.search_marketplace("carousel")["total"] == 2 and server.search_marketplace()["total"] == 3  # plugins hidden
assert server.search_marketplace("carousel", type="plugins")["total"] == 1
server._slugs["plugins"] = []

seen, offset = [], 0
while offset is not None:
    result = server.search_marketplace(type="components", limit=2, offset=offset)
    seen, offset = seen + result["results"], result["next_offset"]
assert len(seen) == len(set(seen)) == 3

url = server.BASE + "/components/timed-popup/"
long_body = "<p>Image slider &amp; gallery ✓</p>"
data = "74:T%x,%s" % (len(long_body.encode()), long_body) + json.dumps(
    {"resource": {"id": "x", "title": "Timed Popup", "body": "$74", "attributes": {"tags": [{"name": "Free"}]}}},
    separators=(",", ":"),
)
values = build_index.row(url, data)
assert values[5].split() == ["Image", "slider", "&", "gallery", "✓"] and values[6] == "Free"
with tempfile.TemporaryDirectory() as folder:
    server.INDEX = pathlib.Path(folder) / "index.db"
    database = sqlite3.connect(server.INDEX)
    database.execute(build_index.SCHEMA)
    database.execute("INSERT INTO docs VALUES (?,?,?,?,?,?,?)", values)
    database.commit()
    database.close()
    assert server.search_marketplace("sliders")["results"] == [url]  # only the description says slider
    assert server.search_marketplace("popup")["total"] == 1  # index and name match are not doubled
    assert server.search_marketplace("sliders", type="vectors")["total"] == 0

for bad in ("http://localhost/x", "https://www.framer.com/marketplace/components/../../x/"):
    reply = server.handle({"id": 1, "method": "tools/call",
                           "params": {"name": "get_marketplace_item", "arguments": {"url": bad}}})
    assert reply["result"]["isError"]
assert server.handle({"method": "notifications/initialized"}) is None
for tool in server.handle({"id": 1, "method": "tools/list"})["result"]["tools"]:
    # the declared inputs are exactly what the handler takes, so the description cannot drift from the code
    taken = inspect.signature(server.mcp.handlers[tool["name"]]).parameters
    assert list(tool["inputSchema"]["properties"]) == list(taken), tool["name"]
    assert tool["inputSchema"].get("required", []) == [n for n, a in taken.items() if a.default is a.empty], tool["name"]
    hints = tool["annotations"]
    assert len(hints) == 4 and all(type(value) is bool for value in hints.values())
    # a tool that writes files must never claim to be read-only, or a client may run it unasked
    assert hints["readOnlyHint"] == (tool["name"] in ("search_marketplace", "get_marketplace_item"))
import convert_template as ct

page = ct.static('<script>x()</script><div data-framer-appear-id="a" style="opacity:0.001;transform:translateY(-30px)">Hi</div><p style="opacity:0">toast</p>')
assert page == '<div data-framer-appear-id="a" style="opacity:1;transform:translate(0)">Hi</div><p style="opacity:0">toast</p>', page
assert ct.local("") == "index.html" and ct.local("Project/x") == "Project/x.html"
assert ".." not in ct.local("../../etc") and not ct.local("%2e%2e/a").startswith(("/", "."))


def convert(url, outdir):
    message = {"id": 1, "method": "tools/call",
               "params": {"name": "convert_template", "arguments": {"url": url, "outdir": str(outdir)}}}
    return server.handle(message)["result"]


def fake_main(site, out):
    assert site == "https://a.framer.website/"
    print("1 pages")
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text("x")


framer = '<meta name="generator" content="Framer 1">'
server.open_page = lambda url: ("https://a.framer.website/?via=x", framer)
ct.main = fake_main
with tempfile.TemporaryDirectory() as folder:
    new = pathlib.Path(folder) / "site"
    assert convert("http://a.framer.website/", new)["isError"]
    assert convert("https://a.framer.website/", "relative")["isError"]
    result = convert("https://a.framer.website/", new)
    assert "isError" not in result and json.loads(result["content"][0]["text"])["log"] == "1 pages"
    assert convert("https://a.framer.website/", new)["isError"]  # never writes into a used folder
    server.open_page = lambda url: (url, "<html>not Framer</html>")
    assert convert("https://example.com/", pathlib.Path(folder) / "other")["isError"]

import export_asset as ea

svg = '<svg viewBox="0 0 1 1" xmlns="http://www.w3.org/2000/svg"><path d="M0 0"/></svg>'
mods = {
    "https://framer.com/m/A.js@1": 'import e from"https://framerusercontent.com/modules/x/B.js";export default e',
    "https://framerusercontent.com/modules/x/B.js": 'import{motion as m}from"framer-motion";import"./C.js";'
    'import{jsx}from"react/jsx-runtime";import z from"zustand";const t="copied from \'./D.js\'";export default 1',
    "https://framerusercontent.com/modules/x/C.js": "const mask='url(\\'data:image/svg+xml," + svg + "\\')'",
}
ea.fetch = mods.__getitem__
entry, files, packages = ea.modules("https://framer.com/m/A.js@1")
code = "".join(files.values())
assert len(files) == 3 and packages == ["react", "zustand"] and '"unframer"' in code
assert "framerusercontent" not in code and "framer-motion" not in code and "from './D.js'" in code
assert ea.svg_from(mods["https://framerusercontent.com/modules/x/C.js"]) == svg
for bad in ('<svg onload="x()"></svg>', "<svg><script/></svg>", "<svg><a></svg>", svg + svg, "no"):
    try:
        ea.svg_from(bad)
        raise AssertionError(bad)
    except ValueError:
        pass
try:
    mods["https://framer.com/m/A.js@1"] = 'import"https://evil.example/x.js"'
    ea.modules("https://framer.com/m/A.js@1")
    raise AssertionError("loaded code from another host")
except ValueError:
    pass
mods["https://framer.com/m/A.js@1"] = 'import e from"https://framerusercontent.com/modules/x/B.js";export default e'
with tempfile.TemporaryDirectory() as folder:
    out = pathlib.Path(folder)
    result = ea.export("components", "3d-card", "https://framer.com/m/A.js@1", out)
    assert (out / "3d-card.jsx").read_text("utf-8").count("function Framer3dCard(") == 1 and result["modules"] == 3
    assert ea.export("vectors", "moon", "https://framer.com/m/A.js@1", out)["file"].endswith("moon.svg")
    for kind, slug in (("components", "3d-card"), ("vectors", "moon")):
        try:
            ea.export(kind, slug, "https://framer.com/m/A.js@1", out)
            raise AssertionError("overwrote")
        except ValueError:
            pass

server.get_marketplace_item = lambda url: {"use": "Paid item."}
for url, where in ((server.BASE + "/components/a/", "relative"), (server.BASE + "/plugins/a/", "C:/x"),
                   (server.BASE + "/components/a/", str(pathlib.Path.cwd() / "never-made"))):
    reply = server.handle({"id": 1, "method": "tools/call",
                           "params": {"name": "export_item", "arguments": {"url": url, "outdir": where}}})
    assert reply["result"]["isError"]
assert not pathlib.Path("never-made").exists()
# every declared tool reaches a handler (a wrong argument fails inside it), and unknown names are refused
for name in [tool["name"] for tool in server.mcp.tools] + ["nope"]:
    reply = server.handle({"id": 1, "method": "tools/call", "params": {"name": name, "arguments": {"x": 1}}})
    expected = "ValueError: unknown tool" if name == "nope" else "TypeError"
    assert reply["result"]["content"][0]["text"].startswith(expected), (name, reply)

# requests are spaced out, however many threads ask at once
clock, naps = [100.0], []
real_time = ct.time.monotonic, ct.time.sleep
ct.time.monotonic, ct.time.sleep, ct._next_slot = lambda: clock[0], naps.append, 0.0
for _ in range(3):
    ct.rate_limit()
clock[0] += 10
ct.rate_limit()
assert [round(nap, 3) for nap in naps] == [0.1, 0.2], naps
ct.time.monotonic, ct.time.sleep = real_time

# a busy server is waited for (Retry-After, then backoff); other errors are not retried
turns = []
ct.rate_limit = lambda: turns.append(1)  # every attempt takes a turn
waits, codes = [], [(429, {"Retry-After": "1"}), (503, {}), None, (404, {})]


def fake_urlopen(request, timeout):
    failure = codes.pop(0)
    if failure:
        raise urllib.error.HTTPError(request.full_url, failure[0], "x", failure[1], None)
    return "page"


urllib.request.urlopen, ct.time.sleep = fake_urlopen, waits.append
request = urllib.request.Request("https://www.framer.com/")
assert ct.open_url(request) == "page" and waits == [1, 4]
try:
    ct.open_url(request)
    raise AssertionError("retried a 404")
except urllib.error.HTTPError:
    assert waits == [1, 4] and len(turns) == 4
print("ok")
