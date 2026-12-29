import sys, pathlib
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))
import collect, gate, write, build

RSS = '<rss xmlns:ht="https://trends.google.com/trending/rss"><channel>%s</channel></rss>'
def trend(t, v): return f'<item><title>{t}</title><ht:approx_traffic>{v}+</ht:approx_traffic><ht:news_item><ht:news_item_title>{t} news</ht:news_item_title><ht:news_item_url>https://a.com/1</ht:news_item_url></ht:news_item></item>'

def test_trends_keep_tech_only():
    t = collect.parse_trends(RSS % (trend("xbox outage", "100,000") + trend("ibuprofen", 200) + trend("nvidia stock", 500)))
    r = collect.rank(t, [], [])
    assert [x["title"] for x in r] == ["xbox outage"] and r[0]["volume"] == 100000

def test_cluster_counts_domains_and_skips_covered():
    items = [{"title": "Xbox network outage hits players", "url": "https://a.com/x"}, {"title": "Players hit by Xbox network outage", "url": "https://b.com/y"}]
    assert collect.rank([], items, [])[0]["domains"] == 2
    assert collect.rank([], items, ["Xbox network outage: players affected"]) == []

def test_feed_drops_old_news():
    now = datetime.now(timezone.utc)
    item = lambda d: f"<item><title>A</title><link>https://a.com/{d}</link><pubDate>{format_datetime(now - timedelta(hours=d))}</pubDate></item>"
    assert len(collect.parse_feed("<rss><channel>" + item(1) + item(90) + "</channel></rss>")) == 1

A = "The company said the service failed at 9 am and came back after 3 hours for most users. " * 12
B = "Engineers blamed a faulty update that reached 40 regions before it was stopped by staff. " * 12
TEXTS = {"https://a.com/1": A, "https://b.com/2": B}
def good():
    return {"title": "What happened in the service outage today", "section": "status", "added_value": "timeline",
        "description": "A short account of the outage, who was affected, what caused it and the steps to take if you still cannot sign in.",
        "body": "People could not sign in for about 3 hours.\n\n## What to do\n\n" + "Restart your app and try once more before changing any settings here. " * 25,
        "facts": [{"claim": "c1", "url": "https://a.com/1", "quote": "the service failed at 9 am"}, {"claim": "c2", "url": "https://a.com/1", "quote": "came back after 3 hours"},
                  {"claim": "c3", "url": "https://b.com/2", "quote": "faulty update that reached 40 regions"}]}

def test_gate_passes_good_draft(): assert gate.check(good(), TEXTS) == []
def test_gate_catches_invention():
    p = good(); p["body"] += " It cost 77 million."; p["facts"][0]["quote"] = "the chief executive resigned today"
    bad = " ".join(gate.check(p, TEXTS)); assert "77" in bad and "no evidence" in bad
def test_gate_catches_copying():
    p = good(); p["body"] += " " + A[:90]; assert any("copies" in b for b in gate.check(p, TEXTS))

def test_writer_repairs_once_and_needs_two_sources():
    answers = [good() | {"title": "Short"}, good()]
    topic = {"title": "outage", "volume": 5, "sources": [{"url": u, "title": "t"} for u in TEXTS]}
    d = write.draft(topic, fetch=TEXTS.get, model=lambda p: answers.pop(0))
    assert d["problems"] == [] and len(d["sources"]) == 2
    assert write.draft(topic | {"sources": topic["sources"][:1]}, fetch=TEXTS.get, model=None) is None

def test_markdown_is_safe():
    out = build.md("<script>x</script> [a](javascript:alert(1)) [b](https://ok.com)")
    assert "<script" not in out and "javascript" not in out and "https://ok.com" in out

def test_deals_and_films_are_skipped():
    f = lambda t: [{"title": t, "url": "https://a.com/1"}]
    for t in ["Pixel 10 is down to its lowest price ever", "Nintendo game is $20 off", "Werwulf is a nasty nightmare"]:
        assert collect.rank([], f(t), []) == []
    assert collect.rank([], f("FTC sues Roblox over child safety claims"), [])

def test_gate_catches_inline_headings():
    p = good(); p["body"] = p["body"].replace("\n\n", " ")
    assert any("subheadings" in b for b in gate.check(p, TEXTS))

def test_built_site_is_ready_for_search(tmp_path, monkeypatch):
    import json, re, xml.etree.ElementTree as ET
    monkeypatch.setattr(build, "OUT", tmp_path); build.main()
    for f in ["robots.txt", "404.html", "site.webmanifest", "favicon.ico", "apple-touch-icon.png", "og/site.png", "privacy/index.html"]: assert (tmp_path / f).exists(), f
    for f in ["sitemap.xml", "news-sitemap.xml", "rss.xml"]: ET.parse(tmp_path / f)
    pages = list(tmp_path.rglob("*.html")); titles = []
    for f in pages:
        h = f.read_text(); titles.append(re.search("<title>(.*?)</title>", h)[1])
        assert h.count("<h1") == 1, f
        for j in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h): json.loads(j)
        for link in re.findall(r'(?:href|src)="(/[^"#]*)"', h):
            target = tmp_path / link.removeprefix(build.BASE).lstrip("/")
            assert (target / "index.html").exists() or target.is_file(), f"{f}: {link}"
    assert len(titles) == len(set(titles))

def test_every_drawing_renders_and_stories_get_one():
    import art, cards
    for n in art.DRAW: assert cards.picture(n, "news", 320).getbbox(), n
    pick = lambda t, s="news": art.pick({"title": t, "section": s})
    assert {n for n, _ in art.RULES} | set(art.DEFAULT.values()) <= set(art.DRAW) and set(art.COLORS) == set(build.SITE["sections"])
    assert pick("ChatGPT gets a new voice") == "chat" and pick("Is Spotify down?") == "headphones" and pick("Something else", "money") == "warning"

def test_tech_politics_is_allowed_but_elections_are_not():
    f = lambda t: [{"title": t, "url": "https://a.com/1"}]
    assert collect.rank([], f("Senate questions SpaceX over Starlink limits in the war"), [])
    assert collect.rank([], f("Election ads flood YouTube"), []) == []

def test_photo_covers_are_free_to_reuse_and_credited():
    import photos
    c = lambda lic, **k: {"license": lic, "w": 2000, "h": 1300, "author": "A"} | k
    assert all(photos.usable(c(l)) for l in ["CC0", "Public domain", "CC BY 4.0", "CC BY-SA 3.0"])
    assert not any(photos.usable(c(l)) for l in ["CC BY-NC 2.0", "CC BY-ND 4.0", "Fair use", ""]) and not photos.usable(c("CC BY 4.0", author=""))
    for p in photos.load(photos.POSTS):
        if p.get("photo"): assert (photos.IMAGES / f"{p['slug']}.jpg").exists() and p["photo"]["alt"] and p["photo"]["page"].startswith("https://"), p["slug"]

def test_gate_catches_empty_headings_and_dead_links():
    p = good(); p["body"] += "\n\n## Conclusion\n\nSee [this](/news/nothing-here/)."
    bad = " ".join(gate.check(p, TEXTS)); assert "says nothing" in bad and "does not exist" in bad


def test_official_records_are_enough_on_their_own():
    sec = {"hits": {"hits": [{"_id": "0001-26-000002:d8k.htm", "_source": {"items": ["1.05", "9.01"], "ciks": ["0000012345"], "display_names": ["ACME CORP  (ACME)  (CIK 0000012345)"]}},
                             {"_id": "0001-26-000003:x.htm", "_source": {"items": ["8.01"], "ciks": ["1"], "display_names": ["Other"]}}]}}
    found = collect.sec_breaches(sec)
    assert found == [{"title": "Data breach reported to the SEC: ACME CORP", "official": True, "url": "https://www.sec.gov/Archives/edgar/data/12345/000126000002/d8k.htm"}]
    top = collect.rank([], found + [{"title": "Google update for Pixel phones", "url": "https://a.com/1"}], [])
    assert top[0]["official"] and not top[1]["official"]
    one = {k: v for k, v in TEXTS.items() if k == "https://a.com/1"}
    p = good(); p["facts"] = p["facts"][:2] + [{"claim": "c", "url": "https://a.com/1", "quote": "for most users the company said"}]
    assert any("two independent" in b for b in gate.check(p, one))
    assert not any("two independent" in b for b in gate.check(p | {"official": True}, one))
    topic = {"title": "t", "volume": 0, "sources": [{"url": "https://a.com/1", "title": "t", "official": True}]}
    assert write.draft(topic, fetch=TEXTS.get, model=lambda p: good())["official"] is True

def test_filing_joins_the_same_story():
    items = [{"title": "Google says a hacker stole code from two AI models", "url": "https://a.com/1"},
             {"title": "Data breach reported to the SEC: Alphabet Inc.", "url": "https://www.sec.gov/x", "official": True}]
    r = collect.rank([], items, [])
    assert len(r) == 1 and r[0]["official"] and r[0]["sources"][0]["url"] == "https://www.sec.gov/x"

def test_recalls_and_chrome_noise():
    assert collect.recalls([{"Products": [{"Name": "Power bank charger"}], "URL": "https://www.cpsc.gov/x"}, {"Products": []}])[0]["title"] == "Recall: Power bank charger"
    now = datetime.now(timezone.utc)
    item = lambda t: f"<item><title>{t}</title><link>https://a.com/x</link><pubDate>{format_datetime(now)}</pubDate></item>"
    xml = "<rss><channel>" + item("Dev Channel Update for ChromeOS") + item("Stable Channel Update for Desktop") + "</channel></rss>"
    assert len(collect.official_feed("Chrome", xml)) == 1
