"""approve.py SLUG "Reviewer name"  -> moves a reviewed draft to posts"""
import json, sys
from datetime import datetime, timezone
from common import DRAFTS, POSTS, save
if len(sys.argv) != 3: sys.exit(__doc__)
p = DRAFTS / f"{sys.argv[1]}.json"; post = json.loads(p.read_text())
if post.get("problems"): sys.exit("Resolve and clear these first:\n- " + "\n- ".join(post["problems"]))
if not post.get("photo") and not post.get("art"): sys.exit("No cover photo yet: see photos.py (or set \"art\" to keep a drawing)")
post["published"] = post["updated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
post["reviewed_by"] = sys.argv[2]; save(POSTS, post); p.unlink(); print("published", post["slug"])
