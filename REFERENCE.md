# Tool reference

| Tool | Parameters | Result |
| --- | --- | --- |
| `search_marketplace` | `query` (empty lists everything), `type` (`templates`, `components`, `plugins`, `vectors`), `limit` (1 to 50, default 20), `offset` | `total`, listing URLs in `results`, and `next_offset` for the next page. |
| `get_marketplace_item` | `url` | Title, author, price, preview, licence and how to use the item. |
| `export_item` | `url` of a free component or vector, `outdir` (absolute) | An SVG, or a `.jsx` wrapper with a folder of modules. Never overwrites files. |
| `convert_template` | `url` (https, a published Framer site), `outdir` (absolute, new or empty), `mode` (`exact`, the default, or `static`) | A copy of up to 40 pages. `exact` keeps Framer's scripts and needs an HTTP server; `static` is plain HTML without them. Takes about a minute. |

Search includes templates, components and vectors by default. Set `type` to `plugins` to find plugins, which run inside Framer. To edit a Framer project, connect [Framer's official MCP](https://mcp.framer.com/mcp).

## Example inputs

```json
{"query": "carousel", "type": "components"}
{"url": "https://www.framer.com/marketplace/components/liquid-carousel/"}
{"url": "https://www.framer.com/marketplace/components/liquid-carousel/", "outdir": "/path/to/app/src/framer"}
{"url": "https://yoursite.framer.website/", "outdir": "/path/to/new-folder"}
```

One line per tool, in the order of the table above.

## Description search

By default, search matches names. Run `python build_index.py` from the repository root to include descriptions. The initial download is about 330 MB and may take an hour.
