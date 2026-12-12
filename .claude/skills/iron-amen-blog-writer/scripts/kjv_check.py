#!/usr/bin/env python3
"""Check every King James quotation in a post against the KJV text.

Finds two patterns in Markdown:
  1. Blockquotes whose last line is "> — Book ch:v" (or ch:v–v)
  2. Inline quotes followed by a reference: "text" (Book ch:v)

Each quoted string (fragments and "..." allowed) must appear in the passage,
compared without punctuation, case, spacing or the KJV's italic brackets.

Usage: python3 .claude/skills/iron-amen-blog-writer/scripts/kjv_check.py _blog/posts/*.md
Needs: pip install pythonbible pythonbible-kjv
Exit code 1 if any quotation does not match.
"""
import re
import sys
from pathlib import Path

try:
    import pythonbible as bible
except ImportError:
    sys.exit("pip install pythonbible pythonbible-kjv --break-system-packages")

REF = r"((?:[1-3] )?[A-Z][a-z]+(?: of [A-Z][a-z]+)? \d+:\d+(?:[–-]\d+)?)"


def norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'")
    s = re.sub(r"[\[\]]", "", s)
    return re.sub(r"[^a-z]", "", s.lower())


def passage(ref: str) -> str:
    ref = ref.replace("–", "-")
    refs = bible.get_references(ref)
    if not refs:
        raise ValueError(f"unparseable reference {ref}")
    ids = bible.convert_references_to_verse_ids(refs)
    return " ".join(bible.get_verse_text(i, version=bible.Version.KING_JAMES) for i in ids)


def quotes(md: str):
    # blockquotes
    for block in re.findall(r"((?:^>.*\n?)+)", md, re.M):
        lines = [l[1:].strip() for l in block.strip().splitlines()]
        if lines and re.match(r"^[—-]+\s*" + REF + r"\s*$", lines[-1]):
            ref = re.match(r"^[—-]+\s*" + REF, lines[-1]).group(1)
            yield " ".join(lines[:-1]), ref
    # inline: "..." (Ref) or “...” (Ref, KJV)
    for m in re.finditer(r"[\"“]([^\"”]{12,}?)[\"”][,.]?\s*\(" + REF, md):
        yield m.group(1), m.group(2)


def check(path: Path):
    md = path.read_text(encoding="utf-8")
    md = re.sub(r"^---\n.*?\n---\n", lambda m: m.group(0), md, flags=re.S)
    bad = ok = 0
    for text, ref in quotes(md):
        try:
            src = norm(passage(ref))
        except Exception as e:  # noqa: BLE001
            print(f"  ? {ref}: {e}")
            bad += 1
            continue
        parts = [p for p in re.split(r"\.\.\.|…", text) if norm(p)]
        miss = [p for p in parts if norm(p) not in src]
        if miss:
            bad += 1
            print(f"  ✗ {ref}: not found in KJV text -> {miss[0][:90]!r}")
        else:
            ok += 1
    print(f"{path.name}: {ok} verified, {bad} problems")
    return bad


if __name__ == "__main__":
    files = [Path(a) for a in sys.argv[1:]] or sorted(Path("_blog/posts").glob("*.md"))
    total = sum(check(f) for f in files)
    sys.exit(1 if total else 0)
