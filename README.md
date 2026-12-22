# framer-marketplace-mcp

A local MCP server for finding Framer Marketplace items and using free ones outside Framer.
Python 3 standard library only, no dependencies. Not affiliated with Framer.

## Tools

| Tool | What it does |
|---|---|
| `search_marketplace` | Search templates, components and vectors. Plugins only with `type: "plugins"`. |
| `get_marketplace_item` | Price, preview, licence and how to use one item. |
| `export_item` | Save a free vector as `.svg`, or a free component as React files. |
| `convert_template` | Save a published Framer site as static HTML. |

## Install

```sh
git clone https://github.com/Koushik890/framer-marketplace-mcp
claude mcp add --scope user framer-marketplace -- python /full/path/to/framer-marketplace-mcp/server.py
```

For Codex: `codex mcp add framer-marketplace -- python /full/path/to/server.py`

Optional, to search descriptions and not only names (about 330 MB of downloads, about an hour):

```sh
python build_index.py
```

To add items to a Framer project, also connect Framer's official MCP at `https://mcp.framer.com/mcp`.

## Limits

- Exported components need `npm install unframer react react-dom`. Tested in Vite + React only.
- A vector set exports only the one vector Framer links to.
- Converted sites lose animations, the mobile menu, copy buttons and forms.
- Exported component code is third-party code that runs in your app. Review it.

## Licences

Marketplace items belong to their creators and follow
[Framer's Community Terms](https://www.framer.com/legal/community-terms/).
Do not redistribute them on their own. Do not convert paid template previews or other people's sites.

## Test

```sh
python test_server.py
```
