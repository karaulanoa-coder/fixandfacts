"""approve.py SLUG "Reviewer name" [2027-01-04T05:30:00+00:00]  -> moves a reviewed draft to posts; a future time schedules it"""
import json, sys
from datetime import datetime, timezone
from common import DRAFTS, POSTS, save
if len(sys.argv) not in (3, 4): sys.exit(__doc__)
p = DRAFTS / f"{sys.argv[1]}.json"; post = json.loads(p.read_text())
if post.get("problems"): sys.exit("Resolve and clear these first:\n- " + "\n- ".join(post["problems"]))
if not post.get("photo") and not post.get("art"): sys.exit("No cover photo yet: see photos.py (or set \"art\" to keep a drawing)")
when = datetime.fromisoformat(sys.argv[3]) if len(sys.argv) == 4 else datetime.now(timezone.utc)
if not when.tzinfo: sys.exit("Give the time with its zone, for example 2027-01-04T05:30:00+00:00")
post["published"] = post["updated"] = when.astimezone(timezone.utc).isoformat(timespec="seconds")
post["reviewed_by"] = sys.argv[2]; save(POSTS, post); p.unlink(); print("scheduled" if when > datetime.now(timezone.utc) else "published", post["slug"], post["published"])
