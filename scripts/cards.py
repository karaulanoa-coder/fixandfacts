"""Share images (1200x630) and icons, drawn at build time."""
from PIL import Image, ImageDraw, ImageFont
from common import ROOT, SITE
FONT = str(ROOT / "static/fonts/archivo.woff2")
DEEP, LIME = "#0b3b36", "#c9f26b"

def font(size, weight):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_axes([weight]); return f

def wrap(d, text, f, width):
    lines, line = [], ""
    for w in text.split():
        t = f"{line} {w}".strip()
        if d.textlength(t, font=f) <= width: line = t
        else: lines.append(line); line = w
    return lines + [line]

def card(path, title, label):
    im = Image.new("RGB", (1200, 630), DEEP); d = ImageDraw.Draw(im)
    for size in range(84, 40, -4):
        f = font(size, 750); lines = wrap(d, title, f, 1056)
        if len(lines) * size * 1.08 <= 350: break
    d.text((72, 64), label, font=font(32, 600), fill=LIME)
    for i, l in enumerate(lines): d.text((72, 138 + i * size * 1.08), l, font=f, fill="white")
    d.text((72, 536), SITE["name"], font=font(36, 800), fill="white")
    path.parent.mkdir(parents=True, exist_ok=True); im.save(path, optimize=True)

def icons(out):
    S = 512; im = Image.new("RGB", (S, S), DEEP); d = ImageDraw.Draw(im); k = S / 64
    d.polygon([(x * k, y * k) for x, y in [(18, 14), (46, 14), (46, 23), (28, 23), (28, 31), (43, 31), (43, 40), (28, 40), (28, 51), (18, 51)]], fill="white")
    d.ellipse([39 * k, 40 * k, 51 * k, 52 * k], fill=LIME)
    im.save(out / "icon-512.png"); im.resize((192, 192), Image.LANCZOS).save(out / "icon-192.png")
    im.resize((180, 180), Image.LANCZOS).save(out / "apple-touch-icon.png"); im.save(out / "favicon.ico", sizes=[(32, 32), (48, 48)])
