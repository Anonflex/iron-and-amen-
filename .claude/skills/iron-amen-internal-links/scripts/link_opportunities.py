#!/usr/bin/env python3
"""Find internal-link opportunities and cannibalization risks across Iron & Amen posts.

    python3 .claude/skills/iron-amen-internal-links/scripts/link_opportunities.py            # all posts
    python3 .claude/skills/iron-amen-internal-links/scripts/link_opportunities.py <slug>     # focus on one post

Reports:
  1. Inbound opportunities: sentences in other posts/pages that mention the target post's
     primary or secondary keywords (or close variants) but don't link to it yet.
  2. Outbound opportunities: sentences in the target post that mention another post's keywords.
  3. Cannibalization: posts sharing a primary keyword, or with heavily overlapping keyword sets.
Nothing is edited. You choose the anchors and make the edits by hand.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import yaml


def _repo_root() -> Path:
    env = os.environ.get("IRON_AMEN_REPO")
    cands = [Path(env)] if env else []
    cwd = Path.cwd().resolve()
    cands += [cwd, *cwd.parents, *Path(__file__).resolve().parents]
    for c in cands:
        if (c / "_blog" / "config.json").exists():
            return c
    sys.exit("Can't find the iron-and-amen- repo; cd into it or set IRON_AMEN_REPO")


ROOT = _repo_root()


def load(folder):
    out = []
    for p in sorted((ROOT / "_blog" / folder).glob("*.md")):
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", p.read_text(encoding="utf-8"), re.S)
        meta, body = yaml.safe_load(m.group(1)), m.group(2)
        path = f"/blog/{meta['slug']}/" if folder == "posts" else meta["permalink"]
        kws = [meta.get("primary_keyword")] + list(meta.get("secondary_keywords") or [])
        out.append({"file": p, "path": path, "title": meta["title"], "body": body,
                    "primary": (meta.get("primary_keyword") or "").lower(),
                    "kws": [k.lower() for k in kws if k]})
    return out


def stems(phrase):
    # light normalization so "verses" matches "verse", "tracking" matches "track"
    words = re.findall(r"[a-z0-9]+", phrase.lower())
    return [re.sub(r"(ing|es|s)$", "", w) for w in words if w not in {"a", "an", "the", "for", "to", "of", "and", "how", "your"}]


def sentence_hits(body, phrase):
    st = stems(phrase)
    if len(st) < 2:
        return []
    hits = []
    for sent in re.split(r"(?<=[.!?])\s+|\n{2,}", body):
        if sent.lstrip().startswith(("#", ">", "|", "-  ")):
            continue
        low = [re.sub(r"(ing|es|s)$", "", w) for w in re.findall(r"[a-z0-9]+", sent.lower())]
        if all(s in low for s in st):
            hits.append(sent.strip())
    return hits


def links_in(body):
    return set(re.findall(r"\]\((/[^)#\s]+)", body))


def main():
    posts, pages = load("posts"), load("pages")
    focus = sys.argv[1] if len(sys.argv) > 1 else None
    targets = [p for p in posts if not focus or p["path"] == f"/blog/{focus}/"]
    if focus and not targets:
        sys.exit(f"no post with slug {focus}")
    for t in targets:
        print(f"\n=== {t['title']}  ({t['path']})")
        print("Inbound opportunities (other pages that could link here):")
        n = 0
        for o in posts + pages:
            if o is t or t["path"] in links_in(o["body"]):
                continue
            for kw in t["kws"]:
                for s in sentence_hits(o["body"], kw)[:1]:
                    print(f"  - {o['path']}  [{kw}]  “{s[:160]}”")
                    n += 1
                    break
        if not n:
            print("  none found by keyword match; consider the cluster hub and 1-2 related posts")
        print("Outbound opportunities (this post could link to):")
        n = 0
        mine = links_in(t["body"])
        for o in posts:
            if o is t or o["path"] in mine:
                continue
            for kw in o["kws"]:
                hits = sentence_hits(t["body"], kw)
                if hits:
                    print(f"  - {o['path']}  [{kw}]  “{hits[0][:160]}”")
                    n += 1
                    break
        if not n:
            print("  none")
    print("\n=== Cannibalization check")
    seen = {}
    clash = False
    for p in posts:
        if p["primary"] in seen:
            print(f"  ! same primary keyword '{p['primary']}': {seen[p['primary']]} and {p['path']}")
            clash = True
        seen.setdefault(p["primary"], p["path"])
    for i, a in enumerate(posts):
        for b in posts[i + 1:]:
            overlap = set(a["kws"]) & set(b["kws"])
            if len(overlap) >= 2:
                print(f"  ? overlapping keywords {sorted(overlap)}: {a['path']} and {b['path']}")
                clash = True
    if not clash:
        print("  no conflicts")


if __name__ == "__main__":
    main()
