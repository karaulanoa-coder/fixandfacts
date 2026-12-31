import json, os, re
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SITE = json.loads((ROOT / "site.json").read_text())
DRAFTS, POSTS, DATA = ROOT / "content/drafts", ROOT / "content/posts", ROOT / "data"
UA = {"User-Agent": "Mozilla/5.0 (compatible; NewsDeskBot/0.1)"}
STOP = set("a an the of to in on for and or with is are was be at by from as it its this that how what why when who new now your you will can has have after over into more than up out not about".split())

def words(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP and len(w) > 1]

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:70].strip("-")

def load(folder):
    return [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))]

def live(posts, now=None):
    """Stories whose publication time has come. PREVIEW=1 shows scheduled ones too (local check only)."""
    now = now or datetime.now(timezone.utc)
    return [p for p in posts if os.environ.get("PREVIEW") or datetime.fromisoformat(p["published"]) <= now]

def save(folder, post):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{post['slug']}.json").write_text(json.dumps(post, ensure_ascii=False, indent=2) + "\n")
