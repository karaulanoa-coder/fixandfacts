"""Checks that need no AI. An empty list means the draft may go to review."""
import re
from common import SITE
CLICHES = ["delve", "game-changer", "in today's fast-paced", "it's important to note", "revolutioniz", "unleash", "ever-evolving", "in conclusion", "testament to", "buckle up"]
norm = lambda s: re.sub(r"\W+", " ", s.lower()).strip()
domain = lambda u: u.split("/")[2].removeprefix("www.")

def check(post, texts):
    """texts: {source url: plain text of that page}"""
    bad, body = [], post["body"]
    everything = " ".join(texts.values())
    if post["section"] not in SITE["sections"]: bad.append(f"unknown section {post['section']}")
    if not 25 <= len(post["title"]) <= 75: bad.append(f"title is {len(post['title'])} characters, need 25-75")
    if not 90 <= len(post["description"]) <= 165: bad.append(f"description is {len(post['description'])} characters, need 90-165")
    if len(body.split()) < 250: bad.append(f"body is {len(body.split())} words, need 250+")
    if not re.search(r"^## \S", body, re.M) or re.search(r"\S[ \t]+#{2,3} ", body): bad.append("subheadings must stand on their own lines (## Heading, blank line around it)")
    if len({domain(u) for u in texts}) < 2: bad.append("fewer than two independent sources")
    if not post.get("added_value"): bad.append("does not say what it adds over the sources")
    if len(post.get("facts", [])) < 3: bad.append("fewer than three facts with evidence")
    for f in post.get("facts", []):
        q = norm(f.get("quote", ""))
        if len(q.split()) < 4 or q not in norm(texts.get(f.get("url"), "")): bad.append(f"no evidence in source: {f.get('claim', '')[:90]}")
    known = set(re.findall(r"\d+(?:[.,]\d+)*", everything))
    prose = re.sub(r"\]\([^)]*\)|^\s*\d+\.\s", " ", body, flags=re.M)
    for n in sorted(set(re.findall(r"\d+(?:[.,]\d+)*", prose + " " + post["title"] + " " + post["description"])) - known):
        bad.append(f"number not in sources: {n}")
    bw, sw = norm(body).split(), norm(everything)
    if any(" ".join(bw[i:i + 12]) in sw for i in range(len(bw) - 11)): bad.append("copies 12+ words in a row from a source")
    bad += [f"cliche: {c}" for c in CLICHES if c in body.lower()]
    return bad
