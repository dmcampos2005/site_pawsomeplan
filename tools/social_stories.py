"""Story nativo (Instagram/Facebook) e pin (Pinterest) a partir da Web Story de um guia.

Uso (na raiz do repo, depois de `python3 build.py`):
    python3 tools/social_stories.py <slug> [<slug> ...] --out /tmp/social

Para cada slug lê public/stories/<slug>/index.html (gerado pelo stories.py) e cria em <out>/<slug>/:
  NN-<pagina>.jpg   frames 1080x1920, mesmo texto e visual da Web Story (margens maiores p/ a interface do IG/FB)
  <slug>-story.mp4  vídeo 1080x1920 30 fps, 5 s por frame, transição 0,5 s, zoom lento na capa, sem áudio
  <slug>-story-pin.jpg  pin 1000x1500 (capa da story com a foto 3:4)
  windsor.json      params prontos p/ Windsor (IG create_story, FB create_video_story, Pinterest create_pin) e links com UTM
Precisa de google-chrome (ou chromium) e ffmpeg no PATH, e Pillow.
As imagens vão para a branch social-assets (social/stories/<slug>/ e social/stories/pins/) para ter URL pública.
"""
import argparse, html, json, re, shutil, subprocess, tempfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
RAW = "https://raw.githubusercontent.com/dmcampos2005/site_pawsomeplan/social-assets/social/stories"
SITE = "https://pawsomeplan.com"
BOARDS = {"potty": "276338195825258988", "crate": "276338195825258989", "tips": "276338195825258990", "behavior": "276338195825258991"}
BOARD_BY_SLUG = {"how-to-potty-train-a-puppy": "potty", "how-long-to-potty-train-a-puppy": "potty", "crate-training-a-puppy": "crate",
                 "dog-separation-anxiety-crate": "crate", "how-to-stop-puppy-biting": "tips", "dog-behavior-training": "tips"}
BASE_CSS = """html,body{margin:0;padding:0;background:#000}
.page{position:relative;width:360px;height:640px;overflow:hidden;background:#10261d;font-family:"Source Serif",Georgia,serif;color:#1e2a33}
.page.paper{background:#f4f6f5}
.layer{position:absolute;inset:0;display:grid;box-sizing:border-box}
.tpl-fill>img{width:100%;height:100%;object-fit:cover;display:block}
.tpl-vertical{align-content:start;grid-auto-flow:row;justify-items:start}"""
STORY_CSS = """.c{padding:118px 28px 150px}.c.end{padding-bottom:150px}.foot{padding:0 28px 100px;justify-items:stretch}.cta{padding-bottom:190px}"""
PIN_CSS = """.page{width:400px;height:600px}.c.end{padding:40px 30px 74px}.foot{padding:0 30px 26px;justify-items:stretch}h1{font-size:50px}"""


def chrome():
    for c in ("google-chrome", "chromium", "chromium-browser"):
        if shutil.which(c):
            return c
    raise SystemExit("google-chrome/chromium não encontrado")


def page_html(css, inner, paper, extra):
    inner = re.sub(r'<amp-story-page-outlink.*?</amp-story-page-outlink>', '', inner, flags=re.S)
    inner = re.sub(r'<amp-story-grid-layer template="(\w+)"(?: class="([^"]*)")?>', lambda m: f'<div class="layer tpl-{m.group(1)} {m.group(2) or ""}">', inner)
    inner = inner.replace('</amp-story-grid-layer>', '</div>')
    inner = re.sub(r'<amp-img ([^>]*)></amp-img>', r'<img \1>', inner)
    inner = re.sub(r'\s(animate-in(?:-[a-z]+)?|layout|object-fit)="[^"]*"', '', inner)
    if 'foot"' not in inner:  # página final: rodapé com a marca, como nas outras
        svg = re.search(r'(<svg viewBox="0 0 40 40".*?</svg>)', inner, re.S).group(1)
        inner += f'<div class="layer tpl-vertical foot"><p><span class="brand">{svg}PawsomePlan</span><span>pawsomeplan.com</span></p></div>'
    inner = inner.replace('src="/assets/', 'src="assets/')
    return (f'<!doctype html><html><head><meta charset="utf-8"><base href="{PUB.resolve().as_uri()}/">'
            f'<style>{BASE_CSS}{css}{extra}</style></head><body><div class="page{" paper" if paper else ""}">{inner}</div></body></html>')


def shot(doc, png, pin=False):
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(doc)
    size = ["--force-device-scale-factor=2.5", "--window-size=400,600"] if pin else ["--force-device-scale-factor=3", "--window-size=360,640"]
    subprocess.run([chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                    *size, "--virtual-time-budget=3000", f"--screenshot={png}", Path(f.name).as_uri()], check=True, capture_output=True)
    Path(f.name).unlink()


def video(jpgs, mp4, D=5.0, X=0.5):
    args = []
    for j in jpgs:
        args += ["-loop", "1", "-framerate", "30", "-t", str(D), "-i", str(j)]
    fc = [f"[0:v]scale=2160:-1,zoompan=z='min(1+0.0006*on,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,trim=duration={D},setsar=1,format=yuv420p[v0]"]
    fc += [f"[{i}:v]setsar=1,format=yuv420p,fps=30[v{i}]" for i in range(1, len(jpgs))]
    prev, off = "v0", D - X
    for i in range(1, len(jpgs)):
        fc.append(f"[{prev}][v{i}]xfade=transition=fade:duration={X}:offset={off:.2f}[x{i}]")
        prev, off = f"x{i}", off + D - X
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args, "-filter_complex", ";".join(fc), "-map", f"[{prev}]", "-c:v", "libx264",
                    "-preset", "medium", "-crf", "22", "-maxrate", "4M", "-bufsize", "8M", "-pix_fmt", "yuv420p", "-r", "30",
                    "-movflags", "+faststart", str(mp4)], check=True)


def make(slug, out):
    h = (PUB / "stories" / slug / "index.html").read_text(encoding="utf-8")
    css = re.search(r"<style amp-custom>(.*?)</style>", h, re.S).group(1).replace('url("/assets/', 'url("assets/')
    title = html.unescape(re.search(r"<title>(.*?)</title>", h).group(1))
    desc = html.unescape(re.search(r'<meta name="description" content="(.*?)"', h).group(1))
    alt = html.unescape(re.search(r'og:image:alt" content="(.*?)"', h).group(1))
    pages = re.findall(r'<amp-story-page id="([^"]+)"( class="paper")?>(.*?)</amp-story-page>', h, re.S)
    d = out / slug
    d.mkdir(parents=True, exist_ok=True)
    jpgs = []
    for i, (pid, paper, inner) in enumerate(pages, 1):
        png = d / f"{i:02d}-{pid}.png"
        shot(page_html(css, inner, paper, STORY_CSS), png)
        jpg = png.with_suffix(".jpg")
        Image.open(png).convert("RGB").save(jpg, "JPEG", quality=90, optimize=True, progressive=True)
        png.unlink()
        jpgs.append(jpg)
    video(jpgs, d / f"{slug}-story.mp4")
    pid, paper, inner = pages[0]
    png = d / "pin.png"
    shot(page_html(css, inner, paper, PIN_CSS).replace("-9x16.jpg", "-3x4.jpg"), png, pin=True)
    Image.open(png).convert("RGB").save(d / f"{slug}-story-pin.jpg", "JPEG", quality=88, optimize=True, progressive=True)
    png.unlink()
    guide = f"{SITE}/guides/{slug}/"
    utm = lambda src, camp, c: f"{guide}?utm_source={src}&utm_medium=social&utm_campaign={camp}&utm_content={slug}-{c}"
    vid = f"{RAW}/{slug}/{slug}-story.mp4"
    data = {
        "slug": slug, "title": title, "frames": [j.name for j in jpgs], "web_story": f"{SITE}/stories/{slug}/",
        "link_instagram": utm("instagram", "story_launch", "story"), "link_facebook": utm("facebook", "story_launch", "story"),
        "instagram_create_story": {"video_url": vid},
        "facebook_create_video_story": {"video_url": vid},
        "pinterest_create_pin": {"board_id": BOARDS[BOARD_BY_SLUG.get(slug, "behavior")], "image_url": f"{RAW}/pins/{slug}-story-pin.jpg",
                                 "title": title if len(title) <= 100 else title[:97] + "...", "description": desc[:800],
                                 "alt_text": f"{alt}. Pin with the title: {title.split(':')[0]}", "link": utm("pinterest", "story_pins", "storypin")},
    }
    (d / "windsor.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print(slug, len(jpgs), "frames ->", d)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="+")
    ap.add_argument("--out", default="/tmp/social")
    a = ap.parse_args()
    for s in a.slugs:
        make(s, Path(a.out))
