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
LIMIT = 275  # max characters of text per page, label and heading included (Google: about 280)

BOILER = ('<style amp-boilerplate>body{-webkit-animation:-amp-start 8s steps(1,end) 0s 1 normal both;-moz-animation:-amp-start 8s steps(1,end) 0s 1 normal both;'
          '-ms-animation:-amp-start 8s steps(1,end) 0s 1 normal both;animation:-amp-start 8s steps(1,end) 0s 1 normal both}'
          '@-webkit-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}@-moz-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}'
          '@-ms-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}@-o-keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}'
          '@keyframes -amp-start{from{visibility:hidden}to{visibility:visible}}</style>'
          '<noscript><style amp-boilerplate>body{-webkit-animation:none;-moz-animation:none;-ms-animation:none;animation:none}</style></noscript>')

CSS = """@font-face{font-family:"Bricolage";src:url("/assets/fonts/bricolage.woff2") format("woff2");font-weight:200 800;font-display:swap}
@font-face{font-family:"Source Serif";src:url("/assets/fonts/serif-400.woff2") format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:"Source Serif";src:url("/assets/fonts/serif-400i.woff2") format("woff2");font-weight:400;font-style:italic;font-display:swap}
amp-story{font-family:"Source Serif",Georgia,serif;color:#1e2a33}
amp-story-page{background:#10261d}
amp-story-page.paper{background:#f4f6f5}
.c{padding:64px 28px 92px;align-content:center}
.c.end{align-content:end;padding-bottom:84px}
.lbl{font:700 12px/1.2 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#d6e85a;margin:0 0 14px}
.paper .lbl{color:#2e6b4e}
h1,h2{font-family:"Bricolage",system-ui,sans-serif;font-weight:700;letter-spacing:-.02em;margin:0 0 18px;color:#f4f6f5}
h1{font-size:46px;line-height:1.02}
h2{font-size:32px;line-height:1.08}
h1 em,h2 em{font-family:"Source Serif",Georgia,serif;font-style:italic;font-weight:400;color:#d6e85a}
.paper h2{color:#1e2a33}
.paper h2 em{color:#2e6b4e}
p.t{font-size:19px;line-height:1.55;margin:0;color:#c9d8d0}
.paper p.t{color:#3d4a52}
p.big{font-family:"Source Serif",Georgia,serif;font-size:25px;line-height:1.4;margin:0;color:#f4f6f5}
.note{margin:22px 0 0;padding-left:14px;border-left:2px solid #d6e85a;font-size:15px;line-height:1.5;font-style:italic;color:#c9d8d0}
.paper .note{color:#5b6770;border-color:#2e6b4e}
dl{margin:6px 0 0;border-top:1px solid #d4ddd8}
dl div{display:grid;grid-template-columns:118px 1fr;gap:14px;padding:13px 0;border-bottom:1px solid #d4ddd8}
dl .hd{padding:0 0 8px;font:700 11px/1.3 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#5b6770}
dt{font-family:"Bricolage",system-ui,sans-serif;font-weight:700;font-size:17px;line-height:1.25;color:#2e6b4e}
dd{margin:0;font-size:16.5px;line-height:1.45;color:#1e2a33}
.shade{background:linear-gradient(180deg,rgba(16,38,29,.35) 0%,rgba(16,38,29,.1) 28%,rgba(16,38,29,.85) 60%,#10261d 82%)}
.figcard{background:#fff;border-radius:14px;padding:10px;margin:0 0 20px}
.foot{align-content:end;padding:0 28px 26px}
.foot p{display:flex;justify-content:space-between;align-items:center;margin:0;font:500 12px/1.3 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;letter-spacing:.04em;color:#c9d8d0}
.paper .foot p{color:#5b6770}
.foot small{font-size:10.5px;letter-spacing:.02em;opacity:.9;text-align:right;max-width:58%}
.brand{display:inline-flex;align-items:center;gap:8px;white-space:nowrap;font:700 16px/1 "Bricolage",system-ui,sans-serif;letter-spacing:0;color:#f4f6f5}
.paper .brand{color:#1e2a33}
.brand svg{width:22px;height:22px}
.cta{text-align:center;justify-items:center}
.cta .logo{width:72px;height:72px;margin:0 auto 18px}
.cta .logo svg{width:72px;height:72px}
.cta p.t{max-width:310px;justify-self:center}
.cta .note{border:0;padding:0;justify-self:center;max-width:290px}
.cta .url{margin:26px 0 0}
.cta .url span{display:inline-block;padding:10px 18px;border:1px solid #d6e85a;font:700 19px/1.2 "Bricolage",system-ui,sans-serif;color:#f4f6f5}"""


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
        ans = first_sentences(plain(m.group(2)), LIMIT - 4 - len(q))
        if len(q) + len(ans) + 4 <= LIMIT:  # a first sentence too long for one page: skip that question
            items.append((q, ans))
    return items


def first_figure(body):
    m = re.search(r"\{\{figure:(.+?)\}\}", body)
    if not m:
        return None
    name, alt, cap = [p.strip() for p in m.group(1).split("|")]
    return name, plain(alt), plain(cap)


def first_table(body, limit=LIMIT):
    """First markdown table of the guide -> (heading above it, (first header, last header), [(first cell, last cell)])."""
    m = re.search(r"((?:^\|.*\|[ \t]*\n?)+)", body, re.M)
    if not m:
        return None
    heads = re.findall(r"^#{2,3} (.+)$", body[:m.start()], re.M)
    rows = [[plain(c) for c in r.strip().strip("|").split("|")] for r in m.group(1).strip().split("\n")]
    if len(rows) < 4 or len(rows[0]) < 2:
        return None
    head = plain(heads[-1]) if heads else ""
    out, total = [], len("Quick guide") + len(head) + len(rows[0][0]) + len(rows[0][-1])
    for r in rows[2:]:
        n = len(r[0]) + len(r[-1])
        if total + n > limit:
            break
        out.append((r[0], r[-1]))
        total += n
        if len(out) == 4:
            break
    if len(out) < 2:
        return None
    return head, (rows[0][0], rows[0][-1]), out


def accent(text):
    """Escape a heading and set its last word in the accent style (italic serif, brand color)."""
    m = re.match(r"^(.*?)(\S+?)([?!.:]?)$", text.strip())
    if not m:
        return esc(text)
    return f"{esc(m.group(1))}<em>{esc(m.group(2))}</em>{esc(m.group(3))}"


def story_path(a):
    return f"/stories/{a['slug']}/"
def build_story(a, *, site, name, owner, topic_name, fig_sizes, logo_svg, ga_id=None):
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
    domain = site.split("//", 1)[1]
    brand = f'<span class="brand">{logo_svg}{esc(name)}</span>'

    def page(pid, inner, *, paper=False, cover=False, cls="c", foot_right=None, outlink=None):
        layers = ""
        if cover:
            layers += (f'<amp-story-grid-layer template="fill"><amp-img src="{bg}" width="720" height="1280" layout="fill" object-fit="cover" '
                       f'alt="{esc(p["alt"])}" animate-in="zoom-out" animate-in-duration="9s"></amp-img></amp-story-grid-layer>'
                       f'<amp-story-grid-layer template="fill" class="shade"></amp-story-grid-layer>')
        layers += f'<amp-story-grid-layer template="vertical" class="{cls}">{inner}</amp-story-grid-layer>'
        if not outlink:
            layers += f'<amp-story-grid-layer template="vertical" class="foot"><p>{brand}{foot_right or f"<span>{domain}</span>"}</p></amp-story-grid-layer>'
        link = (f'<amp-story-page-outlink layout="nodisplay" theme="custom" cta-accent-element="background" cta-accent-color="#2e6b4e">'
                f'<a href="{outlink}">Read the full guide</a></amp-story-page-outlink>' if outlink else "")
        pages.append(f'<amp-story-page id="{pid}"{" class=\"paper\"" if paper else ""}>{layers}{link}</amp-story-page>')

    def lbl(text):
        return f'<p class="lbl" animate-in="fade-in">{esc(text)}</p>'

    def h2(text):
        return f'<h2 animate-in="fly-in-bottom" animate-in-duration=".6s">{accent(text)}</h2>'

    def txt(text, cls="t", delay=".35s"):
        return f'<p class="{cls}" animate-in="fade-in" animate-in-delay="{delay}">{esc(text)}</p>'

    # 1. cover: the guide's real photo, slow zoom, text in HTML (never burned into the image)
    head = title.split(":", 1)[0]
    page("cover", lbl(topic_name) + f'<h1 animate-in="fly-in-bottom" animate-in-duration=".6s">{accent(head)}</h1>' + txt(a.get("card", "")),
         cover=True, cls="c end", foot_right=f'<small>Photo: {esc(p["author"])}, Unsplash</small>')
    # 2-3. the short answer, split at sentence ends
    short = plain(a.get("short", ""))
    problem = a.get("problem", "").strip()
    first = first_sentences(short, LIMIT - len("The short answer") - len(problem) - 2)
    if first:
        page("short", lbl("The short answer") + (h2(f"“{problem}”") if problem else "") + txt(first), paper=True)
    for i, c in enumerate(chunks(short[len(first):].strip(), LIMIT - len("Keep in mind"))):
        page(f"remember-{i + 1}", lbl("Keep in mind") + txt(c, "big", ".2s"))
    # 4. the guide's first table, as label/value rows
    tab = first_table(a["body"])
    if tab:
        th, (h_a, h_b), rows = tab
        dl = f'<div class="hd"><span>{esc(h_a)}</span><span>{esc(h_b)}</span></div>' + "".join(
            f'<div animate-in="fade-in" animate-in-delay="{0.3 + 0.15 * i:.2f}s"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for i, (k, v) in enumerate(rows))
        page("table", lbl("Quick guide") + (h2(th) if th else "") + f"<dl>{dl}</dl>", paper=True)
    # 5. the guide's own figure (original SVG) with its caption
    fig = first_figure(a["body"])
    if fig:
        fname, falt, fcap = fig
        w, h = fig_sizes.get(fname, (800, 450))
        page("figure", lbl("At a glance") + f'<div class="figcard" animate-in="fade-in"><amp-img src="/assets/img/{fname}.svg" width="{w}" height="{h}" '
                       f'layout="responsive" alt="{esc(falt)}"></amp-img></div>' + txt(first_sentences(fcap, 200)))
    # 6. FAQ from the guide (3 at most), alternating paper and dark
    for i, (q, ans) in enumerate(faq(a["body"])[:3]):
        page(f"faq-{i + 1}", lbl("Q&A") + h2(q) + txt(ans), paper=(i % 2 == 1))
    # 7. call to action with the link to the guide
    page("read", f'<div class="logo" animate-in="fade-in">{logo_svg}</div>' + lbl("Full guide") + h2("Read the full guide")
         + txt(desc) + f'<p class="url" animate-in="fade-in" animate-in-delay=".6s"><span>{domain}</span></p>'
         + txt("General education, not veterinary advice.", "note", ".9s"), cls="c cta", outlink=guide)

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
<style amp-custom>{CSS}</style>
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False, separators=(",", ":"))}</script>
</head>
<body>
<amp-story standalone title="{esc(title)}" publisher="{esc(name)}" publisher-logo-src="{logo}"
  poster-portrait-src="{poster}" poster-square-src="{base}-1x1.jpg" poster-landscape-src="{base}-4x3.jpg">
{"".join(pages)}
{analytics}
</amp-story>
</body>
</html>
"""
