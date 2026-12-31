"""Tell Bing and other IndexNow engines about stories changed in the last day. Google does not use IndexNow."""
from datetime import datetime, timezone, timedelta
import requests
from common import SITE, POSTS, load, live
def main():
    if SITE["demo"]: return print("site is closed to search engines, nothing sent")
    url, key = SITE["url"].rstrip("/"), SITE["indexnow_key"]
    new = [f"{url}/{p['section']}/{p['slug']}/" for p in live(load(POSTS)) if datetime.now(timezone.utc) - datetime.fromisoformat(p["updated"]) < timedelta(days=1)]
    if not new: return print("nothing new")
    r = requests.post("https://api.indexnow.org/indexnow", timeout=30, json={"host": url.split("/")[2], "key": key, "keyLocation": f"{url}/{key}.txt", "urlList": new + [url + "/"]})
    print(r.status_code, len(new), "stories sent")
if __name__ == "__main__": main()
