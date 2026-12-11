"""Web Stories (AMP) for the guides: one story per guide at /stories/<slug>/, built from text the guide
already has (title, `short`, its first figure and the FAQ). Nothing is written by hand, so every new guide
gets its story on the next build. Google's rules followed here (Search Central, Web Stories best practices):
valid AMP, self-canonical, indexable and in the sitemap, ~280 characters max per page, no text in the
poster, poster-portrait-src 3:4 >= 640x853, publisher-logo-src square >= 96x96, title < 90 characters,
title/description/OG/Twitter/structured data, alt text, a landing page (/stories/) and links from the guide.

A story needs the guide's real photo (src/photos.json): the poster and backgrounds are portrait crops of it.
"""
import html
import json
import re

import photos

esc = html.escape
LIMIT = 260  # characters of text per page (Google: about 280)

BOILER = ('<style amp-boilerplate>body{-webkit-animation:-amp-start 8s steps(1,end) 0s 1 normal both;-moz-animation:-amp-start 8s steps(1,end) 0s 1 normal both;'
          '-ms-animation:-amp-start 8s steps(1,end) 0s 1 normal both;animation:-amp-start 8s steps(1,end) 0s 1 normal both}'
          '@-webkit-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}@-moz-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}'
          '@-ms-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}@-o-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}'
          '@keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}</style>'
          '<noscript><style amp-boilerplate>body{-webkit-animation:none;-moz-animation:none;-ms-animation:none;animation:none}</style></noscript>')

CSS = """@font-face{font-family:"Bricolage";src:url("SITE/assets/fonts/bricolage.woff2") format("woff2");font-weight:200 800;font-display:swap}
amp-story{font-family:"Bricolage",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#1e2a33}
.shade{background:linear-gradient(180deg,rgba(14,28,22,.55) 0%,rgba(14,28,22,0) 28%,rgba(14,28,22,0) 45%,rgba(14,28,22,.9) 100%)}
.cover{padding:8% 7% 12%;display:flex;flex-direction:column;justify-content:space-between;color:#fff}
.brand{display:flex;align-items:center;gap:.5em;font-weight:700;font-size:1.05em;letter-spacing:.01em}
.brand amp-img{border-radius:8px}
.kicker{display:inline-block;background:#d6e85a;color:#1e2a33;font-weight:700;font-size:.78em;letter-spacing:.08em;text-transform:uppercase;padding:.35em .7em;border-radius:6px;margin:0 0 .8em}
h1{font-size:2.1em;line-height:1.08;margin:0;font-weight:800;letter-spacing:-.01em}
h2{font-size:1.55em;line-height:1.15;margin:0 0 .6em;font-weight:800}
p{font-size:1.18em;line-height:1.42;margin:0}
.credit{font-size:.7em;opacity:.85;margin-top:1.2em}
.text{padding:14% 8% 14%;display:flex;flex-direction:column;justify-content:center}
.green{background:#2e6b4e;color:#fff}
.paper{background:#f4f6f5;color:#1e2a33}
.lime{background:#eef4b9;color:#1e2a33}
.paper .kicker,.lime .kicker{background:#2e6b4e;color:#fff}
.fig{padding:12% 6%;display:flex;flex-direction:column;justify-content:center;background:#fff}
.fig p{font-size:1em;margin-top:1em}
.card{background:#fff;color:#1e2a33;border-radius:16px;padding:7%;margin:0 6% 30%;align-self:end}
.card p{font-size:1.05em}
.end{display:flex;flex-direction:column;justify-content:flex-end}
.num{font-size:.9em;opacity:.8;margin-top:1.4em}"""


def plain(md):
    """Markdown/HTML snippet -> plain text."""
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", md)
    t = re.sub(r"<[^>]+>", "", t)
    t = t.replace("**", "").replace("__", "")
    t = re.sub(r"(?<!\w)\*(?!\s)([^*]+)\*", r"\1", t)
    return html.unescape(re.sub(r"\s+", " ", t)).strip()


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])[\"”)]?\s+(?=[A-Z0-9\"“(])", text) if s]


def chunks(text, limit=LIMIT):
    out, cur = [], ""
    for s in sentences(text):
        if cur and len(cur) + 1 + len(s) > limit:
            out.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        out.append(cur)
    return out


def first_sentences(text, limit):
    out = ""
    for s in sentences(text):
        if out and len(out) + 1 + len(s) > limit:
            break
        out = f"{out} {s}".strip()
    return out


def faq(body):
    if "## Frequently asked questions" not in body:
        return []
    sec = re.split(r"\n## ", body.split("## Frequently asked questions", 1)[1])[0]
    items = []
    for m in re.finditer(r"^### (.+?)\n+(.+?)(?:\n\n|\Z)", sec, re.S | re.M):
        q = plain(m.group(1))
        items.append((q, first_sentences(plain(m.group(2)), LIMIT - len(q))))
    return items


def first_figure(body):
    m = re.search(r"\{\{figure:(.+?)\}\}", body)
    if not m:
        return None
    name, alt, cap = [p.strip() for p in m.group(1).split("|")]
    return name, plain(alt), plain(cap)


def story_path(a):
    return f"/stories/{a['slug']}/"


def build_story(a, *, site, name, owner, topic_name, fig_sizes, ga_id=None):
    """Returns the AMP HTML of the guide's Web Story. a['cover'] must be the photo base (photos.ensure_portrait)."""
    p = a["photo"]
    base = site + a["cover"]
    poster, bg = base + "-3x4.jpg", a["cover"] + "-9x16.jpg"  # bg relative: works on previews too
    guide = site + a["path"]
    canonical = site + story_path(a)
    logo = site + "/icon-512.png"
    page_link, user_link = photos.credit(p)
    title = a["title"]
    desc = a["description"]
    pages = []

    def page(pid, inner, bg_img=None, alt="", outlink=None, cls="text"):
        layers = ""
        if bg_img:
            layers += (f'<amp-story-grid-layer template="fill"><amp-img src="{bg_img}" width="720" height="1280" layout="responsive" alt="{esc(alt)}"></amp-img></amp-story-grid-layer>'
                       f'<amp-story-grid-layer template="fill" class="shade"></amp-story-grid-layer>')
        layers += f'<amp-story-grid-layer template="vertical" class="{cls}">{inner}</amp-story-grid-layer>'
        link = (f'<amp-story-page-outlink layout="nodisplay"><a href="{outlink}" title="{esc(title)}">Read the full guide</a></amp-story-page-outlink>'
                if outlink else "")
        pages.append(f'<amp-story-page id="{pid}">{layers}{link}</amp-story-page>')

    # 1. cover: real photo, no text burned in (the text is HTML)
    page("cover",
         f'<div class="brand"><amp-img src="/icon-512.png" width="36" height="36" layout="fixed" alt=""></amp-img><span>{esc(name)}</span></div>'
         f'<div animate-in="fade-in"><span class="kicker">{esc(topic_name)}</span><h1>{esc(title)}</h1>'
         f'<p class="credit">Photo: {esc(p["author"])} on Unsplash</p></div>',
         bg_img=bg, alt=p["alt"], cls="cover")
    # 2. the short answer, split at sentence ends
    short = chunks(plain(a.get("short", "")))
    for i, c in enumerate(short):
        page(f"short-{i + 1}", f'<div animate-in="fade-in"><span class="kicker">The short answer</span><p>{esc(c)}</p></div>', cls="text green")
    # 3. the guide's own figure (original SVG) with its caption
    fig = first_figure(a["body"])
    if fig:
        fname, falt, fcap = fig
        w, h = fig_sizes.get(fname, (800, 450))
        page("figure", f'<amp-img src="/assets/img/{fname}.svg" width="{w}" height="{h}" layout="responsive" alt="{esc(falt)}"></amp-img>'
                       f'<p>{esc(first_sentences(fcap, LIMIT))}</p>', cls="fig")
    # 4. FAQ from the guide
    for i, (q, ans) in enumerate(faq(a["body"])[:4]):
        cls = "text paper" if i % 2 == 0 else "text lime"
        page(f"faq-{i + 1}", f'<div animate-in="fade-in"><span class="kicker">Q&amp;A</span><h2>{esc(q)}</h2><p>{esc(ans)}</p></div>', cls=cls)
    # 5. last page: what the full guide has, with the link out
    page("read", f'<div class="card"><span class="kicker">Full guide</span><h2>{esc(title)}</h2><p>{esc(a.get("card", ""))}</p>'
                 f'<p class="num">Steps, sources and when to call a professional. Swipe up or tap below.</p></div>',
         bg_img=bg, alt=p["alt"], outlink=guide, cls="end")

    schema = {
        "@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc,
        "image": [{"@type": "ImageObject", "url": poster, "width": 960, "height": 1280}]
        + [{"@type": "ImageObject", "url": f"{base}-{n}.jpg", "width": 1200, "height": h} for n, h in (("16x9", 675), ("4x3", 900), ("1x1", 1200))],
        "datePublished": a["published"], "dateModified": a["updated"],
        "author": {"@type": "Person", "@id": site + "/about/#owner", "name": owner, "url": site + "/about/"},
        "publisher": {"@type": "Organization", "@id": site + "/#org", "name": name, "url": site + "/",
                      "logo": {"@type": "ImageObject", "url": logo, "width": 512, "height": 512}},
        "mainEntityOfPage": canonical, "isBasedOn": guide, "inLanguage": "en-US",
    }
    analytics_js = analytics = ""
    if ga_id:
        analytics_js = '<script async custom-element="amp-analytics" src="https://cdn.ampproject.org/v0/amp-analytics-0.1.js"></script>\n'
        cfg = {"vars": {"gtag_id": ga_id, "config": {ga_id: {"groups": "default"}}}}
        analytics = f'<amp-analytics type="gtag" data-credentials="include"><script type="application/json">{json.dumps(cfg)}</script></amp-analytics>'
    return f"""<!doctype html>
<html amp lang="en-US">
<head>
<meta charset="utf-8">
<title>{esc(title)}</title>
<link rel="canonical" href="{canonical}">
<meta name="viewport" content="width=device-width,minimum-scale=1,initial-scale=1">
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta property="og:site_name" content="{esc(name)}">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{base}-16x9.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="675">
<meta property="og:image:alt" content="{esc(p['alt'])}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{base}-16x9.jpg">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<script async src="https://cdn.ampproject.org/v0.js"></script>
<script async custom-element="amp-story" src="https://cdn.ampproject.org/v0/amp-story-1.0.js"></script>
{analytics_js}{BOILER}
<style amp-custom>{CSS.replace("SITE", site)}</style>
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False, separators=(",", ":"))}</script>
</head>
<body>
<amp-story standalone supports-landscape title="{esc(title)}" publisher="{esc(name)}" publisher-logo-src="{logo}"
  poster-portrait-src="{poster}" poster-square-src="{base}-1x1.jpg" poster-landscape-src="{base}-4x3.jpg">
{"".join(pages)}
{analytics}
</amp-story>
</body>
</html>
"""
