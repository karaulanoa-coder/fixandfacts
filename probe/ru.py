import requests,re
from concurrent.futures import ThreadPoolExecutor
F="""Pravo publication|http://publication.pravo.gov.ru/api/rss?pageSize=20
Pravo API|http://publication.pravo.gov.ru/api/Documents?PageSize=5&Index=1
Regulation|https://regulation.gov.ru/api/public/Rss/
Gov news|http://government.ru/all/rss/
Kremlin acts|http://kremlin.ru/acts/news/feed
CBR news|https://www.cbr.ru/rss/RssNews
CBR press|https://www.cbr.ru/rss/RssPress
FNS|https://www.nalog.gov.ru/rn77/news/rss/
SFR|https://sfr.gov.ru/press_center/news/rss/
Duma|http://duma.gov.ru/news/rss/
Rosstandart|https://www.rst.gov.ru/portal/gost/home/presscenter/news/rss
TASS|https://tass.ru/rss/v2.xml
Interfax|https://www.interfax.ru/rss.asp
RIA|https://ria.ru/export/rss2/index.xml
RBC|https://rssexport.rbc.ru/rbcnews/news/30/full.rss
Steam news|https://store.steampowered.com/feeds/news.xml
Steam top|https://api.steampowered.com/ISteamChartsService/GetGamesByConcurrentPlayers/v1/
Epic free|https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=ru&country=RU
UKGC|https://www.gamblingcommission.gov.uk/rss/news
MGA|https://www.mga.org.mt/feed/
NHTSA recalls|https://data.transportation.gov/resource/6axg-epim.json?$limit=2&$order=report_received_date%20DESC
openFDA food|https://api.fda.gov/food/enforcement.json?sort=report_date:desc&limit=1
FDA recalls|https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/recalls/rss.xml
USCIS|https://www.uscis.gov/news/rss-feed/59144
EU press|https://ec.europa.eu/commission/presscorner/api/rss?language=en
Trends RU|https://trends.google.com/trending/rss?geo=RU
Trends DE|https://trends.google.com/trending/rss?geo=DE
Trends KZ|https://trends.google.com/trending/rss?geo=KZ"""
def go(l):
    n,u=l.split("|",1)
    try:
        r=requests.get(u,headers={"User-Agent":"Mozilla/5.0 (compatible; NewsDeskBot/0.1)"},timeout=20); r.encoding=r.apparent_encoding if "charset" not in r.headers.get("content-type","") else r.encoding; s=r.text
        t=[re.sub(r"<!\[CDATA\[|\]\]>","",x).strip()[:80] for x in re.findall(r"<title[^>]*>(.*?)</title>",s,re.S)[1:5]]; d=re.findall(r"<(?:pubDate|updated|published)>([^<]+)",s)[:2]
        return f"{n} | {r.status_code} | {len(s)//1000}k | {d} | {t or s[:200]!r}"
    except Exception as e: return f"{n} | ERR {type(e).__name__}"
with ThreadPoolExecutor(10) as p:
    for x in p.map(go,F.splitlines()): print("PROBE",x.replace("\n"," "))
