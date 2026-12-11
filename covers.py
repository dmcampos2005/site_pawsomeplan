"""Cover images for the guides (own artwork, no stock photos).

build.py calls ensure_cover() for every guide. A cover is drawn only when its file
does not exist yet, so a normal build does not need Pillow. The file name carries a
hash of the inputs: change cover_title/cover_label (or the drawing code version) and a
new file is drawn, the old one is deleted, and browsers never see a stale cached copy.

Output per guide, in src/static/assets/img/covers/:
  <slug>-<hash>-1200.webp, <slug>-<hash>-640.webp  (shown on the page, srcset)
  <slug>-<hash>.jpg                                (1200x675 with the title, Pinterest/social posts)
  <slug>-<hash>-16x9.jpg, -4x3.jpg, -1x1.jpg       (same drawing WITHOUT text or logo: og:image,
                                                    twitter:image and Article schema. Google Search and
                                                    Discover ask for no text in these images, 16:9 and
                                                    >= 1200 px wide; Article schema wants 16:9, 4:3 and 1:1)
Needs (only when drawing): pip install pillow fonttools brotli
"""
import hashlib
import math
import re
from pathlib import Path

VERSION = "2"
W, H = 1200, 675
DEEP, LEASH, BALL, PAPER, INK = (31, 77, 55), (46, 107, 78), (214, 232, 90), (244, 246, 245), (30, 42, 51)
SOFT = (159, 190, 172)

ICONS = {  # topic -> what the drawing shows (used in the alt text)
    "potty": "a clock and a patch of grass",
    "crate": "an open dog crate with a cushion",
    "barking": "a dog head with sound waves",
    "aggression": "distance zones around a dog",
    "puppy": "a chew toy bone",
    "anxiety": "a dog bed with a heart",
    "training": "a treat target",
    "ladder": "a staircase of warning signals",
    "face": "a dog face with alert ears",
    "clipboard": "a checklist on a clipboard",
    "chart": "a bar chart",
}


def cover_text(a, topic_names):
    label = a.get("cover_label") or topic_names.get(a["topic"], "Dog training")
    if a.get("cover_title"):
        lines = [s.strip() for s in a["cover_title"].split("/") if s.strip()]
    else:
        t = a["title"].split(":")[0].split("(")[0].strip()
        n = 15
        lines = _wrap(t, n)
        while len(lines) > 3:  # never drop words: wrap wider and let the font shrink
            n += 2
            lines = _wrap(t, n)
    return label, lines


def cover_icon(a):
    return a.get("cover_icon") or a["topic"]


def cover_alt(a, topic_names):
    label, lines = cover_text(a, topic_names)
    return f"{label} guide cover with the title {' '.join(lines)} and an illustration of {ICONS.get(cover_icon(a), 'a paw print')}"


def ensure_cover(a, topic_names, src_dir):
    """Returns the base URL (/assets/img/covers/<slug>-<hash>) and draws the files if needed."""
    label, lines = cover_text(a, topic_names)
    key = hashlib.sha256("|".join([VERSION, cover_icon(a), label] + lines).encode()).hexdigest()[:8]
    d = Path(src_dir) / "assets" / "img" / "covers"
    base = f"{a['slug']}-{key}"
    files = [d / f"{base}-1200.webp", d / f"{base}-640.webp", d / f"{base}.jpg"]
    if not all(f.exists() for f in files):
        d.mkdir(parents=True, exist_ok=True)
        for old in d.iterdir():
            m = re.match(re.escape(a["slug"]) + r"-([0-9a-f]{8})(?:-[0-9x]+)?\.(?:webp|jpg)$", old.name)
            if m and m.group(1) != key:
                old.unlink()
        img = _draw(label, lines, cover_icon(a), Path(src_dir) / "assets" / "fonts")
        img.save(files[0], "WEBP", quality=82, method=6)
        img.resize((640, 360), _lanczos()).save(files[1], "WEBP", quality=80, method=6)
        img.save(files[2], "JPEG", quality=84, optimize=True, progressive=True)
    for name, (w, h) in SHARE_SIZES.items():  # text-free versions, drawn only when missing
        f = d / f"{base}-{name}.jpg"
        if not f.exists():
            _draw_art(w, h, cover_icon(a)).save(f, "JPEG", quality=86, optimize=True, progressive=True)
    return f"/assets/img/covers/{base}"


SHARE_SIZES = {"16x9": (1200, 675), "4x3": (1200, 900), "1x1": (1200, 1200)}


def share_alt(a):
    return f"Illustration of {ICONS.get(cover_icon(a), 'a paw print')}"


def _draw_art(w, h, topic):
    """The cover illustration alone, centered: no title, label or logo (for og:image and schema)."""
    from PIL import Image, ImageDraw
    S = 2
    img = Image.new("RGB", (w * S, h * S), DEEP)
    d = ImageDraw.Draw(img)
    # faint paw prints scattered around the edges
    for fx, fy, k in ((0.10, 0.18, 2.4), (0.88, 0.16, 1.8), (0.08, 0.84, 1.6), (0.90, 0.82, 2.6), (0.22, 0.52, 1.2), (0.78, 0.50, 1.1)):
        _paw(d, fx * w * S, fy * h * S, k * S, (40, 92, 67))
    # the disc + icon is drawn at the original cover scale (integer line widths) and then resized
    T = 4
    R = (215 + 34) * T
    tile = Image.new("RGB", (2 * R, 2 * R), DEEP)
    td = ImageDraw.Draw(tile)
    td.ellipse([0, 0, 2 * R, 2 * R], fill=LEASH)
    td.ellipse([34 * T, 34 * T, 2 * R - 34 * T, 2 * R - 34 * T], fill=BALL)
    ICON_DRAW.get(topic, _icon_paw)(td, R, R, T)
    mask = Image.new("L", tile.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 2 * R, 2 * R], fill=255)
    size = int(min(w, h) * 0.86 * S)
    tile, mask = tile.resize((size, size), _lanczos()), mask.resize((size, size), _lanczos())
    img.paste(tile, ((w * S - size) // 2, (h * S - size) // 2), mask)
    return img.resize((w, h), _lanczos())


# ---------------------------------------------------------------- drawing
def _wrap(s, n):
    words, lines, cur = s.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    lines.append(cur)
    return lines


def _lanczos():
    from PIL import Image
    return Image.Resampling.LANCZOS


def _font(fonts_dir, name, size):
    from PIL import ImageFont
    from fontTools.ttLib import TTFont
    ttf = Path("/tmp") / f"pp-{name}.ttf"
    if not ttf.exists():
        f = TTFont(fonts_dir / f"{name}.woff2")
        f.flavor = None
        f.save(ttf)
    font = ImageFont.truetype(str(ttf), size)
    try:  # Bricolage is a variable font: pick the bold instance when available
        font.set_variation_by_axes([800, 96][: len(font.get_variation_axes())])
    except Exception:
        pass
    return font


def _draw(label, lines, topic, fonts_dir):
    from PIL import Image, ImageDraw
    S = 2  # draw at 2x and scale down for smooth edges
    img = Image.new("RGB", (W * S, H * S), DEEP)
    d = ImageDraw.Draw(img)
    # background: lime disc with a green ring on the right, like the carousel covers
    cx, cy, r = 930 * S, 320 * S, 215 * S
    d.ellipse([cx - r - 34 * S, cy - r - 34 * S, cx + r + 34 * S, cy + r + 34 * S], fill=LEASH)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=BALL)
    ICON_DRAW.get(topic, _icon_paw)(d, cx, cy, S)
    # label pill
    f_label = _font(fonts_dir, "bricolage", 26 * S)
    x, y = 80 * S, 92 * S
    tw = d.textlength(label.upper(), font=f_label)
    d.rounded_rectangle([x, y, x + tw + 44 * S, y + 50 * S], radius=25 * S, fill=BALL)
    d.text((x + 22 * S, y + 25 * S), label.upper(), font=f_label, fill=DEEP, anchor="lm")
    # title: largest size that fits the left column
    size = 84
    while size > 48:
        f_title = _font(fonts_dir, "bricolage", size * S)
        if max(d.textlength(l, font=f_title) for l in lines) <= 540 * S and len(lines) * size * 1.08 <= 330:
            break
        size -= 4
    y = 182 * S
    for l in lines:
        d.text((x, y), l, font=f_title, fill=PAPER)
        y += int(size * 1.08 * S)
    d.rounded_rectangle([x, y + 22 * S, x + 150 * S, y + 32 * S], radius=5 * S, fill=BALL)
    # brand
    bx, by = x, 575 * S
    d.ellipse([bx, by, bx + 52 * S, by + 52 * S], fill=PAPER)
    _paw(d, bx + 26 * S, by + 26 * S, 0.62 * S, LEASH)
    d.text((bx + 68 * S, by + 26 * S), "PawsomePlan", font=_font(fonts_dir, "bricolage", 32 * S), fill=PAPER, anchor="lm")
    return img.resize((W, H), _lanczos())


def _paw(d, cx, cy, k, col):
    """The logo paw (40x40 viewBox centered on cx, cy), scaled by k."""
    def el(x, y, rx, ry):
        d.ellipse([cx + (x - 20 - rx) * k, cy + (y - 20 - ry) * k, cx + (x - 20 + rx) * k, cy + (y - 20 + ry) * k], fill=col)
    el(20, 25, 7.2 * 1.6, 6 * 1.6)
    for x, y in ((11.5 - 4, 17 - 1), (16.5 - 1.5, 11.5 - 4), (23.5 + 1.5, 11.5 - 4), (28.5 + 4, 17 - 1)):
        el(x, y, 3 * 1.6, 3.8 * 1.6)


def _icon_paw(d, cx, cy, S):
    _paw(d, cx, cy, 6 * S, DEEP)


def _icon_potty(d, cx, cy, S):
    # clock
    r = 105 * S
    ox, oy = cx, cy - 25 * S
    d.ellipse([ox - r, oy - r, ox + r, oy + r], fill=PAPER, outline=DEEP, width=12 * S)
    for i in range(12):
        a = i * math.pi / 6
        r1, r2 = (78 if i % 3 else 70) * S, 88 * S
        d.line([ox + r1 * math.sin(a), oy - r1 * math.cos(a), ox + r2 * math.sin(a), oy - r2 * math.cos(a)], fill=DEEP, width=7 * S)
    d.line([ox, oy, ox, oy - 62 * S], fill=DEEP, width=12 * S)
    d.line([ox, oy, ox + 48 * S, oy + 20 * S], fill=DEEP, width=12 * S)
    d.ellipse([ox - 12 * S, oy - 12 * S, ox + 12 * S, oy + 12 * S], fill=DEEP)
    # grass
    gy = cy + 125 * S
    d.rounded_rectangle([cx - 150 * S, gy, cx + 150 * S, gy + 26 * S], radius=13 * S, fill=LEASH)
    for i in range(-5, 6):
        x = cx + i * 26 * S
        d.polygon([(x - 11 * S, gy + 4 * S), (x + 11 * S, gy + 4 * S), (x + (6 if i % 2 else -6) * S, gy - (34 if i % 2 else 24) * S)], fill=LEASH)


def _icon_crate(d, cx, cy, S):
    x0, y0, x1, y1 = cx - 150 * S, cy - 105 * S, cx + 150 * S, cy + 115 * S
    d.rounded_rectangle([x0, y0, x1, y1], radius=18 * S, fill=PAPER, outline=DEEP, width=12 * S)
    d.ellipse([x0 + 40 * S, y1 - 70 * S, x1 - 40 * S, y1 - 22 * S], fill=SOFT)
    for i in range(1, 6):
        x = x0 + i * 50 * S
        d.line([x, y0 + 6 * S, x, y1 - 80 * S], fill=DEEP, width=8 * S)
    d.line([x0, y0 + 60 * S, x1, y0 + 60 * S], fill=DEEP, width=8 * S)
    d.rounded_rectangle([cx - 40 * S, y0 - 32 * S, cx + 40 * S, y0 - 8 * S], radius=12 * S, fill=DEEP)


def _icon_barking(d, cx, cy, S):
    ox, oy = cx - 60 * S, cy + 15 * S
    d.polygon([(ox - 85 * S, oy - 10 * S), (ox - 95 * S, oy - 125 * S), (ox - 20 * S, oy - 75 * S)], fill=DEEP)
    d.polygon([(ox + 85 * S, oy - 10 * S), (ox + 95 * S, oy - 125 * S), (ox + 20 * S, oy - 75 * S)], fill=DEEP)
    d.ellipse([ox - 85 * S, oy - 85 * S, ox + 85 * S, oy + 85 * S], fill=PAPER, outline=DEEP, width=10 * S)
    for ex in (-30, 30):
        d.ellipse([ox + (ex - 10) * S, oy - 25 * S, ox + (ex + 10) * S, oy - 5 * S], fill=DEEP)
    d.ellipse([ox - 16 * S, oy + 12 * S, ox + 16 * S, oy + 32 * S], fill=DEEP)
    d.ellipse([ox - 22 * S, oy + 42 * S, ox + 22 * S, oy + 66 * S], fill=DEEP)
    for rr in (70, 115, 160):
        d.arc([ox + 60 * S - rr * S, oy - rr * S, ox + 60 * S + rr * S, oy + rr * S], -40, 40, fill=DEEP, width=12 * S)


def _icon_aggression(d, cx, cy, S):
    for rr, col in ((175, (205, 120, 80)), (125, (232, 198, 92)), (75, LEASH)):
        d.ellipse([cx - rr * S, cy - rr * S, cx + rr * S, cy + rr * S], fill=col)
    _paw(d, cx, cy, 3.2 * S, PAPER)


def _icon_puppy(d, cx, cy, S):
    L, rb = 120 * S, 42 * S
    ang = -math.pi / 7
    dx, dy = L * math.cos(ang), L * math.sin(ang)
    d.line([cx - dx, cy - dy, cx + dx, cy + dy], fill=PAPER, width=70 * S)
    for sx in (-1, 1):
        ex, ey = cx + sx * dx, cy + sx * dy
        px, py = -math.sin(ang) * 36 * S, math.cos(ang) * 36 * S
        for s in (-1, 1):
            d.ellipse([ex + s * px - rb, ey + s * py - rb, ex + s * px + rb, ey + s * py + rb], fill=PAPER, outline=DEEP, width=10 * S)
    d.line([cx - dx, cy - dy, cx + dx, cy + dy], fill=PAPER, width=60 * S)


def _icon_anxiety(d, cx, cy, S):
    d.ellipse([cx - 160 * S, cy + 10 * S, cx + 160 * S, cy + 130 * S], fill=LEASH)
    d.ellipse([cx - 130 * S, cy + 20 * S, cx + 130 * S, cy + 100 * S], fill=PAPER)
    hx, hy, k = cx, cy - 70 * S, 1.6 * S
    d.ellipse([hx - 50 * k, hy - 40 * k, hx, hy + 10 * k], fill=(205, 120, 80))
    d.ellipse([hx, hy - 40 * k, hx + 50 * k, hy + 10 * k], fill=(205, 120, 80))
    d.polygon([(hx - 48 * k, hy - 5 * k), (hx + 48 * k, hy - 5 * k), (hx, hy + 50 * k)], fill=(205, 120, 80))


def _icon_training(d, cx, cy, S):
    for rr, col in ((150, PAPER), (110, DEEP), (75, PAPER), (38, DEEP)):
        d.ellipse([cx - rr * S, cy - rr * S, cx + rr * S, cy + rr * S], fill=col)


def _icon_ladder(d, cx, cy, S):
    cols = [LEASH, LEASH, (232, 198, 92), (232, 198, 92), (205, 120, 80)]
    for i, c in enumerate(cols):
        x0 = cx - 160 * S + i * 64 * S
        d.rounded_rectangle([x0, cy + 120 * S - (i + 1) * 44 * S, x0 + 58 * S, cy + 120 * S], radius=8 * S, fill=c)
    d.line([cx - 170 * S, cy + 126 * S, cx + 170 * S, cy + 126 * S], fill=DEEP, width=10 * S)


def _icon_face(d, cx, cy, S):
    ox, oy = cx, cy + 15 * S
    d.polygon([(ox - 95 * S, oy - 20 * S), (ox - 110 * S, oy - 150 * S), (ox - 25 * S, oy - 90 * S)], fill=DEEP)
    d.polygon([(ox + 95 * S, oy - 20 * S), (ox + 110 * S, oy - 150 * S), (ox + 25 * S, oy - 90 * S)], fill=DEEP)
    d.ellipse([ox - 100 * S, oy - 100 * S, ox + 100 * S, oy + 100 * S], fill=PAPER, outline=DEEP, width=10 * S)
    for ex in (-36, 36):
        d.ellipse([ox + (ex - 12) * S, oy - 30 * S, ox + (ex + 12) * S, oy - 6 * S], fill=DEEP)
    d.ellipse([ox - 20 * S, oy + 14 * S, ox + 20 * S, oy + 38 * S], fill=DEEP)
    d.arc([ox - 40 * S, oy + 20 * S, ox, oy + 60 * S], 20, 160, fill=DEEP, width=8 * S)
    d.arc([ox, oy + 20 * S, ox + 40 * S, oy + 60 * S], 20, 160, fill=DEEP, width=8 * S)


def _icon_clipboard(d, cx, cy, S):
    d.rounded_rectangle([cx - 110 * S, cy - 140 * S, cx + 110 * S, cy + 140 * S], radius=18 * S, fill=PAPER, outline=DEEP, width=10 * S)
    d.rounded_rectangle([cx - 45 * S, cy - 160 * S, cx + 45 * S, cy - 120 * S], radius=10 * S, fill=DEEP)
    for i in range(4):
        y = cy - 75 * S + i * 55 * S
        d.line([cx - 75 * S, y, cx - 60 * S, y + 15 * S, cx - 35 * S, y - 15 * S], fill=LEASH, width=9 * S)
        d.line([cx - 15 * S, y, cx + 80 * S, y], fill=DEEP, width=10 * S)


def _icon_chart(d, cx, cy, S):
    for i, h in enumerate((90, 150, 60, 200, 120)):
        x0 = cx - 150 * S + i * 62 * S
        d.rounded_rectangle([x0, cy + 120 * S - h * S, x0 + 46 * S, cy + 120 * S], radius=8 * S, fill=DEEP if i != 3 else LEASH)
    d.line([cx - 165 * S, cy + 126 * S, cx + 165 * S, cy + 126 * S], fill=DEEP, width=10 * S)


ICON_DRAW = {"ladder": _icon_ladder, "face": _icon_face, "clipboard": _icon_clipboard, "chart": _icon_chart,
             "potty": _icon_potty, "crate": _icon_crate, "barking": _icon_barking, "aggression": _icon_aggression,
             "puppy": _icon_puppy, "anxiety": _icon_anxiety, "training": _icon_training}
