# Privacy

marketplace-mcp-for-framer runs on your computer. It has no accounts, analytics or telemetry, and it sends nothing to its author.

## What it contacts

The server requests pages and files from these sites when you use a tool:

- `framer.com` and `www.framer.com`, for Marketplace listings and component code
- `framerusercontent.com`, for component code, images and fonts
- `app.framerstatic.com` and `fonts.gstatic.com`, for files a converted site uses
- the address you give to `convert_template`

`build_index.py` downloads listing pages from `framer.com`. Each of these sites sees your IP address and a User-Agent that names this tool, and handles them under its own privacy policy.

Exported components can load images and fonts from these servers when your app runs. A site copied in `exact` mode loads the items of its CMS collections, and their images, from `framerusercontent.com` while it runs, as the original does.

## What it stores

The files you export or convert, and `index.db` if you build it. They stay on your computer.

Your agent sees the tool inputs and results, and its own privacy policy covers that.

## Questions

Open an issue on this repository.
