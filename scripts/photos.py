"""Real photos for covers, free to reuse with credit (CC0, public domain, CC BY, CC BY-SA).
photos.py find [SLUG "search words"]   GitHub Actions: collect candidates into candidates/ (default: every draft)
photos.py sheet SLUG                   contact sheet of the candidates -> candidates/SLUG/sheet.jpg
photos.py pick SLUG N "alt text" [X,Y] crop, grade and save candidate N; X,Y = focus point, 0-1 (default 0.5,0.5)"""
import html, io, json, re, sys, time
import requests
from PIL import Image, ImageDraw, ImageEnhance, ImageOps
from common import ROOT, DRAFTS, POSTS, load, save
CAND, IMAGES = ROOT / "candidates", ROOT / "content/images"
UA = {"User-Agent": "FixAndFactsBot/1.0 (https://fixandfacts.com; admin@fixandfacts.com)"}
FREE = re.compile(r"^(cc0|public domain|pdm|cc by(-sa)? \d)", re.I)  # no NC or ND
W, H = 1600, 1000
plain = lambda s: " ".join(html.unescape(re.sub("<[^>]+>", " ", s or "")).split())

def commons(q):
    for wait in (15, 40, 90, 0):  # Commons search is often "too busy" for a moment
        r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=30, params={"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 50,
            "gsrsearch": f"{q} filetype:bitmap filew:>1400", "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1920})
        if r.ok and "error" not in r.json(): break
        print("commons said", r.status_code, r.text[:120], file=sys.stderr); time.sleep(wait)
    r.raise_for_status()
    for p in sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p["index"]):
        i = p["imageinfo"][0]; m = {k: plain(v["value"]) for k, v in i.get("extmetadata", {}).items() if isinstance(v.get("value"), str)}
        yield {"title": p["title"].removeprefix("File:"), "author": m.get("Artist", ""), "license": m.get("LicenseShortName", ""), "license_url": m.get("LicenseUrl", ""),
               "page": i["descriptionurl"], "file": i.get("thumburl") or i["url"], "date": m.get("DateTimeOriginal", ""), "w": i["width"], "h": i["height"]}

def openverse(q):
    r = requests.get("https://api.openverse.org/v1/images/", headers=UA, timeout=30, params={"q": q, "license": "cc0,pdm,by,by-sa", "category": "photograph", "page_size": 20}); r.raise_for_status()
    for i in r.json()["results"]:
        yield {"title": i["title"] or "", "author": i.get("creator") or "", "license": {"by": f"CC BY {i['license_version']}", "by-sa": f"CC BY-SA {i['license_version']}", "cc0": "CC0", "pdm": "Public domain"}.get(i["license"], ""), "license_url": i.get("license_url") or "",
               "page": i["foreign_landing_url"], "file": i["url"], "date": "", "w": i.get("width") or 0, "h": i.get("height") or 0}

def usable(c): return bool(FREE.match(c["license"])) and c["w"] >= 1200 and c["h"] <= 1.6 * c["w"] and (c["author"] or not c["license"].startswith("CC BY"))

def find(slug, queries, want=9):
    folder, got, seen = CAND / slug, [], set(); folder.mkdir(parents=True, exist_ok=True)
    pools = []
    for q in queries:
        for source in (commons, openverse):
            time.sleep(2)
            try: hits = list(source(q)); pools.append([c for c in hits if usable(c)]); print(source.__name__, q, len(hits), "found,", len(pools[-1]), "usable;", *sorted({c["license"] for c in hits})[:8], sep=" ")
            except Exception as e: print("search failed", source.__name__, q, e, file=sys.stderr)
    for n in range(50):  # take turns so that every search is represented
        for pool in pools:
            if n >= len(pool) or len(got) >= want or pool[n]["page"] in seen: continue
            c = pool[n]; seen.add(c["page"])
            try:
                r = requests.get(c["file"], headers=UA, timeout=60); r.raise_for_status()
                im = ImageOps.exif_transpose(Image.open(io.BytesIO(r.content))).convert("RGB")
            except Exception as e: print("skipped", c["file"], e, file=sys.stderr); continue
            if im.width < 1000: continue
            im.thumbnail((1920, 1920)); got.append(c); im.save(folder / f"{len(got)}.jpg", quality=88)
    (folder / "info.json").write_text(json.dumps(got, ensure_ascii=False, indent=1)); print(slug, len(got), "candidates for", queries)

def sheet(slug):
    folder = CAND / slug; info = json.loads((folder / "info.json").read_text())
    if not info: sys.exit(f"{slug}: nothing found, try other words")
    im = Image.new("RGB", (1500, 350 * -(-len(info) // 3)), "white"); d = ImageDraw.Draw(im)
    for n, c in enumerate(info):
        x, y = n % 3 * 500, n // 3 * 350; im.paste(ImageOps.fit(Image.open(folder / f"{n + 1}.jpg"), (490, 306)), (x, y))
        d.text((x + 4, y + 310), f"{n + 1}. {c['title'][:66]}\n{c['license']} | {c['author'][:36]} | {c['date'][:16]}", fill="black")
        print(n + 1, c["title"], "|", c["license"], "|", c["author"], "|", c["date"], "|", c["page"])
    im.save(folder / "sheet.jpg", quality=85)

def grade(im):
    """One look for every cover: calm colour, even exposure, a little contrast."""
    tone = ImageOps.autocontrast(im, cutoff=0.4, preserve_tone=True)
    im = Image.blend(im, tone, 0.6)
    return ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(0.88)).enhance(1.04)

def pick(slug, n, alt, focus="0.5,0.5"):
    c = json.loads((CAND / slug / "info.json").read_text())[int(n) - 1]
    where = next(f for f in (DRAFTS, POSTS) if (f / f"{slug}.json").exists()); post = json.loads((where / f"{slug}.json").read_text())
    im = Image.open(CAND / slug / f"{n}.jpg"); IMAGES.mkdir(parents=True, exist_ok=True)
    grade(ImageOps.fit(im, (W, H), Image.LANCZOS, centering=tuple(map(float, focus.split(","))))).save(IMAGES / f"{slug}.jpg", quality=86, optimize=True, progressive=True)
    post["photo"] = {"alt": alt, "author": c["author"] or "Unknown", "license": c["license"], "license_url": c["license_url"].replace("http://", "https://"), "page": c["page"]}
    save(where, post); print("cover saved for", slug, "|", c["license"], c["author"])

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["find"]:
        if len(a) == 3: find(a[1], [q.strip() for q in a[2].split("|") if q.strip()])
        else:
            for p in load(DRAFTS):
                if not p.get("photo"): find(p["slug"], p.get("photo_queries") or [p["query"]])
    elif a[:1] == ["sheet"] and len(a) == 2: sheet(a[1])
    elif a[:1] == ["pick"] and len(a) in (4, 5): pick(*a[1:])
    else: sys.exit(__doc__)
