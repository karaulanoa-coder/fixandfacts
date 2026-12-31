import html, json, os, re, shutil
from collections import Counter
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
import markdown
from jinja2 import Environment, FileSystemLoader
from common import ROOT, SITE, POSTS, load, live, words
import art, cards
OUT, URL = ROOT / "dist", SITE["url"].rstrip("/")
BASE = os.environ.get("BASE_PATH", "").rstrip("/")  # set by GitHub Pages: "/fixandfacts" until the custom domain is connected, then empty
env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True)

def md(s):
    s = re.sub(r"\]\((?!https://|/)[^)]*\)", "](/)", s.replace("<", "&lt;"))
    return markdown.markdown(s, extensions=["tables"]).replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")

def put(path, text):
    p = OUT / path; p.parent.mkdir(parents=True, exist_ok=True)
    if BASE and path.endswith(".html"): text = re.sub(r'(href|src)="/(?!/)', rf'\1="{BASE}/', text)
    p.write_text(text)

def anchors(h):
    """Give every h2 an id and return the table of contents."""
    toc = []
    def one(m):
        i = re.sub(r"[^a-z0-9]+", "-", html.unescape(re.sub("<[^>]+>", "", m[1])).lower()).strip("-") or "part"
        if i in [t[0] for t in toc]: i += f"-{len(toc)}"
        toc.append((i, m[1])); return f'<h2 id="{i}">{m[1]}</h2>'
    return re.sub(r"<h2>(.*?)</h2>", one, h), toc

def ldjson(*things): return json.dumps({"@context": "https://schema.org", "@graph": list(things)}, ensure_ascii=False).replace("<", "\\u003c")
def crumbs(*items): return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": n, "name": a, "item": URL + b} for n, (a, b) in enumerate(items, 1)]}

def picture(p):
    if not p.get("photo"): return [URL + p["image"]]
    f = p["photo"]
    return [{"@type": "ImageObject", "url": f"{URL}{f['src']}-1600.jpg", "width": 1600, "height": 1000, "caption": f["alt"], "creditText": f["author"], "copyrightNotice": f"{f['author']}, no rights reserved ({f['license']})" if f["license"].startswith(("CC0", "Public domain")) else f"© {f['author']}, {f['license']}", "creator": {"@type": "Person", "name": f["author"]},
             "acquireLicensePage": f["page"]} | ({"license": f["license_url"]} if f["license_url"] else {}), URL + p["image"]]

def read_next(posts, n=3):
    """Three related stories for each one: same section and shared title words first, then whichever story has been shown least."""
    topic, shown, out = {p["slug"]: set(words(f"{p['title']} {p.get('query', '')}")) for p in posts}, Counter(), {}
    for p in posts:
        score = lambda x: 2 * (x["section"] == p["section"]) + len(topic[x["slug"]] & topic[p["slug"]])
        out[p["slug"]] = sorted((x for x in posts if x is not p), key=lambda x: (-score(x), shown[x["slug"]]))[:n]
        shown.update(x["slug"] for x in out[p["slug"]])
    return out

def main():
    shutil.rmtree(OUT, ignore_errors=True); shutil.copytree(ROOT / "static", OUT / "static")
    shutil.move(OUT / "static/icon.svg", OUT / "icon.svg"); cards.icons(OUT)
    posts = sorted(live(load(POSTS)), key=lambda p: p["published"], reverse=True)
    for p in posts:
        p["date"], p["pub"] = datetime.fromisoformat(p["updated"]), datetime.fromisoformat(p["published"]); p["path"] = f"/{p['section']}/{p['slug']}/"
        p["html"], p["toc"] = anchors(md(p["body"])); p["mins"] = max(1, round(len(p["body"].split()) / 220))
        p["image"] = f"/og/{p['slug']}.png"; name = art.pick(p); p["bg"], p["svg"] = art.COLORS[p["section"]][0], art.svg(name, p["section"])
        if p.get("photo"):
            p["image"], p["photo"]["src"] = f"/og/{p['slug']}.jpg", f"/img/{p['slug']}"
            cards.photo(OUT, p["slug"], ROOT / "content/images" / f"{p['slug']}.jpg")
        else: cards.card(OUT / p["image"][1:], p["title"], SITE["sections"][p["section"]], p["section"], name)
    cards.card(OUT / "og/site.png", "Tech news, fixes and checked facts", "For readers in the US", "news", "search")
    nav = {k: n for k, n in SITE["sections"].items() if any(p["section"] == k for p in posts)}
    org = {"@type": "Organization", "@id": URL + "/#org", "name": SITE["name"], "url": URL + "/", "logo": {"@type": "ImageObject", "url": URL + "/icon-512.png", "width": 512, "height": 512}}
    ctx = dict(site=SITE, url=URL, year=datetime.now().year, nav=nav)
    def page(t, path, **k): put(path.lstrip("/") + ("" if path.endswith(".html") else "index.html"), env.get_template(t).render(path=path, **ctx, **k))
    by_slug = {p["slug"]: p["path"] for p in posts}  # scheduled stories get their key when they come out
    page("home.html", "/", posts=posts, keys=[(a, by_slug[b]) for a, b in SITE.get("keys", []) if b in by_slug], ld=ldjson({"@type": "WebSite", "@id": URL + "/#site", "name": SITE["name"], "url": URL + "/", "inLanguage": "en-US", "publisher": {"@id": org["@id"]}}, org))
    for key, name in nav.items():
        page("section.html", f"/{key}/", posts=[p for p in posts if p["section"] == key], name=name, text=SITE["section_text"][key], ld=ldjson(crumbs(("Home", "/"), (name, f"/{key}/"))))
    related = read_next(posts)
    for p in posts:
        story = {"@type": "NewsArticle" if p["section"] == "news" else "Article", "headline": p["title"], "description": p["description"], "image": picture(p), "datePublished": p["published"], "dateModified": p["updated"],
               "inLanguage": "en-US", "author": {"@type": "Organization", "name": SITE["name"], "url": URL + "/about/"}, "publisher": org, "mainEntityOfPage": URL + p["path"]}
        page("post.html", p["path"], p=p, image=p["image"], more=related[p["slug"]], ld=ldjson(story, crumbs(("Home", "/"), (SITE["sections"][p["section"]], f"/{p['section']}/"), (p["title"], p["path"]))))
    page("about.html", "/about/"); page("privacy.html", "/privacy/"); page("404.html", "/404.html", posts=posts, missing=True, noindex=True)
    if SITE["email"]: page("contact.html", "/contact/")
    put("site.webmanifest", json.dumps({"name": SITE["name"], "short_name": SITE["name"], "start_url": BASE + "/", "display": "browser", "background_color": "#e9ebee", "theme_color": "#e9ebee", "icons": [{"src": f"{BASE}/icon-{n}.png", "sizes": f"{n}x{n}", "type": "image/png"} for n in (192, 512)]}))
    put(SITE["indexnow_key"] + ".txt", SITE["indexnow_key"])
    x = html.escape
    newest = lambda ps: max(p["updated"] for p in ps)
    locs = [(URL + "/", newest(posts))] + [(f"{URL}/{k}/", newest([p for p in posts if p["section"] == k])) for k in nav] + [(URL + p["path"], p["updated"]) for p in posts]
    locs += [(f"{URL}/{k}/", None) for k in ("about", "privacy") + (("contact",) if SITE["email"] else ())]
    pics = {URL + p["path"]: f"<image:image><image:loc>{URL}{p['photo']['src']}-1600.jpg</image:loc></image:image>" for p in posts if p.get("photo")}
    put("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">' + "".join(f"<url><loc>{x(u)}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}{pics.get(u, '')}</url>" for u, d in locs) + "</urlset>")
    fresh = [p for p in posts if datetime.now(timezone.utc) - p["pub"] < timedelta(hours=48)]
    put("news-sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">' + "".join(
        f"<url><loc>{x(URL + p['path'])}</loc><news:news><news:publication><news:name>{x(SITE['name'])}</news:name><news:language>en</news:language></news:publication><news:publication_date>{p['published']}</news:publication_date><news:title>{x(p['title'])}</news:title></news:news></url>" for p in fresh) + "</urlset>")
    put("rss.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>{x(SITE["name"])}</title><link>{URL}/</link><atom:link href="{URL}/rss.xml" rel="self" type="application/rss+xml"/><language>en-us</language><description>{x(SITE["tagline"])}</description>' + "".join(
        f"<item><title>{x(p['title'])}</title><link>{x(URL + p['path'])}</link><guid>{x(URL + p['path'])}</guid><pubDate>{format_datetime(datetime.fromisoformat(p['published']))}</pubDate><description>{x(p['description'])}</description></item>" for p in posts[:30]) + "</channel></rss>")
    put("robots.txt", "User-agent: *\nDisallow: /\n" if SITE["demo"] else f"User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\nSitemap: {URL}/news-sitemap.xml\n")
    print(len(posts), "posts built")
if __name__ == "__main__": main()
