"""Find topics: Google Trends RSS + tech feeds -> data/topics.json"""
import json, re, sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
import requests
from common import SITE, DATA, DRAFTS, POSTS, UA, words, load

HT = "{https://trends.google.com/trending/rss}"
TECH = set("ai chatgpt openai gemini claude anthropic copilot nvidia amd intel apple iphone ipad mac ios android google pixel samsung galaxy microsoft windows xbox playstation ps5 nintendo switch steam meta whatsapp instagram tiktok youtube netflix outage verizon tmobile att hacker breach malware app chip gpu laptop tesla robot starlink nintendo roblox sony lg oled tv wifi vpn password phone tablet headphones earbuds browser chrome email cloud data cyber charger battery laptops chargers batteries scooter ebike".split())
# Topics a small automated newsroom should not touch.
SKIP = re.compile(r"\b(dies|died|dead|death|killed|shooting|shot|suicide|murder|arrest\w*|rape|election|vaccine|covid|cancer|stock|stocks|shares|price target|nude|casino|betting|deal|deals|lowest price|movie|trailer|box office)\b|\$\d+ off", re.I)
INTENT = {r"\b(down|outage|not working)\b": 3, r"\b(settlement|refund|scam|breach|recall)\b": 3,
          r"\b(vs|versus|compared|best)\b": 2, r"\b(how to|fix|update|features|release date)\b": 2}

def when(s):
    try: d = parsedate_to_datetime(s)
    except Exception:
        try: d = datetime.fromisoformat((s or "").replace("Z", "+00:00"))
        except ValueError: return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)

def parse_trends(xml):
    out = []
    for it in ET.fromstring(xml).iter("item"):
        vol = int(re.sub(r"\D", "", it.findtext(HT + "approx_traffic") or "0") or 0)
        news = [{"title": n.findtext(HT + "news_item_title") or "", "url": n.findtext(HT + "news_item_url") or ""}
                for n in it.iter(HT + "news_item")]
        out.append({"title": it.findtext("title") or "", "volume": vol, "items": news})
    return out

def parse_feed(xml, now=None, hours=36):
    now = now or datetime.now(timezone.utc)
    A, out = "{http://www.w3.org/2005/Atom}", []
    root = ET.fromstring(xml)
    for it in list(root.iter("item")) + list(root.iter(A + "entry")):
        atom = it.tag.startswith(A)
        title = it.findtext(A + "title" if atom else "title") or ""
        link = (it.find(A + "link").get("href") if atom and it.find(A + "link") is not None else it.findtext("link")) or ""
        d = when(it.findtext(A + "published") or it.findtext(A + "updated") if atom else it.findtext("pubDate"))
        if title and link.strip().startswith("http") and d and now - d < timedelta(hours=hours):
            out.append({"title": title.strip(), "url": link.strip()})
    return out

# Official records come out before the press writes them up, so one of them is enough for a story.
CONTACT = {"User-Agent": f"FixAndFacts/1.0 {SITE['email']}"}  # the SEC asks bots to say who they are

def official_feed(name, xml, now=None):
    out = []
    for i in parse_feed(xml, now, hours=60):
        if name == "Chrome" and i["title"] != "Stable Channel Update for Desktop": continue
        out.append({"title": f"{name}: {i['title']}", "url": i["url"], "official": True})
    return out

def sec_breaches(data):
    """8-K filings with item 1.05: a public company must report a material cyberattack there."""
    out = []
    for h in data["hits"]["hits"]:
        s, (acc, doc) = h["_source"], h["_id"].split(":")
        if "1.05" not in (s.get("items") or []) or not s["display_names"]: continue
        company = re.sub(r"\s*\(.*", "", s["display_names"][0]).strip()
        out.append({"title": f"Data breach reported to the SEC: {company}", "official": True,
                    "url": f"https://www.sec.gov/Archives/edgar/data/{int(s['ciks'][0])}/{acc.replace('-', '')}/{doc}"})
    return out

def recalls(data):
    return [{"title": f"Recall: {r['Products'][0]['Name']}", "url": r["URL"], "official": True} for r in data if r.get("Products") and r.get("URL")]

def cluster(items):
    groups = []
    for it in items:
        w = set(words(it["title"]))
        for g in groups:
            if len(w & g["words"]) >= 3: 
                if it["url"] not in [x["url"] for x in g["items"]]: g["items"].append(it)
                break
        else: groups.append({"title": it["title"], "words": w, "items": [it], "volume": 0})
    return groups

HACK = re.compile(r"\b(breach\w*|hack\w*|stole\w*|cyber\w*|ransomware|leak\w*)\b", re.I)
KNOWN_AS = {"alphabet": "google", "meta": "facebook"}

def join_filings(groups):
    """Put a company's SEC filing first in the group that already covers the same attack."""
    for f in [g for g in groups if g["title"].startswith("Data breach reported to the SEC: ")]:
        name = words(f["title"].split(": ", 1)[1])[0]
        for g in groups:
            if g is not f and {name, KNOWN_AS.get(name, name)} & g["words"] and HACK.search(g["title"]):
                g["items"] = f["items"] + g["items"]; groups.remove(f); break
    return groups

def rank(trends, items, covered):
    groups = join_filings(cluster(items))
    for t in trends:
        w = set(words(t["title"]))
        hit = next((g for g in groups if w and w <= g["words"]), None)
        if hit: hit["volume"] = max(hit["volume"], t["volume"])
        elif w & TECH: groups.append({"title": t["title"], "words": w, "items": [i for i in t["items"] if i["url"]], "volume": t["volume"]})
    out = []
    for g in groups:
        text = " ".join([g["title"]] + [i["title"] for i in g["items"]])
        scam_alert = text.startswith("FTC consumer alert") and re.search(r"\bscam", text, re.I)
        if not g["words"] & TECH and not scam_alert: continue
        if SKIP.search(text) or any(len(g["words"] & set(words(c))) >= 4 for c in covered): continue
        domains = {i["url"].split("/")[2].removeprefix("www.") for i in g["items"]}
        score = 2 * len(domains) + sum(v for k, v in INTENT.items() if re.search(k, text, re.I)) + min(len(str(g["volume"])) - 1, 6)
        official = any(i.get("official") for i in g["items"])
        score += 4 * official
        out.append({"title": g["title"], "score": score, "volume": g["volume"], "domains": len(domains), "official": official, "sources": g["items"][:4]})
    return sorted(out, key=lambda x: -x["score"])

def main():
    trends, items, errors = [], [], []
    def get(u, headers=UA):
        r = requests.get(u, headers=headers, timeout=25); r.raise_for_status(); return r.content
    for geo in SITE["geos"]:
        try: trends += parse_trends(get(f"https://trends.google.com/trending/rss?geo={geo}"))
        except Exception as e: errors.append(f"trends {geo}: {e}")
    for f in SITE["feeds"]:
        try: items += parse_feed(get(f))
        except Exception as e: errors.append(f"{f}: {e}")
    today = datetime.now(timezone.utc).date()
    since = today - timedelta(days=3)
    sec = f"https://efts.sec.gov/LATEST/search-index?q=%22Material+Cybersecurity+Incidents%22&forms=8-K&startdt={since}&enddt={today}"
    jobs = [(n, u, lambda b, n=n: official_feed(n, b)) for n, u in SITE["official"].items()] + [
        ("SEC", sec, lambda b: sec_breaches(json.loads(b))),
        ("CPSC", f"https://www.saferproducts.gov/RestWebServices/Recall?format=json&RecallDateStart={since}", lambda b: recalls(json.loads(b)))]
    for n, u, parse in jobs:
        try:
            got = parse(get(u, CONTACT)); items += got; print(f"official {n}: {len(got)}")
        except Exception as e: errors.append(f"official {n}: {e}")
    print(*errors, sep="\n", file=sys.stderr)
    if not items and not trends: sys.exit("No source answered; topics.json left as it was")
    covered = [p["title"] for p in load(DRAFTS) + load(POSTS)]
    topics = rank(trends, items, covered)
    (DATA / "topics.json").write_text(json.dumps(topics[:30], ensure_ascii=False, indent=2))
    for t in topics[:10]: print(t["score"], t["domains"], "official" if t["official"] else "-", t["title"])

if __name__ == "__main__": main()
