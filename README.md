<p align="center"><img src="assets/icon.png" width="72" alt="Framer Marketplace MCP"></p>

<h1 align="center">framer-marketplace-mcp</h1>

<p align="center">Search Framer Marketplace and bring free SVGs and React components into your app.</p>

<p align="center">
  <a href="#install"><strong>Install</strong></a> ·
  <a href="#features">Features</a> ·
  <a href="./REFERENCE.md">Tool reference</a> ·
  <a href="#using-exported-files">Exports</a> ·
  <a href="#creator-rights">Creator rights</a>
</p>

<p align="center">
  <img alt="Python 3" src="https://img.shields.io/badge/Python-3-3776AB">
  <img alt="MCP stdio" src="https://img.shields.io/badge/MCP-stdio-222222">
  <img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757">
  <img alt="Codex" src="https://img.shields.io/badge/Codex-175AFF">
</p>

<p align="center"><img src="assets/demo.gif" width="680" alt="Example carousel search returning carousel, carousely and carousel-3d"></p>

Find templates, components, vectors and plugins from Claude Code or Codex. This local [Model Context Protocol](https://modelcontextprotocol.io/) server runs on **Python 3** with the standard library. It queries Framer Marketplace over the network.

> Independent project. Unaffiliated with Framer.

## Features

| Task | Tool | What you get |
| --- | --- | --- |
| Search the catalog | `search_marketplace` | Templates, components and vectors by name, plus plugins on request. |
| Check a listing | `get_marketplace_item` | Price, preview, licence and usage details. |
| Export a free item | `export_item` | SVG or React files saved locally. |
| Convert your published site | `convert_template` | Static HTML with limited interactivity. |

## Install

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

See the [tool reference](REFERENCE.md) for JSON examples, pagination and optional description search.

## Using exported files

- **React** · Review the third-party code before running it. In your app directory, run `npm install unframer react react-dom`. Tested with Vite and React only.
- **SVG** · For a vector set, the exporter saves the single vector linked by Framer.
- **HTML** · Static conversion loses animations, mobile menu behavior, copy buttons and forms.

## Creator rights

Marketplace items belong to their creators. Check each listing’s licence and [Framer’s Community Terms](https://www.framer.com/legal/community-terms/). Free items still carry usage restrictions. Do not redistribute standalone assets or convert paid template previews or other people’s sites.
