# Estrafalarius

[estrafalarius.com](https://www.estrafalarius.com/) is Jose Calleja’s Spanish-language blog, online since about 2009. This repository is the Hugo site that replaced WordPress on 3 December 2026, plus the scripts used for the migration.

Live site: [https://www.estrafalarius.com/](https://www.estrafalarius.com/)

## What is in here

The archive has **1,847 posts** and **6,302 imported comments**. Comments in `data/comments/` store only public fields (name, website, date, and text). Comment emails and IP addresses were not imported.

In December 2026 the site also got a visual redesign: Inter for body text, Literata for titles, a dark mode that follows the system (with a manual override), and [Pagefind](https://pagefind.app/) search.

A 36-post English section lives at [`/en/`](https://www.estrafalarius.com/en/), with reciprocal `hreflang` links between each translation and its Spanish original.

Post URLs, `/feed/`, and the WordPress-style sitemaps were kept as they were, so existing search listings and subscribers would not break. Deploys go to Cloudflare Pages.

## Built with Grok Bot

This migration and redesign were done end to end with [Grok Bot](https://grok.com/), an AI agent fleet:

- A **dev** bot converted the WordPress export to Hugo, imported the comments (without emails or IPs), rebuilt the theme, added the `/en/` section, and prepared production builds.
- An **infra** bot deployed those builds to Cloudflare Pages.
- An **estrafalarius** bot handled editorial work, including the English translations.

The conversion tools in `tools/` are the ones used for that work. The raw WordPress dump is not in this repo.

## Build locally

You need [Hugo](https://gohugo.io/) (extended is fine) and [Pagefind](https://pagefind.app/) (or Node.js, so the script can call `npx pagefind`).

```bash
./build.sh
python3 -m http.server -d public 1313
```

Then open http://127.0.0.1:1313/

`./build.sh` runs a small pre-step that tags video posts, builds the site with Hugo, and generates the Pagefind index.

## License

The **code** in this repository (Hugo configuration, layouts, styles, build scripts, and conversion tools) is released under the [MIT License](LICENSE), Copyright © 2026 Jose Calleja.

The **content** — posts, translations, comments, images, and other media in `content/`, `data/`, and `static/` — is copyright Jose Calleja, all rights reserved.
