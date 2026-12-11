import sys, os
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from content import GUIDES

# Uso: python3 tools/carousel/render.py <slug> [<slug> ...] --out /tmp/carousel   (na raiz do repo)
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(_ROOT, "public", "assets", "fonts"); LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.png")
_args = sys.argv[1:]; OUT = "/tmp/carousel"
if "--out" in _args:
    i = _args.index("--out"); OUT = _args[i + 1]; del _args[i:i + 2]
ONLY = set(_args)
W, H, M = 1080, 1350, 90
INK="#1e2a33"; INK2="#4a5862"; PAPER="#f4f6f5"; LEASH="#2e6b4e"; DEEP="#1f4d37"; BALL="#d6e85a"; LINE="#c9d3cd"; WHITE="#ffffff"

def sans(size, w=800):
    f = ImageFont.truetype(f"{FONTS}/bricolage.woff2", size)
    f.set_variation_by_axes([w]); return f
def serif(size, bold=False):
    return ImageFont.truetype(f"{FONTS}/serif-{'600' if bold else '400'}.woff2", size)

logo = Image.open(LOGO).convert("RGBA")

def wrap(d, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def block(d, x, y, text, font, fill, maxw, lh=1.25):
    lines = wrap(d, text, font, maxw)
    step = int(font.size * lh)
    for i, l in enumerate(lines):
        d.text((x, y + i*step), l, font=font, fill=fill)
    return y + len(lines)*step

def fit_title(d, text, maxw, maxlines, start, minsize=56):
    s = start
    while s > minsize:
        if len(wrap(d, text, sans(s), maxw)) <= maxlines: break
        s -= 4
    return sans(s)

def chrome(img, d, idx, n, dark=False):
    fg = PAPER if dark else INK
    # top bar
    d.rectangle([0, 0, W, 14], fill=BALL if dark else LEASH)
    # logo + brand
    lg = logo.resize((64, 64), Image.LANCZOS)
    img.paste(lg, (M, 50), lg)
    d.text((M + 80, 64), "PawsomePlan", font=sans(34, 800), fill=fg)
    # counter
    t = f"{idx}/{n}"
    f = sans(28, 600)
    d.text((W - M - d.textlength(t, font=f), 68), t, font=f, fill=fg)
    # footer
    f = sans(30, 700)
    d.text((M, H - 92), "pawsomeplan.com", font=f, fill=BALL if dark else LEASH)
    if idx < n:
        t = "Swipe"
        tx = W - M - 46 - d.textlength(t, font=f)
        d.text((tx, H - 92), t, font=f, fill=fg)
        ay = H - 74; ax = W - M - 34
        d.line([ax, ay, ax + 32, ay], fill=fg, width=4)
        d.polygon([(ax + 34, ay), (ax + 20, ay - 11), (ax + 20, ay + 11)], fill=fg)

def kicker(d, text, y, dark=False):
    f = sans(26, 700)
    tw = d.textlength(text, font=f)
    d.rounded_rectangle([M, y, M + tw + 48, y + 54], radius=27, fill=BALL if dark else LEASH)
    d.text((M + 24, y + 12), text, font=f, fill=INK if dark else WHITE)
    return y + 54

def foot_note(d, text, y):
    f = serif(34, True)
    lines = wrap(d, text, f, W - 2*M - 60)
    h = len(lines)*44 + 50
    d.rounded_rectangle([M, y, W - M, y + h], radius=20, fill="#e9f0c2")
    for i, l in enumerate(lines):
        d.text((M + 30, y + 25 + i*44), l, font=f, fill=INK)
    return y + h

def s_cover(s, topic, slug):
    img = Image.new("RGB", (W, H), DEEP); d = ImageDraw.Draw(img)
    # decorative ball
    d.ellipse([W-330, H-560, W+90, H-140], fill=LEASH)
    d.ellipse([W-250, H-480, W-10, H-240], fill=BALL)
    y = 300
    kicker(d, topic, y, dark=True)
    f = fit_title(d, s["title"], W - 2*M, 5, 118)
    y = block(d, M, y + 100, s["title"], f, WHITE, W - 2*M, 1.08)
    block(d, M, y + 40, s["sub"], serif(46), "#dfe9e3", W - 2*M - 200, 1.3)
    return img

def base(dark=False):
    img = Image.new("RGB", (W, H), DEEP if dark else PAPER); return img, ImageDraw.Draw(img)

def head(d, s, dark=False, size=84):
    y = kicker(d, s["kicker"], 175, dark)
    f = fit_title(d, s["title"], W - 2*M, 3, size)
    return block(d, M, y + 40, s["title"], f, WHITE if dark else INK, W - 2*M, 1.08)

def s_text(s):
    img, d = base()
    y = head(d, s, size=92)
    y = block(d, M, y + 50, s["body"], serif(52), INK2, W - 2*M, 1.4)
    if s.get("foot"): foot_note(d, s["foot"], y + 50)
    return img

def s_list(s):
    img, d = base()
    y = head(d, s, size=76) + 36
    items = s["items"]; n = len(items)
    avail = H - 130 - y - (0 if not s.get("foot") else 160)
    gap = 18
    hf, bf = sans(44, 700), serif(34)
    # shrink to fit
    for scale in [1, .96, .92, .88, .84, .8, .76, .72, .68]:
        hf, bf = sans(int(44*scale), 700), serif(int(34*scale))
        tx = M + (110 if s.get("numbered") else 40)
        heights = []
        for h_, b_ in items:
            hl = len(wrap(d, h_, hf, W - M - 40 - tx)); bl = len(wrap(d, b_, bf, W - M - 40 - tx)) if b_ else 0
            heights.append(int(hl*hf.size*1.15 + bl*bf.size*1.3 + 44))
        if sum(heights) + gap*(n-1) <= avail: break
    if scale < .85: print("SMALL", s["title"], scale, sum(heights)+gap*(n-1), avail)
    for i, ((h_, b_), hh) in enumerate(zip(items, heights)):
        d.rounded_rectangle([M, y, W - M, y + hh], radius=18, fill=WHITE, outline=LINE, width=2)
        if s.get("numbered"):
            cy = y + 26 + hf.size*0.6
            num = str(i + s.get("start", 1))
            d.ellipse([M + 28, cy - 34, M + 96, cy + 34], fill=BALL if i % 2 == 0 else "#e3e9e5")
            nf = sans(36, 800); d.text((M + 62 - d.textlength(num, font=nf)/2, cy - 22), num, font=nf, fill=INK)
        else:
            cy = y + 26 + hf.size*0.6
            d.ellipse([M + 22, cy - 9, M + 40, cy + 9], fill=LEASH)
            tx = M + 60
        tx = M + (120 if s.get("numbered") else 60)
        yy = block(d, tx, y + 20, h_, hf, INK, W - M - 30 - tx, 1.15)
        if b_: block(d, tx, yy + 4, b_, bf, INK2, W - M - 30 - tx, 1.3)
        y += hh + gap
    if s.get("foot"): foot_note(d, s["foot"], y + 14)
    return img

def s_bars(s):
    img, d = base()
    y = head(d, s, size=92) + 40
    data = s["data"]; base_y = y + 440; top = y + 60; unit = (base_y - top) / 7
    left, bw, gap = M + 20, 150, 32
    for k, (m, hrs) in enumerate(data):
        x = left + k*(bw + gap); yt = base_y - hrs*unit
        d.rounded_rectangle([x, yt, x + bw, base_y], radius=10, fill=LEASH if k < 3 else "#9fb8aa")
        t = f"{hrs} h"; f = sans(44, 800); d.text((x + bw/2 - d.textlength(t, font=f)/2, yt - 58), t, font=f, fill=INK)
        t = f"{m} mo"; f = sans(34, 600); d.text((x + bw/2 - d.textlength(t, font=f)/2, base_y + 16), t, font=f, fill=INK2)
    d.line([M, base_y, W - M, base_y], fill=INK, width=3)
    block(d, M, base_y + 80, s["body"], serif(36), INK2, W - 2*M, 1.35)
    return img

def s_zones(s):
    img, d = base()
    y = head(d, s, size=88) + 60
    zones = [("Over threshold", "Barking, lunging, can't take food", "#f2d4c3"),
             ("Edge", "Stiff, staring, slow to respond", "#eef4b9"),
             ("Learning zone", "Notices the trigger, still eats and listens", "#cfe3d8")]
    for name, desc, col in zones:
        d.rounded_rectangle([M, y, W - M, y + 150], radius=18, fill=col)
        d.text((M + 36, y + 26), name, font=sans(46, 800), fill=INK)
        d.text((M + 36, y + 88), desc, font=serif(34), fill=INK2)
        y += 168
    f = sans(32, 700)
    d.text((M, y + 10), "Trigger  ↓  more distance, calmer dog", font=f, fill=INK2)
    block(d, M, y + 80, s["body"], serif(38), INK2, W - 2*M, 1.35)
    return img

def s_ladder(s):
    img, d = base()
    y = head(d, s, size=92) + 40
    steps = ["Yawns, licks lips", "Turns head away", "Turns body, walks off", "Freezes, stiff body", "Hard stare", "Growls", "Snaps", "Bites"]
    rh, g = 60, 8
    n = len(steps)
    for i, st in enumerate(reversed(steps)):
        k = n - 1 - i
        col = "#cfe3d8" if k < 3 else ("#eef4b9" if k < 6 else "#f2d4c3")
        wdt = 420 + k * 70
        d.rounded_rectangle([M, y, M + wdt, y + rh], radius=12, fill=col)
        d.text((M + 24, y + 12), st, font=sans(32, 700), fill=INK)
        y += rh + g
    f = sans(28, 600)
    d.text((M, y + 6), "Bottom: calm signals.  Top: last resort.", font=f, fill=INK2)
    block(d, M, y + 66, s["body"], serif(38), INK2, W - 2*M, 1.35)
    return img

def s_grid(s):
    img, d = base()
    y = head(d, s, size=76) + 36
    items = s["items"]; cols = 2; gap = 20
    cw = (W - 2*M - gap) / cols
    hf, bf = sans(42, 800), serif(32)
    rows = [items[i:i+cols] for i in range(0, len(items), cols)]
    for row in rows:
        hh = max(int(len(wrap(d, b, bf, cw - 56))*bf.size*1.3 + hf.size*1.2 + 60) for _, b in row)
        for j, (h_, b_) in enumerate(row):
            x = M + j*(cw + gap)
            d.rounded_rectangle([x, y, x + cw, y + hh], radius=18, fill=WHITE, outline=LINE, width=2)
            d.rectangle([x + 28, y + 30, x + 40, y + 30 + hf.size], fill=LEASH)
            d.text((x + 56, y + 26), h_, font=hf, fill=INK)
            block(d, x + 28, y + 36 + hf.size*1.2, b_, bf, INK2, cw - 56, 1.3)
        y += hh + gap
    if s.get("foot"): foot_note(d, s["foot"], y + 14)
    return img

def s_cta(s):
    img = Image.new("RGB", (W, H), LEASH); d = ImageDraw.Draw(img)
    lg = logo.resize((200, 200), Image.LANCZOS)
    # white ring behind logo
    d.ellipse([M - 8, 232, M + 208, 448], fill=PAPER)
    img.paste(lg, (M, 240), lg)
    f = fit_title(d, s["title"], W - 2*M, 3, 104)
    y = block(d, M, 520, s["title"], f, WHITE, W - 2*M, 1.08)
    y = block(d, M, y + 30, s["sub"], serif(44), "#dfe9e3", W - 2*M, 1.35)
    f = sans(46, 800); t = "Free guide: link in bio"
    tw = d.textlength(t, font=f)
    d.rounded_rectangle([M, y + 60, M + tw + 80, y + 160], radius=50, fill=BALL)
    d.text((M + 40, y + 83), t, font=f, fill=INK)
    d.text((M, y + 200), "Save this post for later and share it with a friend.", font=serif(34), fill="#dfe9e3")
    return img

R = dict(grid=s_grid, text=s_text, list=s_list, bars=s_bars, zones=s_zones, ladder=s_ladder, cta=s_cta)
for slug, g in GUIDES.items():
    if ONLY and slug not in ONLY: continue
    os.makedirs(f"{OUT}/{slug}", exist_ok=True)
    n = len(g["slides"])
    for i, s in enumerate(g["slides"], 1):
        img = s_cover(s, g["topic"], slug) if s["t"] == "cover" else R[s["t"]](s)
        d = ImageDraw.Draw(img)
        chrome(img, d, i, n, dark=s["t"] in ("cover", "cta"))
        img.save(f"{OUT}/{slug}/{slug}-{i:02d}.png", optimize=True)
        img.convert("RGB").save(f"{OUT}/{slug}/{slug}-{i:02d}.jpg", "JPEG", quality=90, optimize=True)  # Instagram exige JPEG
    print(slug, n)
