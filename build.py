#!/usr/bin/env python3
"""Static site generator for PawsomePlan.com.

Usage:  python3 build.py        -> writes the finished site to ./public
Edit articles in src/content/*.md and plain pages in src/pages/*.md, then run again.
Requires: pip install markdown
(Drawing a new guide cover also needs: pip install pillow fonttools brotli. See covers.py.)
"""
import hashlib
import html
import json
import math
import os
import re
import shutil
from datetime import date
from pathlib import Path

import markdown

import covers
import photos
import stories

ROOT = Path(__file__).parent
SRC = ROOT / "src"
OUT = ROOT / "public"
SITE = "https://pawsomeplan.com"
NAME = "PawsomePlan"
TAGLINE = "Dog training guides and tools, built on what vets and shelters recommend."
EMAIL = os.environ.get("SITE_EMAIL", "hello@pawsomeplan.com")  # set SITE_EMAIL to publish another contact address
OWNER = "Douglas Maxwell"
BUILD_DATE = date.today().isoformat()
GA_ID_GA4 = "G-YSD6NS7D6J"  # GA4 measurement ID, used by amp-analytics in the Web Stories (AMP cannot load GTM)
GA_ID = "GTM-N27QP5J5"  # Google tag ID from Google Analytics; empty = no analytics
# ga.js sets up dataLayer and loads the Google tag after the page has loaded,
# so analytics never blocks rendering (PageSpeed: render-blocking + unused JS).
GA_JS = (
    "window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}\n"
    "gtag('js',new Date());\n"
    "(function(){function l(){var s=document.createElement('script');s.async=true;"
    f"s.src='https://www.googletagmanager.com/gtm.js?id={GA_ID}';document.head.appendChild(s);}}\n"
    "if(document.readyState==='complete'){l();}else{window.addEventListener('load',l,{once:true});}})();\n"
)
# /assets/* is served as immutable for a year, so the ?v= must change whenever the
# file changes: use a hash of the content, not the build date (a stale ga.js without
# the GTM loader stayed cached under ?v=<date> and analytics stopped recording).
def _v(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:10]
GA_HEAD = f'\n<script src="/assets/ga.js?v={_v(GA_JS)}" defer></script>' if GA_ID else ""
# Ezoic (JavaScript "standalone" integration, docs.ezoic.com/docs/ezoicads/integration/).
# AdSense account was closed (12/2026). Ezoic is switched off (12/2026: Douglas chose Adsterra);
# Ezoic requires that no other ad code is on the site, so only one of EZOIC/ADSTERRA may be True. The privacy (CMP)
# scripts must load first, then sa.min.js. Placeholders are empty divs (no styling,
# per Ezoic) and one ezstandalone.showAds(...) call per page lists every id on it.
EZOIC = False
EZOIC_HEAD = (
    '<script data-cfasync="false" src="https://cmp.gatekeeperconsent.com/min.js"></script>\n'
    '<script data-cfasync="false" src="https://the.gatekeeperconsent.com/cmp.min.js"></script>\n'
    '<script async src="https://www.ezojs.com/ezoic/sa.min.js"></script>\n'
    '<script>window.ezstandalone=window.ezstandalone||{};ezstandalone.cmd=ezstandalone.cmd||[];</script>\n'
    '<script src="https://ezoicanalytics.com/analytics.js"></script>\n'
) if EZOIC else ""
# Adsterra (publisher site id 6289891, banners only: no popunder/social bar).
# Slots: 101 top and 103 end = Banner 300x250 (unit 32928038), 102 middle = Native Banner
# (unit 32928037, its container id may appear only once per page).
ADSTERRA = True
ADSTERRA_BANNER_KEY = "73ce82ff62fb5afa2df5070e5e7527bb"
ADSTERRA_NATIVE_KEY = "48034f1d98c1352aefbfc501286b145e"
ADSTERRA_HOST = "https://bauval.org"
def _adsterra_slot(n):
    if n == 102:
        inner = (f'<script async data-cfasync="false" src="{ADSTERRA_HOST}/21/{ADSTERRA_NATIVE_KEY}"></script>'
                 f'<div id="container-{ADSTERRA_NATIVE_KEY}"></div>')
        return f'<div class="ad-slot ad-native" aria-label="Advertisement">{inner}</div>'
    inner = ("<script>atOptions={'key':'" + ADSTERRA_BANNER_KEY + "','format':'iframe','height':250,'width':300,'params':{}};</script>"
             f'<script data-cfasync="false" src="{ADSTERRA_HOST}/22/{ADSTERRA_BANNER_KEY}"></script>')
    return f'<div class="ad-slot ad-300" aria-label="Advertisement">{inner}</div>'
def ez_slot(n):
    if EZOIC:
        return f'<div id="ezoic-pub-ad-placeholder-{n}"></div>'
    return _adsterra_slot(n) if ADSTERRA else ""
def ez_show(ids):
    if not (EZOIC and ids):
        return ""
    return ("<script>ezstandalone.cmd.push(function(){ezstandalone.showAds("
            + ",".join(str(i) for i in ids) + ");});</script>")
SITE_JS_V = _v((Path(__file__).resolve().parent / "src" / "static" / "assets" / "site.js").read_text(encoding="utf-8"))
# Inline the stylesheet: it is small (~15 KB, ~4 KB compressed) and was the main
# render-blocking request on every page.
SITE_CSS = (Path(__file__).resolve().parent / "src" / "static" / "assets" / "site.css").read_text(encoding="utf-8").strip()

AFFILIATES = {
    "brain": {
        "url": "https://6c6d46uaj7z9uta6s2kmc9pc1k.hop.clickbank.net",
        "name": "Brain Training for Dogs",
        "pitch": "An online course built around 21 games that work on focus, impulse control and basic obedience. It suits owners who want a day-by-day structure instead of piecing together free videos.",
        "cta": "See the Brain Training for Dogs course",
    },
    "quiz": {
        "url": "https://3fb09yv6qcucvy10r8w7edsofg.hop.clickbank.net",
        "name": "My Dog Plan Quiz",
        "pitch": "A short quiz that builds a 21-day plan around one problem, such as barking, leash pulling or anxiety. Useful if you want someone else to set the order of the exercises.",
        "cta": "Take the My Dog Plan quiz",
    },
}

TOPICS = {
    "aggression": ("Aggression and reactivity", "Why dogs growl, lunge and bite, and how to work on it safely."),
    "barking": ("Barking", "Find the reason behind the barking and teach your dog something to do instead."),
    "puppy": ("Puppy training", "Biting, manners and the first months with a new puppy."),
    "potty": ("Potty training", "Schedules, accidents and realistic timelines for house training."),
    "crate": ("Crate training", "How to make the crate a place your dog chooses to rest."),
    "anxiety": ("Anxiety and fear", "Separation anxiety, fear and stress in dogs: how to read the signs, what helps at home, and when to call your vet or a behaviorist."),
    "training": ("Obedience and manners", "Recall, leash walking, tricks and everyday manners, taught with rewards."),
}

# Meta description (120-155 chars) and intro paragraph for each /topics/ page.
TOPIC_META = {
    "puppy": "Puppy training guides for the first months: how to stop puppy biting, start potty training and make the crate a calm place, all with reward-based methods.",
    "potty": "Potty training guides for puppies: a daily schedule that prevents accidents, what to do when they happen, and how long house training usually takes.",
    "crate": "Crate training guides: pick the right crate size, build up time inside in small steps, and handle crying at night without punishment or force.",
    "barking": "Dog barking guides: work out whether your dog barks from alert, boredom, fear or demand, then teach a quieter behavior that gets the same result.",
    "aggression": "Guides for reactive and aggressive dogs: why dogs growl, lunge and bite, how to keep everyone safe today, and when to bring in a vet or behaviorist.",
}
TOPIC_INTRO = {
    "puppy": "The first months with a puppy are mostly about prevention: managing biting before it becomes a habit, building a routine your puppy can predict, and making new experiences feel safe. These guides cover what to do in the moment and what to practice each day. Start with the problem that is costing you the most sleep, then use the <a href=\"/tools/puppy-socialization-checklist/\">socialization checklist</a> to plan the weeks ahead.",
    "potty": "House training goes faster when you take your puppy out before it needs to go, reward the right spot, and supervise closely inside. These guides give you a daily schedule, a plan for accidents that doesn't involve scolding, and a realistic idea of how long the whole process takes.",
    "crate": "A crate works when your dog sees it as a safe place to rest, not a punishment. These guides show how to pick the right size, build up time inside in small steps, and handle whining without forcing the issue.",
    "barking": "Barking is communication, and the fix depends on what your dog is trying to say. These guides help you sort alert, boredom, fear and demand barking, and teach a quieter behavior that earns the same result.",
    "aggression": "Growling, lunging and snapping are warnings, and they deserve a careful response. These guides explain the common triggers, how to keep people and dogs safe right now, and when to involve your vet or a qualified behavior professional.",
}

NAV = [("/guides/", "Guides"), ("/tools/", "Tools"), ("/about/", "About")]

# Official social profiles (footer links + Organization sameAs)
SOCIAL = [
    ("Instagram", "https://www.instagram.com/pawsomeplan/", "M7.0301.084c-1.2768.0602-2.1487.264-2.911.5634-.7888.3075-1.4575.72-2.1228 1.3877-.6652.6677-1.075 1.3368-1.3802 2.127-.2954.7638-.4956 1.6365-.552 2.914-.0564 1.2775-.0689 1.6882-.0626 4.947.0062 3.2586.0206 3.6671.0825 4.9473.061 1.2765.264 2.1482.5635 2.9107.308.7889.72 1.4573 1.388 2.1228.6679.6655 1.3365 1.0743 2.1285 1.38.7632.295 1.6361.4961 2.9134.552 1.2773.056 1.6884.069 4.9462.0627 3.2578-.0062 3.668-.0207 4.9478-.0814 1.28-.0607 2.147-.2652 2.9098-.5633.7889-.3086 1.4578-.72 2.1228-1.3881.665-.6682 1.0745-1.3378 1.3795-2.1284.2957-.7632.4966-1.636.552-2.9124.056-1.2809.0692-1.6898.063-4.948-.0063-3.2583-.021-3.6668-.0817-4.9465-.0607-1.2797-.264-2.1487-.5633-2.9117-.3084-.7889-.72-1.4568-1.3876-2.1228C21.2982 1.33 20.628.9208 19.8378.6165 19.074.321 18.2017.1197 16.9244.0645 15.6471.0093 15.236-.005 11.977.0014 8.718.0076 8.31.0215 7.0301.0839m.1402 21.6932c-1.17-.0509-1.8053-.2453-2.2287-.408-.5606-.216-.96-.4771-1.3819-.895-.422-.4178-.6811-.8186-.9-1.378-.1644-.4234-.3624-1.058-.4171-2.228-.0595-1.2645-.072-1.6442-.079-4.848-.007-3.2037.0053-3.583.0607-4.848.05-1.169.2456-1.805.408-2.2282.216-.5613.4762-.96.895-1.3816.4188-.4217.8184-.6814 1.3783-.9003.423-.1651 1.0575-.3614 2.227-.4171 1.2655-.06 1.6447-.072 4.848-.079 3.2033-.007 3.5835.005 4.8495.0608 1.169.0508 1.8053.2445 2.228.408.5608.216.96.4754 1.3816.895.4217.4194.6816.8176.9005 1.3787.1653.4217.3617 1.056.4169 2.2263.0602 1.2655.0739 1.645.0796 4.848.0058 3.203-.0055 3.5834-.061 4.848-.051 1.17-.245 1.8055-.408 2.2294-.216.5604-.4763.96-.8954 1.3814-.419.4215-.8181.6811-1.3783.9-.4224.1649-1.0577.3617-2.2262.4174-1.2656.0595-1.6448.072-4.8493.079-3.2045.007-3.5825-.006-4.848-.0608M16.953 5.5864A1.44 1.44 0 1 0 18.39 4.144a1.44 1.44 0 0 0-1.437 1.4424M5.8385 12.012c.0067 3.4032 2.7706 6.1557 6.173 6.1493 3.4026-.0065 6.157-2.7701 6.1506-6.1733-.0065-3.4032-2.771-6.1565-6.174-6.1498-3.403.0067-6.156 2.771-6.1496 6.1738M8 12.0077a4 4 0 1 1 4.008 3.9921A3.9996 3.9996 0 0 1 8 12.0077"),
    ("Facebook", "https://www.facebook.com/profile.php?id=61597070471121", "M9.101 23.691v-7.98H6.627v-3.667h2.474v-1.58c0-4.085 1.848-5.978 5.858-5.978.401 0 .955.042 1.468.103a8.68 8.68 0 0 1 1.141.195v3.325a8.623 8.623 0 0 0-.653-.036 26.805 26.805 0 0 0-.733-.009c-.707 0-1.259.096-1.675.309a1.686 1.686 0 0 0-.679.622c-.258.42-.374.995-.374 1.752v1.297h3.919l-.386 2.103-.287 1.564h-3.246v8.245C19.396 23.238 24 18.179 24 12.044c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.628 3.874 10.35 9.101 11.647Z"),
    ("Pinterest", "https://www.pinterest.com/pawsomeplan/", "M12.017 0C5.396 0 .029 5.367.029 11.987c0 5.079 3.158 9.417 7.618 11.162-.105-.949-.199-2.403.041-3.439.219-.937 1.406-5.957 1.406-5.957s-.359-.72-.359-1.781c0-1.663.967-2.911 2.168-2.911 1.024 0 1.518.769 1.518 1.688 0 1.029-.653 2.567-.992 3.992-.285 1.193.6 2.165 1.775 2.165 2.128 0 3.768-2.245 3.768-5.487 0-2.861-2.063-4.869-5.008-4.869-3.41 0-5.409 2.562-5.409 5.199 0 1.033.394 2.143.889 2.741.099.12.112.225.085.345-.09.375-.293 1.199-.334 1.363-.053.225-.172.271-.401.165-1.495-.69-2.433-2.878-2.433-4.646 0-3.776 2.748-7.252 7.92-7.252 4.158 0 7.392 2.967 7.392 6.923 0 4.135-2.607 7.462-6.233 7.462-1.214 0-2.354-.629-2.758-1.379l-.749 2.848c-.269 1.045-1.004 2.352-1.498 3.146 1.123.345 2.306.535 3.55.535 6.607 0 11.985-5.365 11.985-11.987C23.97 5.39 18.592.026 11.985.026L12.017 0z"),
]
SOCIAL_HTML = ('<ul class="social" aria-label="Follow {} on social media">'.format(NAME) + "".join(
    f'<li><a href="{url}" target="_blank" rel="me noopener" aria-label="{label}" title="{label}">'
    f'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="{path}"/></svg></a></li>'
    for label, url, path in SOCIAL) + "</ul>")

LOGO = ('<svg viewBox="0 0 40 40" aria-hidden="true" focusable="false">'
        '<circle cx="20" cy="20" r="19" fill="#2e6b4e"/>'
        '<ellipse cx="20" cy="25" rx="7.2" ry="6" fill="#f4f6f5"/>'
        '<ellipse cx="11.5" cy="17" rx="3" ry="3.8" fill="#f4f6f5"/>'
        '<ellipse cx="16.5" cy="11.5" rx="3" ry="3.8" fill="#f4f6f5"/>'
        '<ellipse cx="23.5" cy="11.5" rx="3" ry="3.8" fill="#f4f6f5"/>'
        '<ellipse cx="28.5" cy="17" rx="3" ry="3.8" fill="#f4f6f5"/>'
        '<path d="M8 33 C 16 27, 26 38, 33 29" stroke="#d6e85a" stroke-width="2.4" fill="none" stroke-linecap="round"/></svg>')

esc = html.escape


# ---------------------------------------------------------------- helpers
def page_url(path):
    return SITE + path


def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "</script>"


def human_date(iso):
    d = date.fromisoformat(iso)
    return d.strftime("%B %-d, %Y")


def write(path, text):
    target = OUT / path.lstrip("/")
    if path.endswith("/"):
        target = target / "index.html"
    if target.suffix == ".html":
        # Cloudflare's Email Obfuscation rewrites mailto: links to /cdn-cgi/l/email-protection, which returns 404
        # to crawlers (site audits report a broken link and a 4XX page). <!--email_off--> turns it off for these links.
        text = re.sub(r'(<a [^>]*href="mailto:[^"]*"[^>]*>.*?</a>)', r'<!--email_off-->\1<!--/email_off-->', text)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def parse_front(text):
    meta, body = {}, text
    if text.startswith("---"):
        _, fm, body = text.split("---", 2)
        for line in fm.strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    return meta, body.strip()


# ---------------------------------------------------------------- layout
def layout(*, path, title, description, body, schema=None, og_type="website", noindex=False, extra_head="", og_image=None):
    canonical = page_url(path)
    nav_items = "".join(
        f'<li><a href="{href}"{" aria-current=\"page\"" if path.startswith(href) else ""}>{label}</a></li>' for href, label in NAV)
    meta_img = photo_metadata(body)
    schemas = "".join(jsonld(s) for s in (schema or []) + ([meta_img] if meta_img else []))
    robots = '<meta name="robots" content="noindex, follow">' if noindex else '<meta name="robots" content="index, follow, max-image-preview:large">'
    year = BUILD_DATE[:4]
    return f"""<!doctype html>
<html lang="en-US">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{EZOIC_HEAD}<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
{robots}
<meta name="msvalidate.01" content="AD1D5B0EBED015D69D6D0D33F14DFB90">
<meta name="theme-color" content="#2e6b4e">
<meta property="og:site_name" content="{NAME}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE + (og_image or DEFAULT_OG)[0]}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="{(og_image or DEFAULT_OG)[1]}">
<meta property="og:image:alt" content="{esc((og_image or DEFAULT_OG)[2])}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE + (og_image or DEFAULT_OG)[0]}">
<link rel="alternate" type="application/rss+xml" title="{NAME}: new dog training guides" href="{SITE}/feed.xml">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/assets/fonts/bricolage.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/serif-400.woff2" as="font" type="font/woff2" crossorigin>
<style>{SITE_CSS}</style>{GA_HEAD}
{extra_head}{schemas}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="/" aria-label="{NAME} home">{LOGO}<span>{NAME}</span></a>
    <nav class="nav" aria-label="Main"><ul>{nav_items}</ul></nav>
    <details class="menu"><summary>Menu</summary><ul>{nav_items}<li><a href="/contact/">Contact</a></li></ul></details>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <div class="footer-grid">
      <div>
        <a class="brand" href="/">{LOGO}<span>{NAME}</span></a>
        <p style="margin-top:1rem;max-width:22rem">{TAGLINE}</p>
        {SOCIAL_HTML}
      </div>
      <div><h2>Guides</h2><ul>
        <li><a href="/topics/aggression/">Aggression and reactivity</a></li>
        <li><a href="/topics/barking/">Barking</a></li>
        <li><a href="/topics/puppy/">Puppy training</a></li>
        <li><a href="/topics/potty/">Potty training</a></li>
        <li><a href="/topics/crate/">Crate training</a></li>
      </ul></div>
      <div><h2>Tools</h2><ul>
        <li><a href="/tools/dog-age-calculator/">Dog age calculator</a></li>
        <li><a href="/tools/puppy-food-calculator/">Puppy food calculator</a></li>
        <li><a href="/tools/puppy-socialization-checklist/">Socialization checklist</a></li>
      </ul></div>
      <div><h2>About</h2><ul>
        <li><a href="/about/">About us</a></li>
        <li><a href="/editorial-policy/">How we research</a></li>
        <li><a href="/stories/">Web Stories</a></li>
        <li><a href="/contact/">Contact</a></li>
        <li><a href="/privacy-policy/">Privacy policy</a></li>
        <li><a href="/terms/">Terms of use</a></li>
        <li><a href="/affiliate-disclosure/">Affiliate disclosure</a></li>
      </ul></div>
    </div>
    <p class="fine">&copy; {year} {NAME}. Our guides are general education, not veterinary advice. If your dog is in pain, sick or has bitten someone, talk to your veterinarian first. Some links are affiliate links; see our <a href="/affiliate-disclosure/">disclosure</a>.</p>
  </div>
</footer>
<script src="/assets/site.js?v={SITE_JS_V}" defer></script>
</body>
</html>
"""


def org_schema():
    return {
        "@context": "https://schema.org",
        "@type": "Organization",
        "@id": SITE + "/#org",
        "name": NAME,
        "url": SITE + "/",
        "logo": SITE + "/apple-touch-icon.png",
        "email": EMAIL,
        "description": "Independent publisher of reward-based dog training guides and free dog tools for owners in the United States and Canada.",
        "founder": {"@type": "Person", "@id": SITE + "/about/#owner", "name": OWNER},
        "areaServed": [{"@type": "Country", "name": "United States"}, {"@type": "Country", "name": "Canada"}],
        "sameAs": [url for _, url, _ in SOCIAL],
    }


def person_schema():
    return {
        "@context": "https://schema.org",
        "@type": "Person",
        "@id": SITE + "/about/#owner",
        "name": OWNER,
        "url": SITE + "/about/",
        "description": "Founder and editor of PawsomePlan, an independent publisher of reward-based dog training guides built on veterinary and shelter sources. Not a veterinarian or certified trainer.",
        "knowsAbout": ["Reward-based dog training", "Puppy training", "Potty training", "Crate training", "Dog barking", "Reactive dogs"],
        "worksFor": {"@id": SITE + "/#org"},
    }


def crumbs_schema(items):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": page_url(u)} for i, (n, u) in enumerate(items)
        ],
    }


def crumbs_html(items):
    lis = "".join(
        (f'<li><a href="{u}">{esc(n)}</a></li>' if i < len(items) - 1 else f'<li aria-current="page">{esc(n)}</li>')
        for i, (n, u) in enumerate(items))
    return f'<nav class="crumbs wrap" aria-label="Breadcrumb"><ol>{lis}</ol></nav>'


# ---------------------------------------------------------------- shortcodes
FIG_SIZES = {}

# Real data of the YouTube videos used in the guides (title, channel, upload date with
# time zone, duration), read from the video page. Used for the VideoObject schema and
# the video sitemap. A video missing here is still shown, but without that markup.
VIDEOS = json.loads((SRC / "videos.json").read_text(encoding="utf-8")) if (SRC / "videos.json").exists() else {}


def iso_duration(sec):
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return "PT" + (f"{h}H" if h else "") + (f"{m}M" if m else "") + (f"{s}S" if s or not (h or m) else "")


def article_videos(body):
    out = []
    for vid in dict.fromkeys(re.findall(r"\{\{video:([\w-]+)\|", body)):
        v = VIDEOS.get(vid)
        if not v:
            print(f"warning: video {vid} has no entry in src/videos.json; the guide is built without VideoObject")
            continue
        if not all(v.get(k) for k in ("title", "channel", "channel_url", "uploaded", "description")) or not re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$", v["uploaded"]):
            raise SystemExit(f"src/videos.json: {vid} is incomplete (needs title, channel, channel_url, uploaded, description) or the date has no time zone")
        if not re.match(r"https://www\.youtube\.com/(@[\w.-]+|channel/[\w-]+)$", v["channel_url"]):
            raise SystemExit(f"src/videos.json: {vid} channel_url must be the YouTube channel URL (author_url from oEmbed)")
        out.append((vid, v))
    return out


def video_object(vid, v, page, n):
    o = {"@type": "VideoObject", "@id": f"{page_url(page)}#video{'' if n == 0 else n + 1}", "name": v["title"],
         "description": v["description"], "thumbnailUrl": [f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"],
         "uploadDate": v["uploaded"], "embedUrl": f"https://www.youtube-nocookie.com/embed/{vid}",
         "contentUrl": f"https://www.youtube.com/watch?v={vid}", "inLanguage": "en",
         "author": {"@type": "Organization", "name": v["channel"], "url": v["channel_url"]}}
    if v.get("seconds"):
        o["duration"] = iso_duration(v["seconds"])
    return o


VIDEO_SITEMAP = {}  # page path -> [(id, data)]


def render_shortcodes(text):
    def fig(m):
        name, alt, cap = [p.strip() for p in m.group(1).split("|")]
        w, h = FIG_SIZES.get(name, (800, 450))
        return (f'<figure><img src="/assets/img/{name}.svg" alt="{esc(alt)}" width="{w}" height="{h}" loading="lazy" decoding="async">'
                f'<figcaption>{cap}</figcaption></figure>')

    def vid(m):
        vid_id, title = [p.strip() for p in m.group(1).split("|")]
        return (f'<div class="video" data-yt="{esc(vid_id)}" data-title="{esc(title)}">'
                f'<button type="button" aria-label="Play video: {esc(title)}">'
                f'<img src="https://i.ytimg.com/vi/{esc(vid_id)}/hqdefault.jpg" alt="Video thumbnail: {esc(title)}" width="480" height="360" loading="lazy">'
                f'<span class="play">Play video</span></button></div>'
                f'<p class="note">Video from a third-party channel on YouTube. It loads from youtube-nocookie.com only after you press play.</p>')

    def aff(m):
        a = AFFILIATES[m.group(1).strip()]
        return (f'<aside class="affiliate" aria-label="Recommended course"><p class="disclose">Affiliate link: we may earn a commission if you buy, at no extra cost to you. '
                f'<a href="/affiliate-disclosure/">How this works</a>.</p><h3>{a["name"]}</h3><p>{a["pitch"]}</p>'
                f'<p><a class="btn" href="{a["url"]}" rel="sponsored nofollow noopener" target="_blank">{a["cta"]}</a></p></aside>')

    text = re.sub(r"\{\{figure:(.+?)\}\}", fig, text)
    text = re.sub(r"\{\{video:(.+?)\}\}", vid, text)
    text = re.sub(r"\{\{affiliate:(.+?)\}\}", aff, text)
    return text


def md_to_html(text):
    md = markdown.Markdown(extensions=["tables", "toc", "attr_list", "md_in_html", "sane_lists"],
                           extension_configs={"toc": {"permalink": False, "toc_depth": "2"}})
    body = md.convert(render_shortcodes(text))
    body = body.replace("<table>", '<div class="table-scroll"><table>').replace("</table>", "</table></div>")
    # external links open safely; internal links untouched
    def ext(m):
        tag = m.group(0)
        if 'href="http' in tag and SITE not in tag and "rel=" not in tag:
            tag = tag.replace("<a ", '<a rel="noopener" ', 1)
        return tag
    body = re.sub(r"<a [^>]+>", ext, body)
    return body, md.toc_tokens


def extract_faq(body_html):
    m = re.search(r'<h2 id="frequently-asked-questions">.*?</h2>(.*?)(?=<h2 |\Z)', body_html, re.S)
    if not m:
        return []
    items = re.findall(r"<h3[^>]*>(.*?)</h3>(.*?)(?=<h3|\Z)", m.group(1), re.S)
    faq = []
    for q, a in items:
        a_txt = re.sub(r"<[^>]+>", "", a).strip()
        faq.append({"@type": "Question", "name": html.unescape(re.sub(r"<[^>]+>", "", q)),
                    "acceptedAnswer": {"@type": "Answer", "text": html.unescape(a_txt)}})
    return faq


# ---------------------------------------------------------------- figures (original SVG graphics)
def svg_wrap(w, h, title, inner):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(title)}">'
            f'<title>{esc(title)}</title><rect width="{w}" height="{h}" fill="#ffffff"/>'
            f'<style>text{{font-family:Bricolage,Segoe UI,system-ui,sans-serif;fill:#1e2a33}} .q{{fill:#4a5a64;font-size:13px}} .h{{font-size:20px;font-weight:700}}</style>'
            f'{inner}</svg>')


def fig_dog_age():
    w, h, l, r, t, b = 820, 470, 70, 30, 70, 60
    per = {"Small": 4, "Medium": 5, "Large": 6, "Giant": 7}
    colors = {"Small": "#9fb8aa", "Medium": "#2e6b4e", "Large": "#1e2a33", "Giant": "#8a3b12"}
    xmax, ymax = 16, 120
    X = lambda v: l + (w - l - r) * v / xmax
    Y = lambda v: h - b - (h - t - b) * v / ymax
    def avma(y, p):
        return 15 * y if y <= 1 else (15 + 9 * (y - 1) if y <= 2 else 24 + p * (y - 2))
    g = ['<text x="70" y="34" class="h">Dog years to human years, by size</text>',
         '<text x="70" y="55" class="q">AVMA-style estimate by size, with the UC San Diego DNA formula as a dashed line</text>']
    for v in range(0, ymax + 1, 20):
        g.append(f'<line x1="{l}" x2="{w-r}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e3e9e5"/><text x="{l-10}" y="{Y(v)+4:.1f}" text-anchor="end" class="q">{v}</text>')
    for v in range(0, xmax + 1, 2):
        g.append(f'<text x="{X(v):.1f}" y="{h-b+22}" text-anchor="middle" class="q">{v}</text>')
    g.append(f'<text x="{(l+w-r)/2}" y="{h-12}" text-anchor="middle" class="q">Dog\'s age (years)</text>')
    g.append(f'<text x="18" y="{(t+h-b)/2}" transform="rotate(-90 18 {(t+h-b)/2})" text-anchor="middle" class="q">Human years</text>')
    for name, p in per.items():
        pts = " ".join(f"{X(i/4):.1f},{Y(avma(i/4, p)):.1f}" for i in range(0, xmax * 4 + 1))
        g.append(f'<polyline points="{pts}" fill="none" stroke="{colors[name]}" stroke-width="3"/>')
        g.append(f'<text x="{X(16)+4:.1f}" y="{Y(avma(16,p))+4:.1f}" class="q" text-anchor="end" dy="-8" style="fill:{colors[name]};font-weight:700">{name}</text>')
    pts = " ".join(f"{X(i/4):.1f},{Y(16*math.log(i/4)+31):.1f}" for i in range(1, xmax * 4 + 1))
    g.append(f'<polyline points="{pts}" fill="none" stroke="#2e6b4e" stroke-width="2" stroke-dasharray="6 6"/>')
    g.append(f'<text x="{X(5):.1f}" y="{Y(16*math.log(5)+31)-12:.1f}" class="q" style="fill:#2e6b4e">DNA formula</text>')
    return svg_wrap(w, h, "Line chart of dog age against human age for small, medium, large and giant dogs", "".join(g))


def fig_bladder():
    w, h = 820, 420
    data = [(2, 3), (3, 4), (4, 5), (5, 6), (6, 7)]
    g = ['<text x="60" y="34" class="h">How long a puppy can usually wait between potty breaks</text>',
         '<text x="60" y="55" class="q">Age in months plus one, as an upper limit while awake (AKC guidance). Many puppies need to go sooner.</text>']
    base, top, left, bw, gap = 360, 90, 90, 110, 30
    unit = (base - top) / 8
    for i in range(0, 9, 2):
        y = base - i * unit
        g.append(f'<line x1="{left-10}" x2="{w-40}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e3e9e5"/><text x="{left-18}" y="{y+4:.1f}" text-anchor="end" class="q">{i} h</text>')
    for k, (m, hrs) in enumerate(data):
        x = left + k * (bw + gap)
        y = base - hrs * unit
        g.append(f'<rect x="{x}" y="{y:.1f}" width="{bw}" height="{hrs*unit:.1f}" rx="6" fill="{"#2e6b4e" if k < 3 else "#9fb8aa"}"/>')
        g.append(f'<text x="{x+bw/2}" y="{y-10:.1f}" text-anchor="middle" style="font-weight:700">{hrs} hours</text>')
        g.append(f'<text x="{x+bw/2}" y="{base+24}" text-anchor="middle" class="q">{m} months</text>')
    return svg_wrap(w, h, "Bar chart: a 2-month-old puppy waits about 3 hours, rising to about 7 hours at 6 months", "".join(g))


def fig_potty_day():
    w, h = 820, 300
    events = [("6:30", "Wake up", 1), ("7:00", "Breakfast", 1), ("8:00", "After play", 1), ("10:00", "After nap", 1),
              ("12:30", "Lunch", 1), ("14:30", "After nap", 1), ("17:00", "Dinner", 1), ("19:00", "After play", 1),
              ("22:00", "Last trip", 1), ("2:00", "Night break", 0)]
    left, right, y = 60, w - 40, 160
    g = ['<text x="60" y="34" class="h">A sample day of potty breaks for a 3-month-old puppy</text>',
         '<text x="60" y="55" class="q">Take your puppy out after waking, eating, playing and napping, plus at least every 3 to 4 hours.</text>',
         f'<line x1="{left}" x2="{right}" y1="{y}" y2="{y}" stroke="#1e2a33" stroke-width="3" stroke-linecap="round"/>']
    n = len(events)
    for i, (t, label, day) in enumerate(events):
        x = left + (right - left) * i / (n - 1)
        up = i % 2 == 0
        g.append(f'<circle cx="{x:.1f}" cy="{y}" r="9" fill="{"#d6e85a" if day else "#1e2a33"}" stroke="#1e2a33" stroke-width="2"/>')
        ty = y - 30 if up else y + 40
        g.append(f'<text x="{x:.1f}" y="{ty}" text-anchor="middle" style="font-weight:700;font-size:15px">{t}</text>')
        g.append(f'<text x="{x:.1f}" y="{ty+18}" text-anchor="middle" class="q">{label}</text>')
    return svg_wrap(w, h, "Timeline of ten potty breaks across one day for a young puppy", "".join(g))


def fig_crate():
    w, h = 820, 430
    g = ['<text x="60" y="34" class="h">Choosing the right crate size</text>',
         '<text x="60" y="55" class="q">Your dog should be able to stand up, turn around and lie down stretched out.</text>',
         '<rect x="150" y="110" width="520" height="270" rx="10" fill="none" stroke="#1e2a33" stroke-width="4"/>']
    for i in range(1, 13):
        x = 150 + i * 40
        g.append(f'<line x1="{x}" x2="{x}" y1="110" y2="380" stroke="#c9d3cd" stroke-width="2"/>')
    # stylised dog, side view
    g.append('<g fill="#2e6b4e"><rect x="250" y="235" width="250" height="78" rx="38"/>'
             '<rect x="262" y="300" width="22" height="72" rx="10"/><rect x="300" y="300" width="22" height="72" rx="10"/>'
             '<rect x="430" y="300" width="22" height="72" rx="10"/><rect x="468" y="300" width="22" height="72" rx="10"/>'
             '<rect x="470" y="180" width="40" height="80" rx="18" transform="rotate(18 490 220)"/>'
             '<ellipse cx="520" cy="182" rx="46" ry="36"/><rect x="540" y="182" width="52" height="30" rx="14"/>'
             '<ellipse cx="500" cy="160" rx="14" ry="26" transform="rotate(-20 500 160)" fill="#1f4d37"/>'
             '<path d="M252 262 C 220 250, 205 220, 214 196" stroke="#2e6b4e" stroke-width="14" fill="none" stroke-linecap="round"/></g>')
    g.append('<line x1="150" x2="150" y1="146" y2="380" stroke="#8a3b12" stroke-width="0"/>')
    g.append('<path d="M700 146 L700 380" stroke="#8a3b12" stroke-width="2"/><path d="M692 146 L708 146 M692 380 L708 380" stroke="#8a3b12" stroke-width="2"/>')
    g.append('<text x="716" y="250" class="q" style="fill:#8a3b12;font-weight:700">Head height</text><text x="716" y="268" class="q" style="fill:#8a3b12">+ a few inches</text>')
    g.append('<path d="M205 398 L600 398" stroke="#8a3b12" stroke-width="2"/><path d="M205 390 L205 406 M600 390 L600 406" stroke="#8a3b12" stroke-width="2"/>')
    g.append('<text x="402" y="422" text-anchor="middle" class="q" style="fill:#8a3b12;font-weight:700">Nose to base of tail + a few inches</text>')
    return svg_wrap(w, h, "Diagram of a dog standing inside a crate with height and length measurements", "".join(g))


def fig_threshold():
    w, h = 820, 360
    g = ['<text x="60" y="34" class="h">Train at a distance where your dog can still think</text>',
         '<text x="60" y="55" class="q">The trigger (another dog, a person, a bike) sits on the left. Distance grows to the right.</text>']
    zones = [("Over threshold", "Barking, lunging, can't take food", "#f2d4c3", 60, 270),
             ("Edge", "Stiff, staring, slow to respond", "#eef4b9", 270, 480),
             ("Learning zone", "Notices the trigger, still eats and listens", "#cfe3d8", 480, 760)]
    for name, desc, col, x1, x2 in zones:
        g.append(f'<rect x="{x1}" y="100" width="{x2-x1}" height="170" fill="{col}"/>')
        g.append(f'<text x="{(x1+x2)/2}" y="170" text-anchor="middle" style="font-weight:700;font-size:18px">{name}</text>')
        g.append(f'<text x="{(x1+x2)/2}" y="196" text-anchor="middle" class="q">{desc}</text>')
    g.append('<circle cx="60" cy="185" r="22" fill="#8a3b12"/><text x="60" y="190" text-anchor="middle" style="fill:#fff;font-weight:700;font-size:12px">Trigger</text>')
    g.append('<path d="M80 300 L760 300" stroke="#1e2a33" stroke-width="2"/><path d="M748 292 L760 300 L748 308" fill="none" stroke="#1e2a33" stroke-width="2"/>')
    g.append('<text x="420" y="326" text-anchor="middle" class="q">More distance, calmer dog</text>')
    return svg_wrap(w, h, "Three zones of distance from a trigger: over threshold, edge and learning zone", "".join(g))


def fig_ladder():
    w, h = 820, 420
    steps = ["Yawns, licks lips", "Turns head away", "Turns body, walks off", "Freezes, stiff body", "Hard stare", "Growls", "Snaps", "Bites"]
    g = ['<text x="60" y="34" class="h">Most bites come after quieter warnings</text>',
         '<text x="60" y="55" class="q">A simplified escalation ladder. Dogs can skip steps, especially if earlier warnings were punished.</text>']
    n = len(steps)
    for i, s in enumerate(steps):
        x = 60 + i * 88
        y = 360 - (i + 1) * 34
        col = "#cfe3d8" if i < 3 else ("#eef4b9" if i < 6 else "#f2d4c3")
        g.append(f'<rect x="{x}" y="{y}" width="84" height="{360-y}" fill="{col}" stroke="#ffffff" stroke-width="2"/>')
        words = s.split(", ")
        for j, wd in enumerate(words):
            g.append(f'<text x="{x+42}" y="{y+22+j*16}" text-anchor="middle" style="font-size:12.5px;font-weight:{700 if j == 0 else 400}">{esc(wd)}</text>')
    g.append('<text x="60" y="390" class="q">Calm signals</text><text x="760" y="390" text-anchor="end" class="q">Last resort</text>')
    return svg_wrap(w, h, "Staircase diagram of dog warning signals from yawning up to biting", "".join(g))


def fig_biting_loop():
    w, h = 820, 300
    boxes = [("Puppy bites skin", "#f2d4c3"), ("Fun stops: go still, hands away", "#eef4b9"),
             ("Offer a toy or chew", "#cfe3d8"), ("Play with the toy, praise", "#cfe3d8")]
    g = ['<text x="60" y="34" class="h">The redirect loop for play biting</text>',
         '<text x="60" y="55" class="q">Repeat calmly, every time. If biting keeps escalating, your puppy may need a nap, not more play.</text>']
    bw, gap, y = 170, 22, 120
    for i, (t, col) in enumerate(boxes):
        x = 40 + i * (bw + gap)
        g.append(f'<rect x="{x}" y="{y}" width="{bw}" height="90" rx="12" fill="{col}" stroke="#1e2a33" stroke-width="2"/>')
        parts = t.split(": ")
        for j, p in enumerate(parts):
            g.append(f'<text x="{x+bw/2}" y="{y+42+j*20}" text-anchor="middle" style="font-weight:{700 if j==0 else 400};font-size:15px">{esc(p)}</text>')
        if i < len(boxes) - 1:
            ax = x + bw + 2
            g.append(f'<path d="M{ax} {y+45} L{ax+gap-4} {y+45}" stroke="#1e2a33" stroke-width="2"/><path d="M{ax+gap-10} {y+39} L{ax+gap-4} {y+45} L{ax+gap-10} {y+51}" fill="none" stroke="#1e2a33" stroke-width="2"/>')
    g.append('<path d="M710 215 C 700 270, 140 270, 125 215" fill="none" stroke="#2e6b4e" stroke-width="2" stroke-dasharray="5 5"/>')
    g.append('<text x="420" y="284" text-anchor="middle" class="q">Bites again? Repeat. Still wild? Calm time in the pen or crate.</text>')
    return svg_wrap(w, h, "Four-step loop: puppy bites, fun stops, offer a toy, praise play with the toy", "".join(g))


def fig_breed_share():
    w, h = 820, 330
    x0, x1, y = 60, 760, 110
    bx = x0 + (x1 - x0) * 0.09
    g = ['<text x="60" y="34" class="h">How much of a dog\'s behavior does breed explain?</text>',
         '<text x="60" y="55" class="q">Morrill et al., Science (2022): over 2,000 dog genomes and 18,000+ owner surveys.</text>',
         f'<rect x="{x0}" y="{y}" width="{bx-x0}" height="90" fill="#8a3b12"/>',
         f'<rect x="{bx}" y="{y}" width="{x1-bx}" height="90" fill="#cfe3d8"/>',
         f'<text x="{(x0+bx)/2}" y="{y+52}" text-anchor="middle" style="fill:#fff;font-weight:700;font-size:20px">~9%</text>',
         f'<text x="{(bx+x1)/2}" y="{y+52}" text-anchor="middle" style="font-weight:700;font-size:20px">~91%: everything else</text>',
         f'<text x="{x0}" y="{y+120}" style="font-weight:700;font-size:15px">Breed</text>',
         f'<text x="{bx+10}" y="{y+120}" style="font-size:15px">The individual dog\'s own genes, early socialization, health and pain,</text>',
         f'<text x="{bx+10}" y="{y+142}" style="font-size:15px">training, supervision and daily environment</text>',
         f'<text x="{x0}" y="{h-20}" class="q">Share of variation in behavior between individual dogs. Breed predicted even less for how easily a dog is provoked.</text>']
    return svg_wrap(w, h, "Bar showing breed explains about 9 percent of behavior differences between dogs", "".join(g))


def fig_potty_timeline():
    w, h = 820, 400
    stages = [("8–10 weeks", "Frequent accidents", "Out every 1–2 hours", "#f2d4c3"),
              ("3 months", "Fewer accidents", "Stretch the gaps slowly", "#f2d4c3"),
              ("4–5 months", "Starts asking to go out", "Reward the door signal", "#eef4b9"),
              ("6 months", "Reliable most of the time", "Keep supervising", "#cfe3d8"),
              ("6–12 months", "Rare slip-ups", "New places = mini restart", "#cfe3d8")]
    g = ['<text x="60" y="34" class="h">A realistic potty training timeline</text>',
         '<text x="60" y="55" class="q">When training starts early and stays consistent (AKC). Small breeds often take longer.</text>',
         '<path d="M60 130 L760 130" stroke="#1e2a33" stroke-width="3"/><path d="M748 122 L760 130 L748 138" fill="none" stroke="#1e2a33" stroke-width="3"/>']
    bw = 136
    for i, (age, state, focus, col) in enumerate(stages):
        x = 60 + i * (bw + 5)
        cx = x + bw / 2
        g.append(f'<circle cx="{cx}" cy="130" r="9" fill="#8a3b12"/>')
        g.append(f'<text x="{cx}" y="108" text-anchor="middle" style="font-weight:700;font-size:15px">{age}</text>')
        g.append(f'<rect x="{x}" y="160" width="{bw}" height="170" rx="10" fill="{col}"/>')
        g.append(f'<text x="{cx}" y="188" text-anchor="middle" class="q">Expect</text>')
        for j, wd in enumerate(_wrap(state, 18)):
            g.append(f'<text x="{cx}" y="{210+j*18}" text-anchor="middle" style="font-weight:700;font-size:13.5px">{esc(wd)}</text>')
        g.append(f'<text x="{cx}" y="262" text-anchor="middle" class="q">Your focus</text>')
        for j, wd in enumerate(_wrap(focus, 18)):
            g.append(f'<text x="{cx}" y="{284+j*18}" text-anchor="middle" style="font-size:13.5px">{esc(wd)}</text>')
    g.append('<text x="60" y="372" class="q">Setbacks during moves or routine changes are normal: go back one step and keep rewarding outdoor potties.</text>')
    return svg_wrap(w, h, "Timeline of puppy potty training from 8 weeks to 12 months, with what to expect and what to focus on", "".join(g))


def _wrap(s, n):
    words, lines, cur = s.split(), [], ""
    for wd in words:
        if cur and len(cur) + 1 + len(wd) > n:
            lines.append(cur)
            cur = wd
        else:
            cur = f"{cur} {wd}".strip()
    return lines + [cur]


def fig_bark_plan():
    w, h = 820, 330
    steps = [("1", "Keep a diary", "When, where, what set it off"),
             ("2", "Name the type", "Alert, fear, demand, boredom"),
             ("3", "Stop the payoff", "Block views, don't answer barks"),
             ("4", "Teach an alternative", "Come to me, go to mat, quiet"),
             ("5", "Meet the need", "Exercise, chews, puzzles")]
    g = ['<text x="60" y="34" class="h">Five steps to less barking</text>',
         '<text x="60" y="55" class="q">Work through them in order. Most dogs have one or two main types of barking.</text>']
    bw, gap, y = 132, 15, 100
    for i, (n, t, d) in enumerate(steps):
        x = 50 + i * (bw + gap)
        col = ["#f2d4c3", "#eef4b9", "#eef4b9", "#cfe3d8", "#cfe3d8"][i]
        g.append(f'<rect x="{x}" y="{y}" width="{bw}" height="170" rx="12" fill="{col}" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<circle cx="{x+bw/2}" cy="{y+34}" r="18" fill="#1e2a33"/><text x="{x+bw/2}" y="{y+40}" text-anchor="middle" style="fill:#fff;font-weight:700;font-size:16px">{n}</text>')
        for j, wd in enumerate(_wrap(t, 14)):
            g.append(f'<text x="{x+bw/2}" y="{y+80+j*19}" text-anchor="middle" style="font-weight:700;font-size:15px">{esc(wd)}</text>')
        for j, wd in enumerate(_wrap(d, 17)):
            g.append(f'<text x="{x+bw/2}" y="{y+122+j*17}" text-anchor="middle" style="font-size:13px">{esc(wd)}</text>')
        if i < len(steps) - 1:
            ax = x + bw + 1
            g.append(f'<path d="M{ax+gap-8} {y+79} L{ax+gap-2} {y+85} L{ax+gap-8} {y+91}" fill="none" stroke="#1e2a33" stroke-width="2"/>')
    g.append('<text x="60" y="305" class="q">Barking when left alone with pacing, drooling or destruction needs a separation plan and a vet visit.</text>')
    return svg_wrap(w, h, "Five-step plan to reduce barking: diary, type, stop the payoff, teach an alternative, meet the need", "".join(g))


def fig_who_to_call():
    w, h = 820, 430
    cols = [("Train at home", "", "#cfe3d8", ["Leash pulling", "Jumping up", "Puppy mouthing", "House training", "Basic cues"]),
            ("Certified trainer", "CPDT-KA", "#cfe3d8", ["Manners classes", "Puppy classes", "Leash skills", "Stuck on basics"]),
            ("Behavior consultant", "CDBC, CBCC-KA", "#eef4b9", ["Mild fears", "Low-level reactivity", "Low-level aggression"]),
            ("Vet behaviorist", "DACVB or CAAB", "#f2d4c3", ["Aggression, bites", "Separation anxiety", "Phobias", "Compulsive behavior", "Sudden change"])]
    g = ['<text x="60" y="34" class="h">Who to call for which behavior problem</text>',
         '<text x="60" y="55" class="q">Based on ASPCA, Purdue Canine Welfare Science and VCA guidance. Only veterinarians can prescribe medication.</text>']
    bw, gap, y = 172, 14, 80
    for i, (name, cred, col, items) in enumerate(cols):
        x = 50 + i * (bw + gap)
        g.append(f'<rect x="{x}" y="{y}" width="{bw}" height="250" rx="12" fill="{col}" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<text x="{x+bw/2}" y="{y+30}" text-anchor="middle" style="font-weight:700;font-size:16px">{esc(name)}</text>')
        if cred:
            g.append(f'<text x="{x+bw/2}" y="{y+50}" text-anchor="middle" class="q" style="fill:#8a3b12;font-weight:700">{esc(cred)}</text>')
        for j, it in enumerate(items):
            g.append(f'<text x="{x+bw/2}" y="{y+88+j*26}" text-anchor="middle" style="font-size:14px">{esc(it)}</text>')
    g.append('<path d="M60 352 L760 352" stroke="#1e2a33" stroke-width="2"/><path d="M748 344 L760 352 L748 360" fill="none" stroke="#1e2a33" stroke-width="2"/>')
    g.append('<text x="60" y="376" class="q">Skills and manners</text><text x="760" y="376" text-anchor="end" class="q">Fear, anxiety, aggression, safety risk</text>')
    g.append('<rect x="50" y="390" width="730" height="30" rx="8" fill="#1e2a33"/>')
    g.append('<text x="415" y="410" text-anchor="middle" style="fill:#fff;font-weight:700;font-size:14px">Any sudden change in behavior? Start with a vet visit to rule out pain or illness.</text>')
    return svg_wrap(w, h, "Four columns matching dog behavior problems to who can help, from training at home to a veterinary behaviorist", "".join(g))


def fig_body_signals():
    w, h = 820, 490
    cols = [("Relaxed", "#cfe3d8"), ("Alert, aroused", "#eef4b9"), ("Stressed, afraid", "#f2d4c3"), ("Warning: give space", "#8a3b12")]
    rows = [("Ears", ["Natural or slightly back", "Pricked forward", "Pinned back", "Forward or back, tense"]),
            ("Eyes", ["Soft, may squint", "Wide and focused", "Whale eye, looks away", "Hard, fixed stare"]),
            ("Mouth", ["Open, loose pant", "Closed or panting", "Lip licks, yawns", "Wrinkled muzzle, teeth"]),
            ("Tail", ["Neutral, wide wag", "Above the spine", "Low or tucked", "High and stiff, or low"]),
            ("Body", ["Loose and wiggly", "Weight forward", "Lowered, weight back", "Stiff, still, leaning in"])]
    g = ['<text x="40" y="34" class="h">Reading your dog from ears to tail</text>',
         '<text x="40" y="55" class="q">Typical signs in each state, based on ASPCA, AKC and PetMD guides. Always read the whole dog and the situation.</text>']
    lx, cw, top, rh = 36, 170, 78, 66
    for i, (name, col) in enumerate(cols):
        x = lx + 90 + i * cw
        g.append(f'<rect x="{x}" y="{top}" width="{cw-6}" height="34" rx="8" fill="{col}"/>')
        tc = "#ffffff" if col == "#8a3b12" else "#1e2a33"
        g.append(f'<text x="{x+(cw-6)/2}" y="{top+22}" text-anchor="middle" style="font-weight:700;font-size:14.5px;fill:{tc}">{esc(name)}</text>')
    for r, (part, cells) in enumerate(rows):
        y = top + 44 + r * rh
        g.append(f'<text x="{lx}" y="{y+36}" style="font-weight:700;font-size:15px">{esc(part)}</text>')
        for i, c in enumerate(cells):
            x = lx + 90 + i * cw
            g.append(f'<rect x="{x}" y="{y}" width="{cw-6}" height="{rh-8}" rx="8" fill="#ffffff" stroke="{cols[i][1]}" stroke-width="2.5"/>')
            g.append(f'<text x="{x+(cw-6)/2}" y="{y+34}" text-anchor="middle" style="font-size:13.5px">{esc(c)}</text>')
    g.append(f'<text x="{lx}" y="{h-14}" class="q">Breed matters: curled or low-carried tails and naturally upright ears change what &#8220;neutral&#8221; looks like.</text>')
    return svg_wrap(w, h, "Grid of dog body language for ears, eyes, mouth, tail and body in relaxed, alert, stressed and warning states", "".join(g))


def fig_alone_ladder():
    w, h = 820, 420
    steps = [("1–2 sec", "Inside door"), ("5–10 sec", "Stuffed toy first"), ("A few min", "Exit door"),
             ("40 min", "Most panic starts before this"), ("+5 min", "Small steps"), ("+15 min", "Bigger steps"),
             ("90 min", "Usually copes 4–8 h"), ("4 hours", "First long test")]
    g = ['<text x="60" y="34" class="h">Building alone time, one small step at a time</text>',
         '<text x="60" y="55" class="q">Graduated departures as suggested by the ASPCA. If your dog shows stress, go back a step.</text>']
    for i, (t, d) in enumerate(steps):
        x = 60 + i * 88
        y = 365 - (i + 2) * 28
        col = "#cfe3d8" if i < 3 else ("#eef4b9" if i < 6 else "#f2d4c3")
        g.append(f'<rect x="{x}" y="{y}" width="84" height="{365-y}" fill="{col}" stroke="#ffffff" stroke-width="2"/>')
        g.append(f'<text x="{x+42}" y="{y+22}" text-anchor="middle" style="font-size:14px;font-weight:700">{esc(t)}</text>')
        for j, wd in enumerate(_wrap(d, 11)):
            g.append(f'<text x="{x+42}" y="{y+42+j*15}" text-anchor="middle" style="font-size:11.5px">{esc(wd)}</text>')
    g.append('<text x="60" y="390" class="q">Seconds, in the house</text><text x="760" y="390" text-anchor="end" class="q">Hours, out of the house</text>')
    g.append('<text x="60" y="412" class="q" style="fill:#8a3b12">Wait a few minutes between practice absences so your dog is fully relaxed each time.</text>')
    return svg_wrap(w, h, "Staircase of practice absences from 1 to 2 seconds up to 90 minutes and a first four-hour test", "".join(g))


def fig_crate_check():
    w, h = 820, 430
    cols = [("Settles", "#cfe3d8", ["Lies down within minutes", "Works on a food toy", "Naps or rests"], "Crate can stay in the plan"),
            ("Fusses after settling", "#eef4b9", ["Quiet at first", "Barks or whines later", "Wants out to pee"], "Check boredom, hunger, potty"),
            ("Panics", "#f2d4c3", ["Heavy panting, drooling", "Bites or claws the door", "Nonstop howling, won't eat"], "Stop crating: gated room or pen")]
    g = ['<text x="60" y="34" class="h">Film your dog in the crate: what are you seeing?</text>',
         '<text x="60" y="55" class="q">Record the first 30 to 40 minutes alone. Based on ASPCA, AKC and AAHA guidance.</text>']
    bw, gap, y = 226, 20, 80
    for i, (name, col, items, act) in enumerate(cols):
        x = 60 + i * (bw + gap)
        g.append(f'<rect x="{x}" y="{y}" width="{bw}" height="230" rx="12" fill="{col}" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<text x="{x+bw/2}" y="{y+34}" text-anchor="middle" style="font-weight:700;font-size:18px">{esc(name)}</text>')
        for j, it in enumerate(items):
            g.append(f'<text x="{x+bw/2}" y="{y+82+j*30}" text-anchor="middle" style="font-size:14px">{esc(it)}</text>')
        fill = "#8a3b12" if i == 2 else "#1e2a33"
        g.append(f'<rect x="{x}" y="{y+250}" width="{bw}" height="44" rx="10" fill="{fill}"/>')
        g.append(f'<text x="{x+bw/2}" y="{y+278}" text-anchor="middle" style="fill:#fff;font-weight:700;font-size:13.5px">{esc(act)}</text>')
    g.append('<text x="60" y="414" class="q" style="fill:#8a3b12">Crying that starts within minutes of going in points to stress, not boredom (AKC).</text>')
    return svg_wrap(w, h, "Three columns: dog settles, dog fusses after settling, dog panics in the crate, with what to do for each", "".join(g))


def fig_night_cry_check():
    w, h = 820, 450
    g = ['<text x="60" y="34" class="h">Your puppy is crying in the crate at night. Now what?</text>',
         '<text x="60" y="55" class="q">Timing is the best clue. Based on PetMD (Dr. Wailani Sung, DACVB) and Humane World for Animals.</text>',
         '<rect x="260" y="78" width="300" height="56" rx="12" fill="#1e2a33"/>',
         '<text x="410" y="103" text-anchor="middle" style="fill:#fff;font-weight:700;font-size:16px">When was the last potty trip?</text>',
         '<text x="410" y="123" text-anchor="middle" style="fill:#fff;font-size:13px">Limit: about age in months + 1 hours</text>',
         '<path d="M330 134 L200 172 M490 134 L620 172" stroke="#1e2a33" stroke-width="2"/>']
    cols = [(60, "#eef4b9", "Just went to bed or just went out", ["Wait about 2 minutes", "Reassure with your voice", "Repeat 2 or 3 times", "Getting worse? Go comfort"]),
            (430, "#cfe3d8", "Asleep for a few hours", ["Assume a potty need", "Leash, low lights, no play", "Wait at the potty spot", "Praise, straight back to bed"])]
    for x, col, head, items in cols:
        g.append(f'<rect x="{x}" y="176" width="330" height="200" rx="12" fill="{col}" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<text x="{x+165}" y="208" text-anchor="middle" style="font-weight:700;font-size:16px">{esc(head)}</text>')
        for j, it in enumerate(items):
            g.append(f'<text x="{x+165}" y="{248+j*32}" text-anchor="middle" style="font-size:14.5px">{esc(it)}</text>')
    g.append('<rect x="60" y="392" width="700" height="40" rx="10" fill="#f2d4c3"/>')
    g.append('<text x="410" y="417" text-anchor="middle" style="font-size:14px;fill:#8a3b12;font-weight:700">Never punish crying, and don\'t leave a young puppy to cry for hours.</text>')
    return svg_wrap(w, h, "Decision chart for a puppy crying in the crate at night, by time since the last potty trip", "".join(g))


def fig_rescue_weeks():
    w, h = 820, 360
    stages = [("Day 1", "Arrive when you can be home a few days", "#cfe3d8"),
              ("Week 1", "Vet check; potty trips about every 2 hours", "#cfe3d8"),
              ("Weeks 1–2", "Mix in the new food gradually", "#eef4b9"),
              ("Weeks 1–6", "Build one steady daily routine", "#eef4b9"),
              ("First 30 days", "Most \"nuisance\" returns happen here: go slow", "#f2d4c3"),
              ("Months", "Fearful dogs may need weeks or months", "#f2d4c3")]
    g = ['<text x="60" y="34" class="h">A rescue dog\'s first weeks at home</text>',
         '<text x="60" y="55" class="q">Based on Humane World for Animals, Ontario SPCA, AKC and PetMD guidance.</text>',
         '<path d="M60 120 L760 120" stroke="#1e2a33" stroke-width="3"/><path d="M748 112 L760 120 L748 128" fill="none" stroke="#1e2a33" stroke-width="3"/>']
    bw = 112
    for i, (when, what, col) in enumerate(stages):
        x = 60 + i * (bw + 5)
        cx = x + bw / 2
        g.append(f'<circle cx="{cx}" cy="120" r="9" fill="#8a3b12"/>')
        g.append(f'<text x="{cx}" y="98" text-anchor="middle" style="font-weight:700;font-size:14px">{esc(when)}</text>')
        g.append(f'<rect x="{x}" y="150" width="{bw}" height="130" rx="10" fill="{col}"/>')
        for j, wd in enumerate(_wrap(what, 13)):
            g.append(f'<text x="{cx}" y="{185+j*20}" text-anchor="middle" style="font-size:13.5px">{esc(wd)}</text>')
    g.append('<text x="60" y="312" class="q">Assume your dog is not house-trained, keep the world small and reward what you like.</text>')
    g.append('<text x="60" y="338" class="q" style="fill:#8a3b12">66% of "nuisance" returns happen in the first 30 days (Human Animal Support Services).</text>')
    return svg_wrap(w, h, "Timeline of a rescue dog's first weeks: day 1, week 1 vet check, food switch over 1 to 2 weeks, routine over 6 weeks, first 30 days and the months after", "".join(g))


def fig_muzzle_steps():
    w, h = 820, 400
    steps = [("1", "Sniff the muzzle, get a treat", "#cfe3d8"),
             ("2", "Nose in to eat a treat inside", "#cfe3d8"),
             ("3", "Nose stays in longer for a lickable treat", "#eef4b9"),
             ("4", "Clip the strap, treat, unclip", "#eef4b9"),
             ("5", "Wear it a little longer, add easy cues", "#f2d4c3"),
             ("6", "Practice in new places before you need it", "#f2d4c3")]
    g = ['<text x="60" y="34" class="h">Basket muzzle training, one small step at a time</text>',
         '<text x="60" y="55" class="q">Based on Cornell Riney Canine Health Center, BC SPCA, AKC and VCA guidance.</text>']
    bw, gap, base = 112, 5, 300
    for i, (n, what, col) in enumerate(steps):
        x = 60 + i * (bw + gap)
        bh = 90 + i * 22
        y = base - bh
        g.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="10" fill="{col}"/>')
        g.append(f'<circle cx="{x+bw/2}" cy="{y}" r="15" fill="#8a3b12"/>')
        g.append(f'<text x="{x+bw/2}" y="{y+5}" text-anchor="middle" style="fill:#fff;font-weight:700;font-size:15px">{n}</text>')
        for j, wd in enumerate(_wrap(what, 13)):
            g.append(f'<text x="{x+bw/2}" y="{y+40+j*19}" text-anchor="middle" style="font-size:13.5px">{esc(wd)}</text>')
    g.append(f'<path d="M60 {base} L760 {base}" stroke="#1e2a33" stroke-width="3"/>')
    g.append('<text x="60" y="330" class="q">Sessions of 1 to 2 minutes (Cornell) or about three minutes (BC SPCA).</text>')
    g.append('<text x="60" y="354" class="q">Move to the next step only when your dog looks happy at the current one.</text>')
    g.append('<text x="60" y="380" class="q" style="fill:#8a3b12">Choose a basket muzzle: your dog can still pant and drink in it.</text>')
    return svg_wrap(w, h, "Six steps of basket muzzle training, from sniffing the muzzle for a treat to wearing it in new places", "".join(g))


def fig_course_completion():
    w, h = 820, 320
    rows = [("Free online course", 0, 32, "#f2d4c3"),
            ("Free in-person course", 29, 51, "#eef4b9"),
            ("Paid in-person classes", 44, 58, "#cfe3d8")]
    g = ['<text x="60" y="34" class="h">Who finished the dog training course?</text>',
         '<text x="60" y="55" class="q">Share of starters who completed it, in a small Dogs Trust pilot (Harris et al., Animals, 2019).</text>']
    x0, full = 250, 420
    for i, (name, done, start, col) in enumerate(rows):
        y = 85 + i * 62
        bw = full * done / start
        g.append(f'<text x="60" y="{y+27}" style="font-weight:700;font-size:15px">{esc(name)}</text>')
        g.append(f'<rect x="{x0}" y="{y}" width="{full}" height="42" rx="8" fill="#ffffff" stroke="#1e2a33" stroke-width="1"/>')
        if done:
            g.append(f'<rect x="{x0}" y="{y}" width="{bw:.0f}" height="42" rx="8" fill="{col}" stroke="#1e2a33" stroke-width="1"/>')
        g.append(f'<text x="{x0+full+14}" y="{y+19}" style="font-weight:700;font-size:16px;fill:#8a3b12">{round(100*done/start)}%</text>')
        g.append(f'<text x="{x0+full+14}" y="{y+37}" class="q">{done} of {start}</text>')
    g.append('<text x="60" y="292" class="q">The groups differed in size and format, so treat this as a hint, not proof.</text>')
    return svg_wrap(w, h, "Bar chart of dog course completion: free online 0 of 32, free in-person 29 of 51, paid in-person 44 of 58", "".join(g))


def fig_fear_session():
    w, h = 820, 430
    steps = [("1", "Find the calm distance", "Your dog notices the trigger but still eats"),
             ("2", "Trigger appears", "For example, a stranger about 20 ft (6 m) away"),
             ("3", "Treats start", "Steak, chicken or cheese, one after another"),
             ("4", "Trigger leaves", "Treats stop. End while your dog is relaxed")]
    g = ['<text x="60" y="34" class="h">One round of fear training</text>',
         '<text x="60" y="55" class="q">Desensitization and counterconditioning. Based on Purdue Canine Welfare Science, VCA and BC SPCA guidance.</text>']
    bw, gap, y = 160, 20, 85
    for i, (n, t, d) in enumerate(steps):
        x = 60 + i * (bw + gap)
        col = ["#cfe3d8", "#eef4b9", "#eef4b9", "#cfe3d8"][i]
        g.append(f'<rect x="{x}" y="{y}" width="{bw}" height="190" rx="12" fill="{col}" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<circle cx="{x+bw/2}" cy="{y+34}" r="18" fill="#1e2a33"/><text x="{x+bw/2}" y="{y+40}" text-anchor="middle" style="fill:#fff;font-weight:700;font-size:16px">{n}</text>')
        for j, wd in enumerate(_wrap(t, 15)):
            g.append(f'<text x="{x+bw/2}" y="{y+82+j*19}" text-anchor="middle" style="font-weight:700;font-size:15px">{esc(wd)}</text>')
        for j, wd in enumerate(_wrap(d, 19)):
            g.append(f'<text x="{x+bw/2}" y="{y+128+j*17}" text-anchor="middle" style="font-size:13px">{esc(wd)}</text>')
        if i < len(steps) - 1:
            ax = x + bw
            g.append(f'<path d="M{ax+6} {y+95} L{ax+14} {y+95} M{ax+10} {y+89} L{ax+15} {y+95} L{ax+10} {y+101}" fill="none" stroke="#1e2a33" stroke-width="2"/>')
    g.append('<rect x="60" y="300" width="700" height="78" rx="12" fill="#f2d4c3"/>')
    g.append('<text x="410" y="328" text-anchor="middle" style="font-weight:700;font-size:15px;fill:#8a3b12">Too close? Your dog looks fearful, barks or won\'t take the treat.</text>')
    g.append('<text x="410" y="356" text-anchor="middle" style="font-size:14px">Back up to the last easy distance and try again next session.</text>')
    g.append('<text x="60" y="408" class="q">Move closer only after several relaxed sessions. Never force your dog toward what it fears.</text>')
    return svg_wrap(w, h, "Four-step fear training round: find the calm distance, trigger appears, treats start, trigger leaves, with signs the trigger is too close", "".join(g))


def fig_adult_food_age():
    w, h = 820, 400
    rows = [("Small", "under 25 lb (11 kg)", 8, 12, "#cfe3d8"),
            ("Medium", "25–50 lb (11–23 kg)", 12, 14, "#eef4b9"),
            ("Large", "over 50 lb (23 kg)", 12, 18, "#f2d4c3"),
            ("Giant", "Great Dane, Mastiff", 18, 24, "#f2d4c3")]
    x0, x1 = 250, 770
    X = lambda m: x0 + (x1 - x0) * m / 24
    g = ['<text x="60" y="34" class="h">When puppies usually switch to adult food</text>',
         '<text x="60" y="55" class="q">Typical window by expected adult size. Based on VCA, PetMD and AKC guidance.</text>']
    for m in range(0, 25, 6):
        g.append(f'<line x1="{X(m):.1f}" x2="{X(m):.1f}" y1="80" y2="320" stroke="#e3e9e5"/>'
                 f'<text x="{X(m):.1f}" y="342" text-anchor="middle" class="q">{m} mo</text>')
    for i, (name, wt, a, b, col) in enumerate(rows):
        y = 92 + i * 58
        g.append(f'<text x="60" y="{y+18}" style="font-weight:700;font-size:16px">{esc(name)}</text>')
        g.append(f'<text x="60" y="{y+37}" class="q">{esc(wt)}</text>')
        g.append(f'<rect x="{X(0):.1f}" y="{y+4}" width="{X(a)-X(0):.1f}" height="34" rx="6" fill="#f4f6f5"/>')
        g.append(f'<rect x="{X(a):.1f}" y="{y+4}" width="{X(b)-X(a):.1f}" height="34" rx="6" fill="{col}" stroke="#1e2a33" stroke-width="1.5"/>')
        if X(b) - X(a) < 90:
            g.append(f'<text x="{X(b)+8:.1f}" y="{y+26}" style="font-weight:700;font-size:14px;fill:#8a3b12">{a}–{b} mo</text>')
        else:
            g.append(f'<text x="{(X(a)+X(b))/2:.1f}" y="{y+26}" text-anchor="middle" style="font-weight:700;font-size:14px;fill:#8a3b12">{a}–{b} mo</text>')
    g.append(f'<text x="{X(1):.1f}" y="{92+20}" class="q">Puppy food</text>')
    g.append('<text x="60" y="378" class="q">Rule of thumb: switch at about 80% of expected adult size, and ask your vet about your own puppy.</text>')
    return svg_wrap(w, h, "Bar chart of the usual age to switch to adult food: small dogs 8 to 12 months, medium 12 to 14, large 12 to 18, giant 18 to 24 months", "".join(g))


def fig_jump_greeting():
    w, h = 820, 360
    g = ['<text x="60" y="34" class="h">What your dog learns at every greeting</text>',
         '<text x="60" y="55" class="q">Jumping is kept alive by attention. Move all of the attention to four paws on the floor.</text>']
    g.append('<rect x="40" y="140" width="180" height="90" rx="12" fill="#eef4b9" stroke="#1e2a33" stroke-width="2"/>')
    g.append('<text x="130" y="180" text-anchor="middle" style="font-weight:700;font-size:15px">Someone walks in</text>')
    g.append('<text x="130" y="202" text-anchor="middle" style="font-size:14px">Your dog is excited</text>')
    rows = [(80, "#f2d4c3", "Dog jumps up", "No look, no touch, no words", "Turn away or step out", "Jumping earns nothing"),
            (220, "#cfe3d8", "Four paws on the floor", "Calm praise, petting, a treat", "Delivered low, at nose level", "Standing or sitting pays")]
    for y, col, a, b, c, d in rows:
        g.append(f'<path d="M222 185 C 260 185, 260 {y+45}, 296 {y+45}" fill="none" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<path d="M290 {y+39} L296 {y+45} L290 {y+51}" fill="none" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<rect x="300" y="{y}" width="220" height="90" rx="12" fill="{col}" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<text x="410" y="{y+40}" text-anchor="middle" style="font-weight:700;font-size:15px">{esc(a)}</text>')
        g.append(f'<text x="410" y="{y+62}" text-anchor="middle" style="font-size:14px">{esc(b)}</text>')
        g.append(f'<path d="M522 {y+45} L566 {y+45}" stroke="#1e2a33" stroke-width="2"/><path d="M560 {y+39} L566 {y+45} L560 {y+51}" fill="none" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<rect x="570" y="{y}" width="210" height="90" rx="12" fill="#ffffff" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<text x="675" y="{y+40}" text-anchor="middle" style="font-weight:700;font-size:15px;fill:{"#8a3b12" if y == 80 else "#2e6b4e"}">{esc(d)}</text>')
        g.append(f'<text x="675" y="{y+62}" text-anchor="middle" style="font-size:14px">{esc(c)}</text>')
    g.append('<text x="60" y="345" class="q">Based on AKC, Humane World for Animals, Ontario SPCA and Toronto Humane Society advice.</text>')
    return svg_wrap(w, h, "Two paths at a greeting: when the dog jumps it gets no attention; when all four paws stay on the floor it gets calm praise and a treat", "".join(g))


def fig_leash_timeline():
    w, h = 820, 400
    steps = [("About 8 weeks", "Harness and leash", "on, indoors", "#cfe3d8"),
             ("8 to 12 weeks", "5-minute games in", "the house and yard", "#cfe3d8"),
             ("First vaccines", "Puppy class, if", "your vet agrees", "#eef4b9"),
             ("Vet's go-ahead", "Short walks on", "quiet streets", "#eef4b9"),
             ("Next months", "Loose-leash walks", "in busier places", "#f2d4c3")]
    g = ['<text x="40" y="34" class="h">When to start leash training a puppy</text>',
         '<text x="40" y="55" class="q">Practice starts at home long before the first real walk.</text>']
    x0, step = 40, 152
    g.append(f'<line x1="{x0+66}" x2="{x0+66+step*4}" y1="130" y2="130" stroke="#1e2a33" stroke-width="3"/>')
    for i, (age, a, b, col) in enumerate(steps):
        x = x0 + i * step
        cx = x + 66
        g.append(f'<circle cx="{cx}" cy="130" r="14" fill="{col}" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<text x="{cx}" y="135" text-anchor="middle" style="font-weight:700;font-size:13px">{i+1}</text>')
        g.append(f'<text x="{cx}" y="100" text-anchor="middle" style="font-weight:700;font-size:14px;fill:#8a3b12">{esc(age)}</text>')
        g.append(f'<rect x="{x}" y="165" width="134" height="110" rx="12" fill="{col}" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<text x="{cx}" y="212" text-anchor="middle" style="font-size:13px">{esc(a)}</text>')
        g.append(f'<text x="{cx}" y="232" text-anchor="middle" style="font-size:13px">{esc(b)}</text>')
    g.append('<rect x="40" y="300" width="740" height="44" rx="10" fill="#ffffff" stroke="#1e2a33" stroke-width="1.5"/>')
    g.append('<text x="410" y="327" text-anchor="middle" style="font-size:14px">Keep sessions to about 5 minutes and no more than 15 minutes a day of training.</text>')
    g.append('<text x="40" y="380" class="q">Based on AKC, PetMD, AVSAB (via AVMA and Purdue) and VCA guidance. Ask your vet before walks in public places.</text>')
    return svg_wrap(w, h, "Timeline of puppy leash training: harness and leash indoors at about 8 weeks, short games from 8 to 12 weeks, puppy class after the first vaccines, short walks once the vet agrees, then loose-leash walking over the next months", "".join(g))


def fig_behavior_mod_plan():
    w, h = 820, 440
    steps = [("1", "Vet exam", "Rule out pain or illness first"),
             ("2", "Safety and management", "Avoid triggers while you train"),
             ("3", "Short sessions", "5 minutes or less, below the stress threshold"),
             ("4", "Medication if needed", "Only with behavior work, prescribed by a vet"),
             ("5", "Reassess", "Adjust the plan to your dog's response")]
    g = ['<text x="50" y="34" class="h">The five parts of a behavior modification plan</text>',
         '<text x="50" y="55" class="q">Based on Penn Vet, AAHA behavior management guidelines and the MSD Veterinary Manual.</text>']
    bw, gap, y = 132, 14, 85
    for i, (n, t, d) in enumerate(steps):
        x = 50 + i * (bw + gap)
        col = ["#cfe3d8", "#eef4b9", "#eef4b9", "#f2d4c3", "#cfe3d8"][i]
        g.append(f'<rect x="{x}" y="{y}" width="{bw}" height="200" rx="12" fill="{col}" stroke="#1e2a33" stroke-width="2"/>')
        g.append(f'<circle cx="{x+bw/2}" cy="{y+34}" r="18" fill="#1e2a33"/><text x="{x+bw/2}" y="{y+40}" text-anchor="middle" style="fill:#fff;font-weight:700;font-size:16px">{n}</text>')
        for j, wd in enumerate(_wrap(t, 13)):
            g.append(f'<text x="{x+bw/2}" y="{y+82+j*19}" text-anchor="middle" style="font-weight:700;font-size:15px">{esc(wd)}</text>')
        for j, wd in enumerate(_wrap(d, 16)):
            g.append(f'<text x="{x+bw/2}" y="{y+130+j*17}" text-anchor="middle" style="font-size:13px">{esc(wd)}</text>')
        if i < len(steps) - 1:
            ax = x + bw
            g.append(f'<path d="M{ax+2} {y+100} L{ax+12} {y+100} M{ax+7} {y+94} L{ax+12} {y+100} L{ax+7} {y+106}" fill="none" stroke="#1e2a33" stroke-width="2"/>')
    x3 = 50 + 2 * (bw + gap) + bw / 2
    x5 = 50 + 4 * (bw + gap) + bw / 2
    g.append(f'<path d="M{x5} {y+204} L{x5} {y+236} L{x3} {y+236} L{x3} {y+210}" fill="none" stroke="#8a3b12" stroke-width="2.5"/>')
    g.append(f'<path d="M{x3-7} {y+218} L{x3} {y+206} L{x3+7} {y+218}" fill="none" stroke="#8a3b12" stroke-width="2.5"/>')
    g.append(f'<text x="{(x3+x5)/2}" y="{y+258}" text-anchor="middle" style="font-size:13px;fill:#8a3b12;font-weight:700">Repeat for weeks to months, one small step at a time</text>')
    g.append('<text x="50" y="418" class="q">Move closer to a trigger only after several relaxed sessions. If your dog stiffens or won\'t eat, go back a step.</text>')
    return svg_wrap(w, h, "Five-part behavior modification plan: vet exam, safety and management, short sessions, medication if needed, reassess, looping back to sessions", "".join(g))


FIGURES = {
    "behavior-mod-plan": fig_behavior_mod_plan,
    "leash-timeline": fig_leash_timeline,
    "jump-greeting": fig_jump_greeting,
    "adult-food-age": fig_adult_food_age,
    "fear-session": fig_fear_session,
    "course-completion": fig_course_completion,
    "muzzle-steps": fig_muzzle_steps,
    "rescue-weeks": fig_rescue_weeks,
    "night-cry-check": fig_night_cry_check,
    "crate-check": fig_crate_check,
    "alone-time-ladder": fig_alone_ladder,
    "body-signals": fig_body_signals,
    "who-to-call": fig_who_to_call,
    "dog-age-chart": fig_dog_age, "bladder-hours": fig_bladder, "potty-day": fig_potty_day,
    "crate-size": fig_crate, "threshold-zones": fig_threshold, "warning-ladder": fig_ladder, "biting-loop": fig_biting_loop,
    "breed-share": fig_breed_share, "potty-timeline": fig_potty_timeline, "bark-plan": fig_bark_plan,
}


def build_figures():
    d = OUT / "assets" / "img"
    d.mkdir(parents=True, exist_ok=True)
    for name, fn in FIGURES.items():
        svg = fn()
        m = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg)
        FIG_SIZES[name] = (int(m.group(1)), int(m.group(2)))
        (d / f"{name}.svg").write_text(svg, encoding="utf-8")


# ---------------------------------------------------------------- articles
def load_articles():
    arts = []
    for f in sorted((SRC / "content").glob("*.md")):
        meta, body = parse_front(f.read_text(encoding="utf-8"))
        meta["body"] = body
        meta["slug"] = meta.get("slug") or f.stem
        meta["path"] = f"/guides/{meta['slug']}/"
        meta["words"] = len(re.findall(r"\w+", body))
        arts.append(meta)
    arts.sort(key=lambda a: int(a.get("order", 99)))
    return arts


def article_page(a, all_arts):
    body_html, toc = md_to_html(a["body"])
    faq = extract_faq(body_html)
    topic_name = TOPICS[a["topic"]][0]
    items = [("Home", "/"), ("Guides", "/guides/"), (topic_name, f"/topics/{a['topic']}/"), (a["title"], a["path"])]
    minutes = max(3, round(a["words"] / 230))
    toc_html = "".join(f'<li><a href="#{t["id"]}">{esc(html.unescape(t["name"]))}</a></li>' for t in toc if t["id"] not in ("sources",))
    related_slugs = [s.strip() for s in a.get("related", "").split(",") if s.strip()]
    rel = [x for x in all_arts if x["slug"] in related_slugs]
    rel_html = "".join(f'<li><a href="{x["path"]}">{esc(x["title"])}</a></li>' for x in rel)
    tool = a.get("tool")
    if tool:
        rel_html += tool
    short = a.get("short", "")
    sources_count = len(re.findall(r'<li><a [^>]*href="http', body_html.split('id="sources"')[-1])) if 'id="sources"' in body_html else 0
    art_schema = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": a["title"],
        "description": a["description"],
        "datePublished": a["published"],
        "dateModified": a["updated"],
        "author": {"@type": "Person", "@id": SITE + "/about/#owner", "name": OWNER, "url": SITE + "/about/"},
        "publisher": {"@id": SITE + "/#org"},
        "mainEntityOfPage": {"@type": "WebPage", "@id": page_url(a["path"]),
                             "primaryImageOfPage": image_obj(a, SITE + a["cover"] + "-16x9.jpg", 1200, 675)},
        # text-free images (Google: no text in schema/og:image; Discover: 16:9, >= 1200 px wide)
        "image": [image_obj(a, f"{SITE}{a['cover']}-{n}.jpg", w, h) for n, (w, h) in covers.SHARE_SIZES.items()],
        "inLanguage": "en-US",
        "about": topic_name,
    }
    vids = article_videos(a["body"])
    if vids:
        objs = [video_object(vid, v, a["path"], n) for n, (vid, v) in enumerate(vids)]
        art_schema["video"] = objs
        VIDEO_SITEMAP[a["path"]] = vids
    schemas = [org_schema(), crumbs_schema(items), art_schema]
    if faq:
        schemas.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": faq})
    cover_alt = a["photo"]["alt"] if a.get("photo") else covers.cover_alt(a, {k: v[0] for k, v in TOPICS.items()})
    caption = ""
    if a.get("photo"):
        page, user = photos.credit(a["photo"])
        caption = (f'<figcaption>Photo: <a href="{user}?utm_source=pawsomeplan&amp;utm_medium=referral" rel="noopener">{esc(a["photo"]["author"])}</a>'
                   f' on <a href="{page}?utm_source=pawsomeplan&amp;utm_medium=referral" rel="noopener">Unsplash</a></figcaption>')
    srcset = f'{a["cover"]}-640.webp 640w, {a["cover"]}-1200.webp 1200w'
    sizes = "(max-width: 760px) calc(100vw - 2.5rem), 720px"
    cover_html = (f'<figure class="cover"><img src="{a["cover"]}-1200.webp" srcset="{srcset}" sizes="{sizes}" '
                  f'alt="{esc(cover_alt)}" width="1200" height="675" fetchpriority="high" decoding="async">{caption}</figure>')
    preload = f'<link rel="preload" as="image" type="image/webp" imagesrcset="{srcset}" imagesizes="{sizes}" fetchpriority="high">\n'
    preload += (f'<meta property="article:published_time" content="{a["published"]}">\n'
                f'<meta property="article:modified_time" content="{a["updated"]}">\n'
                f'<meta property="article:section" content="{esc(topic_name)}">\n')
    story_link = (f'<p class="story-link"><a href="{stories.story_path(a)}">See this guide as a Web Story</a> (1-minute swipe-through)</p>'
                  if a.get("photo") else "")
    published_html = (f'<span>Published <time datetime="{a["published"]}">{human_date(a["published"])}</time></span>'
                      if a["published"] != a["updated"] else "")
    # mid-article ad: before the <h2> closest to the middle of the text (never the first one)
    h2s = [m.start() for m in re.finditer(r"<h2[ >]", body_html)]
    mid_ok = (EZOIC or ADSTERRA) and len(h2s) >= 3
    if mid_ok:
        cut = min(h2s[1:], key=lambda i: abs(i - len(body_html) / 2))
        body_with_mid_slot = body_html[:cut] + ez_slot(102) + "\n" + body_html[cut:]
    else:
        body_with_mid_slot = body_html
    body = f"""{crumbs_html(items)}
<article>
  <header class="article-head wrap">
    <h1>{esc(a["title"])}</h1>
    <p class="lede">{esc(a["description"])}</p>
    {cover_html}
    <div class="meta"><span>By <a href="/about/" rel="author">{esc(OWNER)}</a></span>{published_html}<span>Updated <time datetime="{a["updated"]}">{human_date(a["updated"])}</time></span><span>{minutes} min read</span><span>{sources_count} sources cited</span><span><a href="/editorial-policy/">How we research</a></span></div>
  </header>
  <div class="wrap">{ez_slot(101)}</div>
  <div class="wrap article-grid">
    <div class="prose">
      <div class="short-answer"><h2>Short answer</h2><p>{short}</p>{story_link}</div>
      {body_with_mid_slot}
      {ez_slot(103)}
      <section class="related" aria-label="Related guides"><h2 style="margin-top:0">Keep reading</h2><ul>{rel_html}</ul></section>
    </div>
    <aside class="toc"><nav aria-label="On this page"><h2>On this page</h2><ol>{toc_html}</ol></nav></aside>
  </div>
</article>{ez_show([101, 102, 103] if mid_ok else [101, 103])}"""
    return layout(path=a["path"], title=a["seo_title"], description=a["description"], body=body, schema=schemas, og_type="article",
                  extra_head=preload, og_image=(a["cover"] + "-16x9.jpg", 675, a["photo"]["alt"] if a.get("photo") else covers.share_alt(a)))


# ---------------------------------------------------------------- tools
SIZE_RADIOS = """<fieldset class="field full"><legend>Size as an adult</legend><div class="sizes">
<label><input type="radio" name="size" value="small"><span>Small<small>under 20 lb</small></span></label>
<label><input type="radio" name="size" value="medium" checked><span>Medium<small>20 to 50 lb</small></span></label>
<label><input type="radio" name="size" value="large"><span>Large<small>50 to 90 lb</small></span></label>
<label><input type="radio" name="size" value="giant"><span>Giant<small>over 90 lb</small></span></label>
</div></fieldset>"""


def age_calc(heading_tag="h2", default_years="3"):
    return f"""<div class="calc" id="age-calculator">
<{heading_tag}>Dog age calculator</{heading_tag}>
<form data-age-calc novalidate>
  <div class="field"><label for="years">Years</label><input id="years" name="years" type="number" inputmode="numeric" min="0" max="30" value="{default_years}"></div>
  <div class="field"><label for="months">Months</label><input id="months" name="months" type="number" inputmode="numeric" min="0" max="11" value="0"></div>
  {SIZE_RADIOS}
</form>
<div class="result" data-age-result aria-live="polite"><noscript><p>Turn on JavaScript to use the calculator, or use the chart below.</p></noscript></div>
</div>"""


def tool_page(path, title, seo_title, description, crumbs, inner, extra_schema):
    items = [("Home", "/"), ("Tools", "/tools/"), (crumbs, path)]
    schemas = [org_schema(), crumbs_schema(items), extra_schema]
    faq = extract_faq(inner)
    if faq:
        schemas.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": faq})
    body = f"""{crumbs_html(items)}
<div class="wrap page">
<header class="article-head" style="padding-top:.5rem"><h1>{esc(title)}</h1><p class="lede">{esc(description)}</p>
<div class="meta"><span>Updated <time datetime="{BUILD_DATE}">{human_date(BUILD_DATE)}</time></span><span>Free, no sign-up</span><span>Nothing you enter leaves your browser</span></div></header>
{inner}
</div>"""
    return layout(path=path, title=seo_title, description=description, body=body, schema=schemas)


def web_app_schema(name, path, desc):
    return {"@context": "https://schema.org", "@type": "WebApplication", "name": name, "url": page_url(path),
            "description": desc, "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "publisher": {"@id": SITE + "/#org"}}


def build_tools():
    # Dog age calculator
    def chart_rows():
        rows = []
        for y in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16]:
            def av(p):
                return 15 if y == 1 else (24 if y == 2 else 24 + p * (y - 2))
            rows.append(f"<tr><td>{y}</td><td>{av(4)}</td><td>{av(5)}</td><td>{av(6)}</td><td>{av(7)}</td><td>{round(16*math.log(y)+31)}</td></tr>")
        return "".join(rows)
    explain, _ = md_to_html((SRC / "pages" / "tool-dog-age.md").read_text(encoding="utf-8"))
    inner = f"""<div style="max-width:40rem;margin:2rem 0">{age_calc("h2", "3")}</div>
<div class="prose">
<h2 id="chart">Dog years to human years chart for small, medium, large and giant dogs</h2>
<div class="table-scroll"><table><thead><tr><th>Dog's age</th><th>Small</th><th>Medium</th><th>Large</th><th>Giant</th><th>DNA formula</th></tr></thead><tbody>{chart_rows()}</tbody></table></div>
<p class="note">Size columns follow the AVMA guideline (15 human years for year one, 9 for year two) and then add about 4, 5, 6 or 7 years per dog year. Published charts differ by a year or two; treat every number as an estimate.</p>
{explain}
</div>"""
    write("/tools/dog-age-calculator/", tool_page(
        "/tools/dog-age-calculator/", "Dog age calculator: your dog's age in human years",
        "Dog Age Calculator: Age in Dog Years by Size | PawsomePlan",
        "Age in dog years calculator: convert your dog's age to human years by size with the AVMA guideline and a DNA formula, plus a full age chart.",
        "Dog age calculator", inner,
        web_app_schema("Dog age calculator", "/tools/dog-age-calculator/", "Convert dog years to human years by size.")))

    # Puppy food calculator
    explain, _ = md_to_html((SRC / "pages" / "tool-puppy-food.md").read_text(encoding="utf-8"))
    inner = f"""<div style="max-width:40rem;margin:2rem 0"><div class="calc">
<h2>Puppy calorie calculator</h2>
<form data-food-calc novalidate>
  <div class="field"><label for="weight">Current weight</label><input id="weight" name="weight" type="number" inputmode="decimal" min="0.2" max="200" step="0.1" value="12"></div>
  <div class="field"><label for="unit">Weight unit</label><select id="unit" name="unit"><option value="lb" selected>lb (pounds)</option><option value="kg">kg (kilograms)</option></select></div>
  <div class="field"><label for="age">Age (months)</label><input id="age" name="age" type="number" inputmode="decimal" min="1" max="24" step="0.5" value="3"></div>
  <div class="field full"><label for="kcal">Calories per cup on your food bag (optional)</label><input id="kcal" name="kcal" type="number" inputmode="numeric" min="100" max="700" placeholder="for example 380"><p class="hint">Look for "kcal/cup" in the calorie statement on the bag.</p></div>
</form>
<div class="result" data-food-result aria-live="polite"><noscript><p>Turn on JavaScript to use the calculator.</p></noscript></div>
</div></div>
<div class="prose">{explain}</div>"""
    write("/tools/puppy-food-calculator/", tool_page(
        "/tools/puppy-food-calculator/", "How much to feed a puppy: calorie calculator",
        "Puppy Food Calculator: How Much to Feed | PawsomePlan",
        "Estimate your puppy's daily calories from weight and age with the formula vets use, then convert it into cups of your own food.",
        "Puppy food calculator", inner,
        web_app_schema("Puppy calorie calculator", "/tools/puppy-food-calculator/", "Estimate daily calories for a growing puppy.")))

    # Socialization checklist
    groups = {
        "People": ["Men with beards or hats", "People wearing sunglasses or hoods", "Children playing (calmly, at a distance at first)",
                   "Someone using a cane, walker or wheelchair", "Visitors coming through the front door", "People in uniforms or high-visibility vests"],
        "Sounds": ["Vacuum cleaner", "Doorbell and knocking", "Thunder or fireworks (recorded, very low volume first)",
                   "Traffic and buses", "Hair dryer", "Kitchen noises: pans, blender"],
        "Handling": ["Touching paws and nails", "Looking in ears and mouth", "Wearing a collar and harness",
                     "Brushing", "Being lifted and held briefly", "A gentle exam on a table"],
        "Surfaces and places": ["Grass, gravel and wet ground", "Slippery floors", "Stairs (a few steps)", "Car rides",
                                "A quiet pet-friendly store", "The vet clinic lobby for a treat-only visit"],
        "Animals": ["A calm, vaccinated adult dog", "Puppies of a similar size in a class", "Cats (from behind a barrier)", "Birds or squirrels seen from a distance"],
        "Being alone and calm": ["Resting in a crate or pen with a chew", "Short alone time with you in another room", "Settling on a mat while you eat"],
    }
    lis = ""
    n = 0
    for gname, items in groups.items():
        lis += f'<h2 id="{re.sub(r"[^a-z]+", "-", gname.lower()).strip("-")}">{gname}</h2><ul class="checklist" data-checklist="socialization">'
        for it in items:
            n += 1
            lis += f'<li><label><input type="checkbox" id="soc-{n}"><span>{esc(it)}</span></label></li>'
        lis += "</ul>"
    explain, _ = md_to_html((SRC / "pages" / "tool-socialization.md").read_text(encoding="utf-8"))
    inner = f"""<div class="prose" style="margin-top:2rem">
<div class="progress"><span data-progress-label>0 of {n} experiences done</span><div class="progress-bar" aria-hidden="true"><span data-progress-bar></span></div></div>
<p><button class="btn ghost" type="button" data-print>Print the checklist</button> <button class="btn ghost" type="button" data-reset>Clear all ticks</button></p>
<p class="note">Your ticks are saved in this browser only. We never see them.</p>
{lis}
{explain}
</div>"""
    write("/tools/puppy-socialization-checklist/", tool_page(
        "/tools/puppy-socialization-checklist/", "Puppy socialization checklist",
        "Puppy Socialization Checklist (Printable) | PawsomePlan",
        f"A printable, tick-as-you-go list of {n} people, sounds, places and handling experiences to introduce calmly during your puppy's first months.",
        "Socialization checklist", inner,
        web_app_schema("Puppy socialization checklist", "/tools/puppy-socialization-checklist/", "Interactive puppy socialization checklist.")))

    # Tools index
    body = f"""{crumbs_html([("Home", "/"), ("Tools", "/tools/")])}
<div class="wrap page"><h1>Free dog tools</h1><p class="lede">Three small tools for questions owners ask us most. They run in your browser and store nothing on our side.</p>
<div class="tools" style="margin-top:2.5rem">{TOOL_CARDS.replace("<h3>", "<h2>").replace("</h3>", "</h2>")}</div>{hub_text("tools")}</div>"""
    write("/tools/", layout(path="/tools/", title="Free Dog Tools: Age and Puppy Food Calculators | PawsomePlan",
                            description="Free dog owner tools: dog age calculator, puppy food calculator and an interactive puppy socialization checklist.",
                            body=body, schema=[org_schema(), crumbs_schema([("Home", "/"), ("Tools", "/tools/")])]))


TOOL_ICON_AGE = '<svg viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="20" fill="none" stroke="currentColor" stroke-width="3"/><path d="M24 12v13l8 5" stroke="currentColor" stroke-width="3" fill="none" stroke-linecap="round"/></svg>'
TOOL_ICON_FOOD = '<svg viewBox="0 0 48 48" aria-hidden="true"><path d="M6 26h36c0 9-8 14-18 14S6 35 6 26z" fill="none" stroke="currentColor" stroke-width="3"/><circle cx="18" cy="20" r="3" fill="currentColor"/><circle cx="26" cy="17" r="3" fill="currentColor"/><circle cx="32" cy="21" r="3" fill="currentColor"/></svg>'
TOOL_ICON_LIST = '<svg viewBox="0 0 48 48" aria-hidden="true"><rect x="8" y="6" width="32" height="38" rx="4" fill="none" stroke="currentColor" stroke-width="3"/><path d="M15 18l3 3 6-6M15 30l3 3 6-6M28 19h6M28 31h6" stroke="currentColor" stroke-width="3" fill="none" stroke-linecap="round"/></svg>'
TOOL_CARDS = f"""<div class="tool">{TOOL_ICON_AGE}<h3><a href="/tools/dog-age-calculator/">Dog age calculator</a></h3><p>Dog years to human years by size, using the AVMA guideline and a newer DNA-based formula.</p></div>
<div class="tool">{TOOL_ICON_FOOD}<h3><a href="/tools/puppy-food-calculator/">Puppy food calculator</a></h3><p>A daily calorie starting point from weight and age, converted into cups of your own food.</p></div>
<div class="tool">{TOOL_ICON_LIST}<h3><a href="/tools/puppy-socialization-checklist/">Socialization checklist</a></h3><p>People, sounds, places and handling to introduce calmly. Tick as you go or print it.</p></div>"""


# ---------------------------------------------------------------- hubs, home, plain pages
def hub_text(name):
    f = SRC / "hubs" / f"{name}.md"
    if not f.exists():
        return ""
    body_html, _ = md_to_html(f.read_text(encoding="utf-8"))
    return f'<div class="prose" style="margin-top:2.5rem">{body_html}</div>'


def card_li(a, label):
    """Guide row in the lists (guides hub, topics, home) with the cover as thumbnail."""
    thumb = (f'<img class="thumb" src="{a["cover"]}-640.webp" alt="" width="640" height="360" loading="lazy" decoding="async">'
             if a.get("cover") else "")
    return (f'<li><a href="{a["path"]}">{thumb}<span class="q">{esc(label)}</span><span class="a">{esc(a["card"])}</span>'
            f'<span class="go">Read guide</span></a></li>')


def build_hubs(arts):
    # guides index
    blocks = ""
    for key, (name, desc) in TOPICS.items():
        lis = "".join(card_li(a, a["title"])
                      for a in arts if a["topic"] == key)
        if lis:
            blocks += f'<section class="section" style="padding-top:1rem"><div class="section-head"><h2 id="{key}"><a href="/topics/{key}/" style="color:inherit">{name}</a></h2></div><ul class="problems">{lis}</ul></section>'
    items = [("Home", "/"), ("Guides", "/guides/")]
    write("/guides/", layout(path="/guides/", title="Dog Training Guides by Problem | PawsomePlan",
                             description="Step-by-step dog training guides for aggression, reactivity, barking, puppy biting, potty training and crate training.",
                             body=f'{crumbs_html(items)}<div class="wrap page"><h1>Dog training guides</h1><p class="lede">Start with the problem in front of you. Every guide explains why it happens, what to do this week, and when to call a professional.</p>{blocks}{hub_text("guides")}</div>',
                             schema=[org_schema(), crumbs_schema(items)]))
    for key, (name, desc) in TOPICS.items():
        sub = [a for a in arts if a["topic"] == key]
        if not sub:
            continue
        lis = "".join(card_li(a, a["title"]) for a in sub)
        items = [("Home", "/"), ("Guides", "/guides/"), (name, f"/topics/{key}/")]
        intro_html = f'<div class="prose"><p>{TOPIC_INTRO[key]}</p></div>' if key in TOPIC_INTRO else ""
        coll = {"@context": "https://schema.org", "@type": "CollectionPage", "name": name, "url": page_url(f"/topics/{key}/"),
                "hasPart": [{"@type": "Article", "headline": a["title"], "url": page_url(a["path"])} for a in sub]}
        write(f"/topics/{key}/", layout(path=f"/topics/{key}/", title=f"{name}: Dog Training Guides | PawsomePlan", description=TOPIC_META.get(key, desc),
                                        body=f'{crumbs_html(items)}<div class="wrap page"><h1>{name}</h1><p class="lede">{desc}</p>{intro_html}<ul class="problems" style="margin-top:2rem">{lis}</ul>{hub_text("topic-" + key)}</div>',
                                        schema=[org_schema(), crumbs_schema(items), coll],
                                        og_image=next(((a["cover"] + "-16x9.jpg", 675, a["photo"]["alt"]) for a in sorted(sub, key=lambda x: x["updated"], reverse=True) if a.get("photo")), None)))


def build_home(arts):
    order = ["how-to-stop-puppy-biting", "how-to-stop-dog-barking", "reactive-dog-training", "aggressive-dog-training",
             "how-to-potty-train-a-puppy", "crate-training-a-puppy", "how-long-to-potty-train-a-puppy"]
    by = {a["slug"]: a for a in arts}
    rows = "".join(card_li(by[s], by[s]["problem"]) for s in order if s in by)
    website = {"@context": "https://schema.org", "@type": "WebSite", "@id": SITE + "/#website", "name": NAME, "url": SITE + "/",
               "publisher": {"@id": SITE + "/#org"}, "inLanguage": "en-US"}
    body = f"""<section class="hero">
  <div class="wrap">
    <div>
      <h1>Calmer dogs start with the right next step.</h1>
      <p class="lede">Practical training guides and free tools for dog owners in the US and Canada, built on what veterinary behaviorists and animal shelters recommend. No shouting, no gadgets that hurt.</p>
      <p style="margin-top:1.6rem"><a class="btn" href="/guides/">Browse the guides</a> <a class="btn ghost" href="/tools/">See the tools</a></p>
      <svg class="hero-path" viewBox="0 0 520 70" aria-hidden="true"><path d="M4 50 C 90 10, 160 70, 250 36 S 420 8, 516 40" fill="none" stroke="currentColor" stroke-width="3" stroke-dasharray="2 10" stroke-linecap="round"/><circle cx="516" cy="40" r="7" fill="#d6e85a" stroke="#1e2a33" stroke-width="2"/></svg>
    </div>
    {age_calc("h2", "3")}
  </div>
</section>
<section class="section alt">
  <div class="wrap">
    <div class="section-head"><h2>What is going on with your dog?</h2><a href="/guides/">All guides</a></div>
    <ul class="problems">{rows}</ul>
  </div>
</section>
<section class="section">
  <div class="wrap">
    <div class="section-head"><h2>Free tools</h2></div>
    <div class="tools">{TOOL_CARDS}</div>
  </div>
</section>
<section class="section alt">
  <div class="wrap method">
    <h2 style="margin-top:0">How we write these guides</h2>
    <div>
      <p>Every guide starts from published advice by veterinary schools, the AVMA, the ASPCA and humane societies, and we link each source so you can check it. We favor reward-based methods, because punishment tends to hide warning signs rather than fix the cause.</p>
      <p>We are not your vet. When a problem involves pain, sudden change or a bite, the guide tells you so and points you to a professional. <a href="/editorial-policy/">Read our editorial policy</a>.</p>
    </div>
  </div>
</section>"""
    write("/", layout(path="/", title="PawsomePlan: Dog Training Guides and Free Dog Tools",
                      description="Reward-based dog training guides for biting, barking, reactivity, potty and crate training, plus a free dog age calculator and puppy tools.",
                      body=body, schema=[org_schema(), website]))


def build_plain_pages():
    for f in sorted((SRC / "pages").glob("*.md")):
        if f.stem.startswith("tool-"):
            continue
        meta, body = parse_front(f.read_text(encoding="utf-8"))
        path = f"/{f.stem}/"
        body_html, _ = md_to_html(body.replace("{{EMAIL}}", EMAIL).replace("{{OWNER}}", OWNER).replace("{{DATE}}", human_date(BUILD_DATE)))
        items = [("Home", "/"), (meta["title"], path)]
        schema_type = {"about": "AboutPage", "contact": "ContactPage"}.get(f.stem, "WebPage")
        sch = {"@context": "https://schema.org", "@type": schema_type, "name": meta["title"], "url": page_url(path), "publisher": {"@id": SITE + "/#org"}}
        if f.stem == "about":
            sch["mainEntity"] = {"@id": SITE + "/about/#owner"}
        write(path, layout(path=path, title=meta.get("seo_title") or f'{meta["title"]} | {NAME}', description=meta["description"],
                           body=f'{crumbs_html(items)}<div class="wrap page"><h1>{esc(meta["title"])}</h1><div class="prose">{body_html}</div></div>',
                           schema=[org_schema(), crumbs_schema(items), sch] + ([person_schema()] if f.stem == "about" else [])))


def build_404():
    body = """<div class="wrap page" style="min-height:50vh"><h1>This page wandered off.</h1>
<p class="lede">The address may be mistyped, or the page has moved. Try one of these instead:</p>
<ul class="prose"><li><a href="/guides/">All dog training guides</a></li><li><a href="/tools/dog-age-calculator/">Dog age calculator</a></li><li><a href="/">Home page</a></li></ul></div>"""
    (OUT / "404.html").write_text(layout(path="/404.html", title="Page not found | PawsomePlan", description="Page not found.", body=body, noindex=True), encoding="utf-8")


# ---------------------------------------------------------------- technical files
def build_llms(arts):
    """llms.txt is generated from the guides, so a new guide is listed on the next build."""
    guides = "\n".join(f'- [{a["title"]}]({page_url(a["path"])})' + (f': {a["card"]}' if a.get("card") else "") for a in arts)
    txt = f"""# {NAME}
> Reward-based dog training guides and free dog tools for owners in the United States and Canada, built on veterinary school, AVMA, ASPCA, humane society and AKC sources.

## Guides
{guides}

## Tools
- [Dog age calculator]({SITE}/tools/dog-age-calculator/)
- [Puppy food calculator]({SITE}/tools/puppy-food-calculator/)
- [Puppy socialization checklist]({SITE}/tools/puppy-socialization-checklist/)

## About
- [About {NAME}]({SITE}/about/)
- [Editorial policy]({SITE}/editorial-policy/)
- [Affiliate disclosure]({SITE}/affiliate-disclosure/)
"""
    (OUT / "llms.txt").write_text(txt, encoding="utf-8")


PHOTOS = photos.load(SRC)
# share image (og:image/twitter:image) of every page that is not a guide: a real photo, no text or logo (Google Discover)
DEFAULT_OG = ("/assets/img/og-default.png", 630, NAME)


def image_obj(a, url, w, h):
    o = {"@type": "ImageObject", "url": url, "width": w, "height": h}
    p = a.get("photo")
    if p:
        o["contentUrl"] = url  # Google image metadata: contentUrl is required and names the image it applies to
    if p:
        page, user = photos.credit(p)
        o.update({"creditText": f"{p['author']} / Unsplash", "creator": {"@type": "Person", "name": p["author"], "url": user},
                  "license": photos.LICENSE, "acquireLicensePage": page, "copyrightNotice": p["author"]})
    return o


PHOTO_BY_PREFIX = {}  # "/assets/img/photos/<slug>-<hash>" -> article with a real photo


def photo_metadata(body):
    """Google image metadata (credit, license) for every real photo shown in the page body:
    the guide's top photo and the thumbnails in the lists. Google matches it by contentUrl,
    so it must be the exact src of the <img>, and it has to be on every page that shows it."""
    objs = []
    for src in dict.fromkeys(re.findall(r'<img [^>]*src="(/assets/img/photos/[^"]+?)-(?:1200|640)\.webp"', body)):
        a = PHOTO_BY_PREFIX.get(src)
        if not a:
            continue
        for m in re.findall(r'<img [^>]*src="(' + re.escape(src) + r'-(?:1200|640)\.webp)"', body):
            w = 1200 if m.endswith("-1200.webp") else 640
            o = image_obj(a, SITE + m, w, w * 9 // 16)
            o["name"] = a["photo"]["alt"]
            if o not in objs:
                objs.append(o)
    return {"@context": "https://schema.org", "@graph": objs} if objs else None


def build_feed(arts):
    """RSS 2.0 feed of the guides (newest first). Linked from every page head; used by feed readers
    and by Google's follow feature. One feed for the whole site, as Google recommends."""
    from email.utils import format_datetime
    from datetime import datetime, timezone
    def rfc(iso):
        return format_datetime(datetime.fromisoformat(iso).replace(hour=12, tzinfo=timezone.utc))
    order = sorted(arts, key=lambda a: (a["published"], a["updated"]), reverse=True)
    items = "".join(
        f"<item><title>{esc(a['title'])}</title><link>{page_url(a['path'])}</link>"
        f"<guid isPermaLink=\"true\">{page_url(a['path'])}</guid><pubDate>{rfc(a['published'])}</pubDate>"
        f"<dc:creator>{esc(OWNER)}</dc:creator><category>{esc(TOPICS[a['topic']][0])}</category>"
        f"<description>{esc(a['description'])}</description>"
        f"<media:content url=\"{SITE}{a['cover']}-16x9.jpg\" medium=\"image\" type=\"image/jpeg\" width=\"1200\" height=\"675\"/>"
        f"<enclosure url=\"{SITE}{a['cover']}-16x9.jpg\" type=\"image/jpeg\" length=\"{(OUT / (a['cover'][1:] + '-16x9.jpg')).stat().st_size}\"/></item>"
        for a in order)
    last = max(a["updated"] for a in arts)
    (OUT / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:media="http://search.yahoo.com/mrss/"><channel>'
        f"<title>{NAME}: new dog training guides</title><link>{SITE}/</link><description>{esc(TAGLINE)}</description>"
        f"<language>en-us</language><lastBuildDate>{rfc(last)}</lastBuildDate>"
        f"<atom:link href=\"{SITE}/feed.xml\" rel=\"self\" type=\"application/rss+xml\"/>"
        f"<image><url>{SITE}/icon-512.png</url><title>{NAME}: new dog training guides</title><link>{SITE}/</link></image>"
        f"{items}</channel></rss>\n", encoding="utf-8")


def build_stories(arts):
    """One AMP Web Story per guide that has a real photo (/stories/<slug>/) plus the /stories/ landing page.
    Returns the paths for the sitemap. A guide without a photo gets no story (the build warns)."""
    done = []
    for a in arts:
        if not a.get("photo"):
            print(f"WARNING: {a['slug']} has no photo in src/photos.json, so it has no Web Story")
            continue
        write(stories.story_path(a), stories.build_story(a, site=SITE, name=NAME, owner=OWNER, topic_name=TOPICS[a["topic"]][0],
                                                         fig_sizes=FIG_SIZES, logo_svg=LOGO, ga_id=GA_ID_GA4))
        done.append(a)
    if not done:
        return []
    order = sorted(done, key=lambda a: (a["published"], a["updated"]), reverse=True)
    lis = "".join(
        f'<li><a href="{stories.story_path(a)}"><img src="{a["cover"]}-3x4.jpg" alt="" width="960" height="1280" loading="lazy" decoding="async">'
        f'<span>{esc(a["title"])}</span></a></li>' for a in order)
    items = [("Home", "/"), ("Web Stories", "/stories/")]
    coll = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "PawsomePlan Web Stories", "url": page_url("/stories/"),
            "hasPart": [{"@type": "Article", "headline": a["title"], "url": page_url(stories.story_path(a))} for a in order]}
    write("/stories/", layout(path="/stories/", title="Dog Training Web Stories | PawsomePlan",
                              description="Quick, swipeable versions of our dog training guides: the short answer, one chart and the common questions, with a link to each full guide.",
                              body=f'{crumbs_html(items)}<div class="wrap page"><h1>Web Stories</h1><p class="lede">Each story is a one-minute summary of a guide: the short answer, one chart and the most common questions. The full guide has the steps and sources.</p><ul class="stories">{lis}</ul></div>',
                              schema=[org_schema(), crumbs_schema(items), coll]))
    return ["/stories/"] + [stories.story_path(a) for a in done]


def build_technical(paths, lastmods):
    def video_tags(p):
        return "".join(
            f'<video:video><video:thumbnail_loc>https://i.ytimg.com/vi/{vid}/hqdefault.jpg</video:thumbnail_loc>'
            f'<video:title>{esc(v["title"])}</video:title><video:description>{esc(v["description"])}</video:description>'
            f'<video:player_loc>https://www.youtube-nocookie.com/embed/{vid}</video:player_loc>'
            + (f'<video:duration>{int(v["seconds"])}</video:duration>' if v.get("seconds") else "")
            + f'<video:publication_date>{v["uploaded"]}</video:publication_date></video:video>'
            for vid, v in VIDEO_SITEMAP.get(p, []))
    # lastmod only where a real content date exists (guide `updated`, or the newest guide on a hub); never the build date
    urls = "".join(f"<url><loc>{page_url(p)}</loc>" + (f"<lastmod>{lastmods[p]}</lastmod>" if p in lastmods else "") + f"{video_tags(p)}</url>" for p in paths)
    (OUT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                     f'xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">{urls}</urlset>\n', encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    (OUT / "site.webmanifest").write_text(json.dumps({"name": NAME, "short_name": NAME, "start_url": "/", "display": "browser",
                                                      "background_color": "#f4f6f5", "theme_color": "#2e6b4e",
                                                      "icons": [{"src": "/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"},
                                                                {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"}]}, indent=2), encoding="utf-8")
    (OUT / "favicon.svg").write_text(LOGO.replace('aria-hidden="true" focusable="false"', 'xmlns="http://www.w3.org/2000/svg"'), encoding="utf-8")
    if GA_ID:
        (OUT / "assets" / "ga.js").write_text(GA_JS, encoding="utf-8")
    wk = OUT / ".well-known"
    wk.mkdir(exist_ok=True)
    (wk / "security.txt").write_text(f"Contact: mailto:{EMAIL}\nExpires: {int(BUILD_DATE[:4]) + 1}-12-31T00:00:00.000Z\nPreferred-Languages: en, pt\nCanonical: {SITE}/.well-known/security.txt\n", encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    arts = load_articles()
    global DEFAULT_OG
    if "site-default" in PHOTOS:
        p = PHOTOS["site-default"]
        DEFAULT_OG = (photos.ensure_photo("site-default", p, SRC / "static") + "-16x9.jpg", 675, p["alt"])
    for a in arts:  # draws a cover only when it is missing (new guide or new cover text)
        a["cover"] = covers.ensure_cover(a, {k: v[0] for k, v in TOPICS.items()}, SRC / "static")
        if a["slug"] in PHOTOS:  # a real photo replaces the drawn cover on the site (the drawing stays for social posts)
            a["photo"] = PHOTOS[a["slug"]]
            a["cover"] = photos.ensure_portrait(a["slug"], a["photo"], SRC / "static")  # also the Web Story crops
            PHOTO_BY_PREFIX[a["cover"]] = a
    shutil.copytree(SRC / "static", OUT, dirs_exist_ok=True)
    build_figures()
    for a in arts:
        write(a["path"], article_page(a, arts))
    build_tools()
    build_hubs(arts)
    build_home(arts)
    build_plain_pages()
    build_404()
    paths = ["/", "/guides/", "/tools/", "/tools/dog-age-calculator/", "/tools/puppy-food-calculator/", "/tools/puppy-socialization-checklist/"]
    paths += [f"/topics/{k}/" for k in TOPICS if any(a["topic"] == k for a in arts)]
    paths += [a["path"] for a in arts]
    paths += [f"/{f.stem}/" for f in sorted((SRC / "pages").glob("*.md")) if not f.stem.startswith("tool-")]
    lastmods = {a["path"]: a["updated"] for a in arts}
    newest = lambda sub: max((a["updated"] for a in sub), default=None)
    lastmods["/"] = lastmods["/guides/"] = newest(arts)
    for k in TOPICS:
        if any(a["topic"] == k for a in arts):
            lastmods[f"/topics/{k}/"] = newest([a for a in arts if a["topic"] == k])
    story_paths = build_stories(arts)
    paths += story_paths
    for a in arts:
        if stories.story_path(a) in story_paths:
            lastmods[stories.story_path(a)] = a["updated"]
    if story_paths:
        lastmods["/stories/"] = newest([a for a in arts if a.get("photo")])
    build_llms(arts)
    build_feed(arts)
    build_technical(paths, lastmods)
    print(f"Built {len(paths)} pages into {OUT}")


if __name__ == "__main__":
    main()
