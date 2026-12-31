"""Share images (1200x630) and icons, drawn at build time."""
import io
import resvg_py
from PIL import Image, ImageDraw, ImageFont, ImageOps
import art
from common import ROOT, SITE
FONT = str(ROOT / "static/fonts/archivo.woff2")
INK = art.INK

def font(size, weight):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_axes([weight]); return f

def wrap(d, text, f, width):
    lines, line = [], ""
    for w in text.split():
        t = f"{line} {w}".strip()
        if d.textlength(t, font=f) <= width: line = t
        else: lines.append(line); line = w
    return lines + [line]

def picture(name, section, width):
    svg = art.svg(name, section, f' width="{width}" height="{width * 5 // 8}"')
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg)))).convert("RGBA")

def card(path, title, label, section, name):
    im = Image.new("RGB", (1200, 630), art.COLORS[section][0]); d = ImageDraw.Draw(im)
    pic = picture(name, section, 500); im.paste(pic, (672, 158), pic)
    for size in range(76, 36, -4):
        f = font(size, 750); lines = wrap(d, title, f, 580)
        if len(lines) * size * 1.08 <= 370 and max(d.textlength(l, font=f) for l in lines) <= 580: break
    d.text((64, 60), label, font=font(30, 650), fill=INK)
    for i, l in enumerate(lines): d.text((64, 126 + i * size * 1.08), l, font=f, fill=INK)
    m = logo(56); im.paste(m, (64, 530), m); d.text((134, 540), SITE["name"], font=font(34, 800), fill=INK)
    path.parent.mkdir(parents=True, exist_ok=True); im.save(path, optimize=True)

def photo(out, slug, src):
    """Page sizes in WebP, a full JPEG for search engines and a 1200x630 share image."""
    im = Image.open(src).convert("RGB"); (out / "img").mkdir(exist_ok=True); (out / "og").mkdir(exist_ok=True)
    for w in (480, 960, 1600): im.resize((w, w * 5 // 8), Image.LANCZOS).save(out / f"img/{slug}-{w}.webp", quality=80, method=6)
    im.save(out / f"img/{slug}-1600.jpg", quality=84, optimize=True, progressive=True)
    ImageOps.fit(im, (1200, 630), Image.LANCZOS).save(out / f"og/{slug}.jpg", quality=86, optimize=True)

def logo(size):
    svg = (ROOT / "static/icon.svg").read_text().replace("<svg ", f'<svg width="{size}" height="{size}" ', 1)
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg)))).convert("RGBA")

def icons(out):
    """Every icon is made from static/icon.svg."""
    def tile(size, share=.72, bg="#e9ebee"):
        im = Image.new("RGB", (size, size), bg); m = logo(round(size * share)); o = (size - m.width) // 2
        im.paste(m, (o, o), m); return im
    for n in (512, 192): tile(n).save(out / f"icon-{n}.png")
    tile(180).save(out / "apple-touch-icon.png"); logo(48).save(out / "favicon.ico", sizes=[(32, 32), (48, 48)])
