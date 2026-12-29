<p align="center"><img src="assets/icon.png" width="88" height="88" alt="marketplace-mcp-for-framer icon"></p>

<h1 align="center">marketplace-mcp-for-framer</h1>

<p align="center">Framer Marketplace, inside your coding agent.</p>

<p align="center">
  <a href="#install"><strong>Install</strong></a> ·
  <a href="#what-you-get">Features</a> ·
  <a href="#showcase">Showcase</a> ·
  <a href="#tools">Tools</a> ·
  <a href="./REFERENCE.md">Reference</a> ·
  <a href="#creator-rights">Creator rights</a>
</p>

<p align="center">
  <img alt="Python 3.8+" src="https://img.shields.io/badge/Python-3.8%2B-3776AB">
  <img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-2ea44f">
  <img alt="MCP stdio" src="https://img.shields.io/badge/MCP-stdio-222222">
  <img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-D97757">
  <img alt="Codex" src="https://img.shields.io/badge/Codex-175AFF">
  <a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-blue"></a>
  <a href="https://m8ven.ai/mcp/koushik890/marketplace-mcp-for-framer?s=readme"><img alt="M8ven score" src="https://m8ven.ai/badge/mcp/koushik890/marketplace-mcp-for-framer"></a>
</p>

<p align="center">
  <img src="assets/demo.gif" width="880" alt="An agent searches Framer Marketplace for a liquid carousel, exports it and runs it in Vite, then converts the Jett template to static HTML">
</p>

<p align="center"><sub>The tool calls and results are real. Both clips are the output running on a local machine.</sub></p>

marketplace-mcp-for-framer is a local [Model Context Protocol](https://modelcontextprotocol.io/) server for [Framer Marketplace](https://www.framer.com/marketplace/). Your agent searches templates, components, vectors and plugins, checks the price and licence, saves free components as React files, and copies a free template preview or your own published Framer site to files you can host yourself.

> Independent project. Not affiliated with Framer.

## What you get

- **The whole catalog.** In December 2026, Framer's sitemaps listed about 19,000 templates, 13,000 components, 1,700 plugins and 680 vectors. Name search works out of the box, and an [optional index](#search-descriptions-too) adds descriptions.
- **Price and licence first.** Every lookup returns the author, price, licence terms and, where the listing has one, a preview link. Export refuses paid items.
- **Free components as React files.** You get the component, the modules it imports and a wrapper that fills in its default settings and fonts. Code hosted outside Framer is refused, and existing files are never overwritten.
- **A working copy of a published site.** Pages, images, fonts and Framer's own scripts are saved to disk, so animations, tickers, menus and page changes work as on the original. The Jett template came out as 18 pages, 39 scripts and 222 of 222 files local. A `static` mode saves plain HTML without scripts instead.
- **Python standard library only.** Nothing to `pip install`. The tests pass on Python 3.8 and 3.12.

## Showcase

Free listings, looked up with these tools. Each one belongs to its creator.

### Exported components

Saved with `export_item` and running in a Vite and React app.

<table>
  <tr>
    <td width="50%">
      <a href="https://www.framer.com/marketplace/components/liquid-carousel/"><img src="assets/showcase/liquid-carousel.gif" alt="Project slides warping like liquid as the carousel moves"></a>
      <br><sub><b>Liquid Carousel</b> by Armand Luxey</sub>
    </td>
    <td width="50%">
      <a href="https://www.framer.com/marketplace/components/curved-carrousel/"><img src="assets/showcase/curved-carrousel.gif" alt="Photo cards moving along a curved 3D track"></a>
      <br><sub><b>Curved Carrousel</b> by Framer</sub>
    </td>
  </tr>
  <tr>
    <td>
      <a href="https://www.framer.com/marketplace/components/peelable-stickers/"><img src="assets/showcase/peelable-stickers.gif" alt="Stickers peeling off a card as they are dragged"></a>
      <br><sub><b>Peelable Stickers</b> by Matt</sub>
    </td>
    <td>
      <a href="https://www.framer.com/marketplace/components/expand-image-cards/"><img src="assets/showcase/expand-image-cards.gif" alt="Image cards expanding when clicked"></a>
      <br><sub><b>Expand Image Cards</b> by felix strobel</sub>
    </td>
  </tr>
</table>

### Free templates

`get_marketplace_item` returns each one's preview and remix link.

<table>
  <tr>
    <td width="33%">
      <a href="https://www.framer.com/marketplace/templates/jett/"><img src="assets/showcase/jett.jpg" alt="Jett template: large studio name over an orange portrait"></a>
      <br><sub><b>Jett</b> by Mickael zimmer</sub>
    </td>
    <td width="33%">
      <a href="https://www.framer.com/marketplace/templates/kolvex/"><img src="assets/showcase/kolvex.jpg" alt="Kolvex template: agency hero in olive green"></a>
      <br><sub><b>Kolvex</b> by Pedro AGB</sub>
    </td>
    <td width="33%">
      <a href="https://www.framer.com/marketplace/templates/shutter-cinematic/"><img src="assets/showcase/shutter.jpg" alt="Shutter Cinematic template: four dark portrait cards"></a>
      <br><sub><b>Shutter Cinematic</b> by Mostafa Eladawy</sub>
    </td>
  </tr>
  <tr>
    <td>
      <a href="https://www.framer.com/marketplace/templates/varga-lite/"><img src="assets/showcase/varga-lite.jpg" alt="Varga Lite template: oversized name on black"></a>
      <br><sub><b>Varga Lite</b> by Riccardo Marconato</sub>
    </td>
    <td>
      <a href="https://www.framer.com/marketplace/templates/margin-ink/"><img src="assets/showcase/margin-ink.jpg" alt="Margin Ink template: serif headline on a dark page"></a>
      <br><sub><b>Margin Ink</b> by Rypar Studio</sub>
    </td>
    <td>
      <a href="https://www.framer.com/marketplace/templates/novasstudio/"><img src="assets/showcase/novasstudio.jpg" alt="Novasstudio template: photography portfolio with a close-up portrait"></a>
      <br><sub><b>Novasstudio</b> by Nikita Shabunko</sub>
    </td>
  </tr>
</table>

## Install

You need Python 3.8 or later and git.

```sh
git clone https://github.com/Koushik890/marketplace-mcp-for-framer.git
cd marketplace-mcp-for-framer
python test_server.py
```

The test runs offline and prints `ok`. Then add the server to your agent with the absolute path to `server.py`. Use `python3` if that is how you start Python.

**Claude Code**

```sh
claude mcp add --scope user marketplace-mcp-for-framer -- python "/full/path/to/marketplace-mcp-for-framer/server.py"
```

**Codex**

```sh
codex mcp add marketplace-mcp-for-framer -- python "/full/path/to/marketplace-mcp-for-framer/server.py"
```

**Other clients** that run local stdio servers usually take this shape:

```json
{
  "mcpServers": {
    "marketplace-mcp-for-framer": {
      "command": "python",
      "args": ["/full/path/to/marketplace-mcp-for-framer/server.py"]
    }
  }
}
```

Start a new session and try one of these:

> Find a liquid carousel on Framer Marketplace, tell me who made it and whether it is free, then export it into my app.

> Copy my published Framer site to a new folder so I can host it myself.

### Search descriptions too

Search matches item names until you build the index:

```sh
python build_index.py
```

The first run downloads about 330 MB and can take an hour. Run it again later to add new items.

## Tools

| Tool | What it does |
| --- | --- |
| `search_marketplace` | Finds templates, components and vectors. Plugins only when `type` is `plugins`. |
| `get_marketplace_item` | Author, price, preview, licence and how to use one item. |
| `export_item` | Saves a free component as React files, or a free vector as SVG. |
| `convert_template` | Copies a free template preview or your own Framer site, with its animations, or as plain HTML. |

Parameters, limits and example inputs are in the [tool reference](REFERENCE.md). To work inside a Framer project, pair this server with [Framer's official MCP](https://www.framer.com/mcp/): `get_marketplace_item` returns the module or remix link it needs.

## Using exported files

- **React.** Exported components are third-party code, so read them before they run in your app. Install the packages the export lists. That is usually `unframer react react-dom`, and Liquid Carousel also needs `gsap three`. Tested with Vite and React.
- **SVG.** For a vector set, you get the one vector Framer links to.
- **Site copies.** Serve the folder over HTTP with a server that answers `/about` with `about.html`: `npx serve`, Netlify and GitHub Pages do, and Vercel does with `cleanUrls`. Browsers do not run the copy's scripts from a `file://` page. Page text is in the HTML and again in the scripts, so change it in both. Items from CMS collections still load from Framer while the page runs. Framer's analytics, its on-page editor and the "Made in Framer" badge are left out. Forms have not been tested in a copy.
- **Static copies.** With `mode` set to `static`, the copy is plain HTML that opens from disk, but animations, tickers, mobile menus, copy buttons and forms stop working. Both modes save up to 40 pages.

## How it works

- Search reads Framer's public sitemaps. The optional index adds titles, descriptions and tags in a local SQLite full-text table.
- Item lookups read the data embedded in the listing page.
- Export downloads the component's modules from Framer's own hosts, points their imports at the local copies and swaps `framer` and `framer-motion` for [`unframer`](https://www.npmjs.com/package/unframer).
- Conversion downloads each page and every script it loads, points the scripts at local copies of each other and of the images and fonts, and swaps Framer's on-page editor for an empty stub. Images are asked for as WebP. Otherwise Framer's image server can send a full-size JPEG instead of the requested size, and asked for AVIF it changes format between requests, so two copies of the same site would differ.
- At most 10 requests start in a second. When a server answers 429 (too many requests) or 503, the request waits and tries again, up to three attempts in all.

## Privacy

The server runs on your computer and sends nothing to its author. [PRIVACY.md](PRIVACY.md) lists the sites it contacts.

## Creator rights

Marketplace items belong to their creators. Check each listing's licence and [Framer's Community Terms](https://www.framer.com/legal/community-terms/). Free items still carry restrictions: do not redistribute them on their own or build a competing library. Do not convert paid template previews or other people's sites.

The showcase uses screenshots of free listings to show what the tools return. If you made one and want it removed, open an issue.

## Contributing

Issues and pull requests are welcome. Run `python test_server.py` before you open one.

## Licence

The code is licensed under the [MIT License](LICENSE). The screenshots and recordings of Marketplace items belong to their creators, and the MIT License does not cover them.
