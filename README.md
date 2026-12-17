# site_pawsomeplan

Source for **PawsomePlan.com**: reward-based dog training guides and free tools for US dog owners.

## How it works

- `src/content/*.md` – guides (front matter + Markdown). Optional cover fields: `cover_title`, `cover_label`, `cover_icon` (covers are drawn by `covers.py`). Shortcodes: `{{figure:name|alt|caption}}`, `{{video:YOUTUBE_ID|title}}`, `{{affiliate:brain}}`, `{{affiliate:quiz}}`.
- `src/pages/*.md` – About, Contact, policies, and the explanation text of each tool (`tool-*.md`).
- `src/static/` – CSS, JS, self-hosted fonts (SIL OFL), icons, `_headers` (security headers).
- `build.py` – generates the full site into `public/` (pages, original SVG charts, schema.org, sitemap, robots).
- `wrangler.jsonc` – Cloudflare Workers static assets config, serving `public/`.

## Build

```bash
pip install markdown
# only when a new guide cover has to be drawn:
pip install pillow fonttools brotli
python3 build.py
```

## Deploy (Cloudflare)

Connect this repository in Cloudflare > Workers & Pages > Create > Import a repository.
Build command: none needed (the built `public/` folder is committed). Deploy command: `npx wrangler deploy`.

## Adding a guide

1. Create `src/content/my-guide.md` copying the front matter of an existing guide.
2. Run `python3 build.py`, check the page, commit `src/` and `public/`.

## Ads (Ezoic)

AdSense is no longer used. Ads come from Ezoic's JavaScript integration: header scripts (`EZOIC_HEAD` in `build.py`), placeholders 101 (under the article header), 102 (mid-article) and 103 (end of article), and `/ads.txt` redirected to Ezoic's ads.txt manager in `src/static/_redirects`. The CSP in `src/static/_headers` is open to `https:` because ad partners load scripts, frames and images from many domains. Set `EZOIC = False` to remove every ad tag.
