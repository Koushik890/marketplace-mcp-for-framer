# Tool reference


| Tool | Example input | Result |
| --- | --- | --- |
| `search_marketplace` | `{"query":"carousel","type":"components"}` | Matching listings. Pass the returned `next_offset` as `offset` for more. |
| `get_marketplace_item` | `{"url":"<listing URL>"}` | Price, preview, licence and usage details. |
| `export_item` | `{"url":"<free listing URL>","outdir":"<absolute folder>"}` | An SVG or React component files. |
| `convert_template` | `{"url":"<published Framer site URL>","outdir":"<absolute folder>"}` | A static HTML copy of a site you have permission to convert. |

Search includes templates, components and vectors by default. Set `type` to `plugins` to find plugins, which run inside Framer. To edit a Framer project, connect [Framer’s official MCP](https://mcp.framer.com/mcp).


## Description search

By default, search matches names. Run `python build_index.py` from the repository root to include descriptions. The initial download is about 330 MB and may take an hour.

