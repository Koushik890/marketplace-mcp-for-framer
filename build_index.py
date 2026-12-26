"""Index item descriptions into index.db: python build_index.py [max_pages]. Rerun to resume or add new items."""
import concurrent.futures
import gzip
import html
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request

import convert_template
import server

WORKERS = 6
SCHEMA = (
    "CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5("
    "url UNINDEXED, kind UNINDEXED, name, title, about, body, tags, tokenize='porter unicode61')"
)


def fetch_flight(url):
    """Page data only (RSC payload), gzipped: about 10 KB instead of 110 KB of HTML."""
    headers = {"User-Agent": "marketplace-mcp-for-framer/1.0", "RSC": "1", "Accept-Encoding": "gzip"}
    for attempt in range(5):
        convert_template.rate_limit()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
                data = response.read()
                if response.headers.get("Content-Encoding") == "gzip":
                    data = gzip.decompress(data)
                return data.decode("utf-8")
        except (OSError, EOFError) as error:
            permanent = isinstance(error, urllib.error.HTTPError) and error.code < 500 and error.code != 429
            if permanent or attempt == 4:
                raise
            time.sleep(5 * 2**attempt)


def body_text(data, body):
    """Long bodies are stored apart as '<id>:T<hex byte length>,<text>' and referenced as '$<id>'."""
    if re.fullmatch(r"\$[0-9a-f]+", body):
        found = re.search(rf"(?<![0-9a-f]){body[1:]}:T([0-9a-f]+),", data)
        body = ""
        if found:
            body = data[found.end() :].encode()[: int(found[1], 16)].decode("utf-8", "ignore")
    return html.unescape(re.sub(r"<[^>]+>", " ", body))


def row(url, data):
    kind, name = server.ITEM_URL.fullmatch(url).groups()
    item = server.parse_record(data)
    attributes = item.get("attributes") or {}
    labels = [attributes.get("mainCategory")]
    for key in ("categories", "styles", "tags"):
        labels += attributes.get(key) or []
    return (
        url,
        kind,
        name.replace("-", " "),
        item.get("title") or "",
        item.get("introduction") or "",
        body_text(data, item.get("body") or ""),
        " ".join(label.get("name", "") for label in labels if isinstance(label, dict)),
    )


def main(max_pages=None):
    database = sqlite3.connect(server.INDEX)
    database.execute("PRAGMA journal_mode=WAL")  # lets the server search while this writes
    database.execute(SCHEMA)
    done = {url for (url,) in database.execute("SELECT url FROM docs")}
    todo = [
        url
        for kind in server.KINDS
        for url in (f"{server.BASE}/{kind}/{slug}/" for slug in server.slugs(kind))
        if url not in done
    ][:max_pages]
    print(f"{len(done)} already indexed, {len(todo)} to fetch", flush=True)

    def work(url):
        try:
            return row(url, fetch_flight(url)), None
        except Exception as error:  # one bad page must not stop the run; a rerun retries it
            return None, f"{url} {type(error).__name__}: {error}"

    failed = []
    with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
        for count, (values, error) in enumerate(pool.map(work, todo), 1):
            if error:
                failed.append(error)
            else:
                database.execute("INSERT INTO docs VALUES (?,?,?,?,?,?,?)", values)
            if count % 200 == 0 or count == len(todo):
                database.commit()
                print(f"{count}/{len(todo)} done, {len(failed)} failed", flush=True)
    database.close()
    print(*failed[:20], sep="\n")
    print(f"finished: {len(todo) - len(failed)} added, {len(failed)} failed")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
