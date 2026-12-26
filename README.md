![Framer Marketplace MCP — Search the catalog from your AI assistant. Export free vectors and React components.](assets/banner.png)

# Framer Marketplace MCP

Find templates, components, vectors and plugins from Claude Code or Codex. This local [Model Context Protocol](https://modelcontextprotocol.io/) server runs on **Python 3** with the standard library. It queries Framer Marketplace over the network.

> Independent project. Unaffiliated with Framer.

## Quick start

Clone the repository and open its directory.

```sh
git clone https://github.com/Koushik890/framer-marketplace-mcp.git
cd framer-marketplace-mcp
python test_server.py
```

Choose your client and replace the example path with the absolute path to the cloned server. Use `python3` if that's how you launch Python 3.

**Claude Code**

```sh
claude mcp add --scope user framer-marketplace -- python "/full/path/to/framer-marketplace-mcp/server.py"
```

**Codex**

```sh
codex mcp add framer-marketplace -- python "/full/path/to/framer-marketplace-mcp/server.py"
```

Start a new session and try this prompt.

> Search Framer Marketplace for carousel components. Compare three results by price and preview URL. Check the licence before exporting anything.

## From search to export

| Tool | Example input | Result |
| --- | --- | --- |
| `search_marketplace` | `{"query":"carousel","type":"components"}` | Matching listings. Pass the returned `next_offset` as `offset` for more. |
| `get_marketplace_item` | `{"url":"<listing URL>"}` | Price, preview, licence and usage details. |
| `export_item` | `{"url":"<free listing URL>","outdir":"<absolute folder>"}` | An SVG or React component files. |
| `convert_template` | `{"url":"<published Framer site URL>","outdir":"<absolute folder>"}` | A static HTML copy of a site you have permission to convert. |

Search includes templates, components and vectors by default. Set `type` to `plugins` to find plugins, which run inside Framer. To edit a Framer project, connect [Framer’s official MCP](https://mcp.framer.com/mcp).

### Optional description search

By default, search matches names. Run `python build_index.py` from the repository root to include descriptions. The initial download is about 330 MB and may take an hour.

## Using exported files

- **React** · Review the third-party code before running it. In your app directory, run `npm install unframer react react-dom`. Tested with Vite and React only.
- **SVG** · For a vector set, the exporter saves the single vector linked by Framer.
- **HTML** · Static conversion loses animations, mobile menu behavior, copy buttons and forms.

## Creator rights

Marketplace items belong to their creators. Check each listing’s licence and [Framer’s Community Terms](https://www.framer.com/legal/community-terms/). Free items still carry usage restrictions. Do not redistribute standalone assets or convert paid template previews or other people’s sites.
