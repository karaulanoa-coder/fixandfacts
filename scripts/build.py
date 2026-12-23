import html, json, re, shutil
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
import markdown
from jinja2 import Environment, FileSystemLoader
from common import ROOT, SITE, POSTS, DATA, load
OUT, URL = ROOT / "dist", SITE["url"].rstrip("/")
BASE = "/" + URL.split("/", 3)[3] if URL.count("/") > 2 else ""  # e.g. /fixandfacts on github.io
env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True)

def md(s):
    s = re.sub(r"\]\((?!https://|/)[^)]*\)", "](/)", s.replace("<", "&lt;"))
    return markdown.markdown(s, extensions=["tables"]).replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")

def put(path, text):
    p = OUT / path; p.parent.mkdir(parents=True, exist_ok=True)
    if BASE and path.endswith(".html"): text = re.sub(r'href="/(?!/)', f'href="{BASE}/', text)
    p.write_text(text)

def main():
    shutil.rmtree(OUT, ignore_errors=True); shutil.copytree(ROOT / "static", OUT / "static")
    posts = sorted(load(POSTS), key=lambda p: p["published"], reverse=True)
    for p in posts:
        p["date"] = datetime.fromisoformat(p["updated"]); p["path"] = f"/{p['section']}/{p['slug']}/"; p["html"] = md(p["body"])
        p["mins"] = max(1, round(len(p["body"].split()) / 220))
    board = json.loads((DATA / "board.json").read_text()) if (DATA / "board.json").exists() else None
    ctx = dict(site=SITE, url=URL, year=datetime.now().year)
    def page(t, path, **k): put(path.lstrip("/") + "index.html", env.get_template(t).render(path=path, **ctx, **k))
    page("home.html", "/", posts=posts, board=board, by_slug={p["slug"]: p for p in posts})
    for key, name in SITE["sections"].items(): page("section.html", f"/{key}/", posts=[p for p in posts if p["section"] == key], name=name, key=key)
    for p in posts:
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": p["title"], "description": p["description"], "datePublished": p["published"], "dateModified": p["updated"],
              "author": {"@type": "Organization", "name": SITE["name"], "url": URL + "/about/"}, "publisher": {"@type": "Organization", "name": SITE["name"]}, "mainEntityOfPage": URL + p["path"]}
        page("post.html", p["path"], p=p, ld=json.dumps(ld).replace("<", "\\u003c"), more=[x for x in posts if x is not p][:3])
    page("about.html", "/about/")
    x = html.escape
    locs = [(URL + "/", None), (URL + "/about/", None)] + [(f"{URL}/{k}/", None) for k in SITE["sections"] if any(p["section"] == k for p in posts)] + [(URL + p["path"], p["updated"]) for p in posts]
    put("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{x(u)}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>" for u, d in locs) + "</urlset>")
    fresh = [p for p in posts if datetime.now(timezone.utc) - datetime.fromisoformat(p["published"]) < timedelta(hours=48)]
    put("news-sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">' + "".join(
        f"<url><loc>{x(URL + p['path'])}</loc><news:news><news:publication><news:name>{x(SITE['name'])}</news:name><news:language>en</news:language></news:publication><news:publication_date>{p['published']}</news:publication_date><news:title>{x(p['title'])}</news:title></news:news></url>" for p in fresh) + "</urlset>")
    put("rss.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{x(SITE["name"])}</title><link>{URL}/</link><description>{x(SITE["tagline"])}</description>' + "".join(
        f"<item><title>{x(p['title'])}</title><link>{x(URL + p['path'])}</link><guid>{x(URL + p['path'])}</guid><pubDate>{format_datetime(datetime.fromisoformat(p['published']))}</pubDate><description>{x(p['description'])}</description></item>" for p in posts[:30]) + "</channel></rss>")
    put("robots.txt", "User-agent: *\nDisallow: /\n" if SITE["demo"] else f"User-agent: *\nAllow: /\nSitemap: {URL}/sitemap.xml\nSitemap: {URL}/news-sitemap.xml\n")
    print(len(posts), "posts built")
if __name__ == "__main__": main()
