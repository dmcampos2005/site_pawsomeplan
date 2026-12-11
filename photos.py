"""Real photos for the guides (src/photos.json), from Unsplash under the Unsplash License
(free for commercial use; we credit the photographer anyway, under the photo).

ensure_photo() returns the base URL /assets/img/photos/<slug>-<hash> and, only when a file is
missing, downloads the photo from images.unsplash.com and crops it with Pillow:
  -1200.webp, -640.webp  16:9, shown at the top of the guide and as list thumbnail
  -16x9.jpg, -4x3.jpg, -1x1.jpg  no text: og:image, twitter:image, Article schema (Google Discover)
The drawn covers (covers.py) stay for Pinterest/social posts.
"""
import hashlib
import io
import json
import re
import urllib.request
from pathlib import Path

SIZES = {"16x9": (1200, 675), "4x3": (1200, 900), "1x1": (1200, 1200)}
LICENSE = "https://unsplash.com/license"


def load(src_dir):
    f = Path(src_dir) / "photos.json"
    data = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    return {k: v for k, v in data.items() if not k.startswith("_")}


def credit(p):
    page = f"https://unsplash.com/photos/{p['id']}"
    user = f"https://unsplash.com/@{p['user']}"
    return page, user


def _crop(img, w, h, focus):
    from PIL import Image
    W, H = img.size
    scale = max(w / W, h / H)
    img = img.resize((round(W * scale), round(H * scale)), Image.Resampling.LANCZOS)
    W, H = img.size
    x = min(max(round(focus[0] * W - w / 2), 0), W - w)
    y = min(max(round(focus[1] * H - h / 2), 0), H - h)
    return img.crop((x, y, x + w, y + h))


def ensure_photo(slug, p, static_dir):
    key = hashlib.sha256(f"{p['cdn']}|{p['focus']}".encode()).hexdigest()[:8]
    d = Path(static_dir) / "assets" / "img" / "photos"
    base = f"{slug}-{key}"
    files = [d / f"{base}-1200.webp", d / f"{base}-640.webp"] + [d / f"{base}-{n}.jpg" for n in SIZES]
    if not all(f.exists() for f in files):
        from PIL import Image
        d.mkdir(parents=True, exist_ok=True)
        for old in d.iterdir():
            m = re.match(re.escape(slug) + r"-([0-9a-f]{8})-", old.name)
            if m and m.group(1) != key:
                old.unlink()
        url = f"https://images.unsplash.com/photo-{p['cdn']}?w=2400&fm=jpg&q=90"
        with urllib.request.urlopen(url, timeout=60) as r:
            img = Image.open(io.BytesIO(r.read())).convert("RGB")
        wide = _crop(img, 1200, 675, p["focus"])
        wide.save(files[0], "WEBP", quality=80, method=6)
        wide.resize((640, 360), Image.Resampling.LANCZOS).save(files[1], "WEBP", quality=78, method=6)
        for n, (w, h) in SIZES.items():
            _crop(img, w, h, p["focus"]).save(d / f"{base}-{n}.jpg", "JPEG", quality=84, optimize=True, progressive=True)
    return f"/assets/img/photos/{base}"


PORTRAIT = {"3x4": (960, 1280), "9x16": (720, 1280)}  # Web Story poster (3:4, >= 640x853) and full-bleed page background


def ensure_portrait(slug, p, static_dir):
    """Portrait crops for the guide's Web Story, made only when missing (same <slug>-<hash> base as ensure_photo)."""
    base = ensure_photo(slug, p, static_dir)
    d = Path(static_dir) / base.lstrip("/").rsplit("/", 1)[0]
    name = base.rsplit("/", 1)[1]
    files = {n: d / f"{name}-{n}.jpg" for n in PORTRAIT}
    if not all(f.exists() for f in files.values()):
        from PIL import Image
        url = f"https://images.unsplash.com/photo-{p['cdn']}?w=2400&fm=jpg&q=90"
        with urllib.request.urlopen(url, timeout=60) as r:
            img = Image.open(io.BytesIO(r.read())).convert("RGB")
        for n, (w, h) in PORTRAIT.items():
            _crop(img, w, h, p["focus"]).save(files[n], "JPEG", quality=84, optimize=True, progressive=True)
    return base
