#!/usr/bin/env python3
"""Budget-guarded DataForSEO client for Iron & Amen keyword research.

Credentials come ONLY from environment variables, never from files in the repo:
    export DATAFORSEO_LOGIN=...      DATAFORSEO_PASSWORD=...
Optional:
    DATAFORSEO_MAX_USD   total spend allowed across all runs (default 1.00 = the free trial credit)

Every response is cached in _seo/cache/ (default 30 days) and every paid call is
written to _seo/api_ledger.csv with the cost DataForSEO reports. A call that would
push recorded spend past DATAFORSEO_MAX_USD is refused unless --allow-spend is given,
and --allow-spend must only be used after the user has approved the extra cost.

Commands (US English by default):
    balance                              account balance (free call)
    overview KW [KW ...]                 volume, KD, CPC, intent; merges into _seo/keywords.csv
    overview --from-csv [--limit N]      same, for keywords in keywords.csv that have no volume yet
    ideas SEED [--limit 100]             keyword ideas for a seed (adds new rows to keywords.csv)
    serp KW [--depth 10]                 live Google top results for a keyword
    ranked DOMAIN [--limit 100]          keywords a competitor domain ranks for
    --dry-run                            print the request and estimated cost, send nothing

Network note: the cloud workspace may block api.dataforseo.com. Either allow the host
(claude.ai Settings > Capabilities) or use the DataForSEO MCP connector instead and
record its results with `import-json`.
    import-json FILE                     merge a saved keyword_overview-style JSON into keywords.csv
"""
from __future__ import annotations

import argparse
import base64
import csv
import datetime as dt
import hashlib
import json
import math
import os
import sys
import time
import urllib.request
from pathlib import Path

def _repo_root() -> Path:
    """Find the Iron & Amen repo: $IRON_AMEN_REPO, else the current folder or a parent holding _blog/config.json."""
    env = os.environ.get("IRON_AMEN_REPO")
    cands = [Path(env)] if env else []
    cwd = Path.cwd().resolve()
    cands += [cwd, *cwd.parents, Path(__file__).resolve().parent, *Path(__file__).resolve().parents]
    for c in cands:
        if (c / "_blog" / "config.json").exists():
            return c
    sys.exit("Can't find the iron-and-amen- repo. cd into it or set IRON_AMEN_REPO=/path/to/iron-and-amen-")


ROOT = _repo_root()
SEO = ROOT / "_seo"
CACHE = SEO / "cache"
LEDGER = SEO / "api_ledger.csv"
KW = SEO / "keywords.csv"
API = "https://api.dataforseo.com/v3"
LOC, LANG = 2840, "en"  # United States, English
CACHE_DAYS = 30

# Conservative estimates used only for the pre-flight budget check.
# The ledger records the cost DataForSEO actually reports.
EST = {
    "dataforseo_labs/google/keyword_overview/live": lambda n: 0.01 + 0.0001 * n,
    "dataforseo_labs/google/keyword_ideas/live": lambda n: 0.01 + 0.0001 * n,
    "dataforseo_labs/google/ranked_keywords/live": lambda n: 0.01 + 0.0001 * n,
    "serp/google/organic/live/advanced": lambda n: 0.002 * max(1, math.ceil(n / 10)),
}


def spent() -> float:
    if not LEDGER.exists():
        return 0.0
    with LEDGER.open() as f:
        return sum(float(r.get("cost_usd") or 0) for r in csv.DictReader(f))


def ledger(endpoint, items, cost, key, note=""):
    new = not LEDGER.exists()
    with LEDGER.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["timestamp", "api", "endpoint", "items", "cost_usd", "cache_key", "note"])
        w.writerow([dt.datetime.now().astimezone().isoformat(timespec="seconds"), "dataforseo", endpoint, items, f"{cost:.4f}", key, note])


def auth():
    login, pw = os.environ.get("DATAFORSEO_LOGIN"), os.environ.get("DATAFORSEO_PASSWORD")
    if not login or not pw:
        sys.exit("Set DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD in the environment (never in a file in this repo).")
    return "Basic " + base64.b64encode(f"{login}:{pw}".encode()).decode()


def call(endpoint: str, payload: list | None, items: int, args) -> dict:
    body = json.dumps(payload).encode() if payload is not None else None
    key = hashlib.sha256((endpoint + (body or b"").decode()).encode()).hexdigest()[:16]
    cf = CACHE / f"{key}.json"
    if cf.exists() and time.time() - cf.stat().st_mtime < CACHE_DAYS * 86400 and not args.refresh:
        print(f"(cache hit {cf.name})", file=sys.stderr)
        return json.loads(cf.read_text())
    est = EST.get(endpoint, lambda n: 0.0)(items)
    cap = float(os.environ.get("DATAFORSEO_MAX_USD", "1.00"))
    so_far = spent()
    print(f"{endpoint}: ~${est:.4f} estimated; ${so_far:.4f} recorded so far; cap ${cap:.2f}", file=sys.stderr)
    if args.dry_run:
        print(json.dumps(payload, indent=1))
        sys.exit(0)
    if est and so_far + est > cap and not args.allow_spend:
        sys.exit("REFUSED: this would exceed DATAFORSEO_MAX_USD. Ask the user before raising the cap or using --allow-spend.")
    req = urllib.request.Request(API + "/" + endpoint, data=body, method="POST" if body else "GET",
                                 headers={"Authorization": auth(), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read())
    if data.get("status_code") != 20000:
        sys.exit(f"DataForSEO error {data.get('status_code')}: {data.get('status_message')}")
    for t in data.get("tasks", []):
        if t.get("status_code") != 20000:
            print(f"task error {t.get('status_code')}: {t.get('status_message')}", file=sys.stderr)
    CACHE.mkdir(parents=True, exist_ok=True)
    cf.write_text(json.dumps(data))
    if body:
        ledger(endpoint, items, float(data.get("cost") or 0), key)
    return data


def items_of(data):
    for t in data.get("tasks", []):
        for res in t.get("result") or []:
            for it in res.get("items") or []:
                yield it


# ---------------------------------------------------------------- keywords.csv

def load_kw():
    with KW.open() as f:
        return list(csv.DictReader(f))


def save_kw(rows):
    cols = list(rows[0].keys())
    with KW.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def score(r):
    try:
        vol, kd = float(r["search_volume"]), float(r["keyword_difficulty"])
    except (ValueError, TypeError):
        return r["opportunity_score"], r["score_basis"]
    demand = min(100.0, 25 * math.log10(vol + 1))
    ease = 100 - kd
    rel = float(r["relevance_1to5"] or 3) * 20
    conv = float(r["conversion_1to5"] or 3) * 20
    if r.get("serp_weakness_1to5"):
        weak = float(r["serp_weakness_1to5"]) * 20
        s = 0.30 * demand + 0.25 * ease + 0.20 * rel + 0.15 * conv + 0.10 * weak
        basis = "full"
    else:
        s = (0.30 * demand + 0.25 * ease + 0.20 * rel + 0.15 * conv) / 0.90
        basis = "no SERP check yet"
    return str(round(s)), basis


def merge(items, source_note):
    rows = load_kw()
    by = {r["keyword"].lower(): r for r in rows}
    today = dt.date.today().isoformat()
    added = updated = 0
    for it in items:
        kw = (it.get("keyword") or (it.get("keyword_data") or {}).get("keyword") or "").lower()
        if not kw:
            continue
        info = it.get("keyword_info") or (it.get("keyword_data") or {}).get("keyword_info") or {}
        props = it.get("keyword_properties") or (it.get("keyword_data") or {}).get("keyword_properties") or {}
        intent = (it.get("search_intent_info") or (it.get("keyword_data") or {}).get("search_intent_info") or {}).get("main_intent")
        r = by.get(kw)
        if r is None:
            r = {k: "" for k in rows[0].keys()}
            r.update(keyword=kw, cluster="unassigned", source=source_note, relevance_1to5="", conversion_1to5="")
            rows.append(r)
            by[kw] = r
            added += 1
        else:
            updated += 1
        if info.get("search_volume") is not None:
            r["search_volume"] = info["search_volume"]
        if props.get("keyword_difficulty") is not None:
            r["keyword_difficulty"] = props["keyword_difficulty"]
        if info.get("cpc") is not None:
            r["cpc_usd"] = info["cpc"]
        if info.get("competition_level"):
            r["competition"] = info["competition_level"]
        if intent:
            r["search_intent"] = intent
        r["metrics_source"] = "DataForSEO Labs (Google, US, en)"
        r["last_checked"] = today
        r["opportunity_score"], r["score_basis"] = score(r)
    save_kw(rows)
    print(f"keywords.csv: {updated} updated, {added} added")


# ---------------------------------------------------------------- commands

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--depth", type=int, default=10)
    ap.add_argument("--from-csv", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--refresh", action="store_true", help="ignore cache")
    ap.add_argument("--allow-spend", action="store_true", help="only with the user's explicit approval")
    a = ap.parse_args()

    if a.cmd == "balance":
        d = call("appendix/user_data", None, 0, a)
        money = d["tasks"][0]["result"][0].get("money", {})
        print(json.dumps(money, indent=1))
        print(f"Recorded spend in ledger: ${spent():.4f}")
    elif a.cmd == "overview":
        kws = a.args
        if a.from_csv:
            kws = [r["keyword"] for r in load_kw() if not r["search_volume"]][: a.limit]
        if not kws:
            sys.exit("no keywords")
        for i in range(0, len(kws), 700):
            batch = kws[i:i + 700]
            d = call("dataforseo_labs/google/keyword_overview/live",
                     [{"keywords": batch, "location_code": LOC, "language_code": LANG, "include_serp_info": True}], len(batch), a)
            merge(items_of(d), "dataforseo overview")
    elif a.cmd == "ideas":
        d = call("dataforseo_labs/google/keyword_ideas/live",
                 [{"keywords": a.args, "location_code": LOC, "language_code": LANG, "limit": a.limit,
                   "filters": [["keyword_info.search_volume", ">", 0]], "order_by": ["keyword_info.search_volume,desc"]}], a.limit, a)
        merge(items_of(d), "dataforseo ideas: " + ",".join(a.args))
    elif a.cmd == "serp":
        d = call("serp/google/organic/live/advanced",
                 [{"keyword": a.args[0], "location_code": LOC, "language_code": LANG, "depth": a.depth}], a.depth, a)
        for it in items_of(d):
            if it.get("type") == "organic":
                print(f'{it.get("rank_absolute"):>3}  {it.get("domain"):<35} {it.get("title")}')
            elif it.get("type"):
                print(f'     [{it["type"]}]')
    elif a.cmd == "ranked":
        d = call("dataforseo_labs/google/ranked_keywords/live",
                 [{"target": a.args[0], "location_code": LOC, "language_code": LANG, "limit": a.limit,
                   "order_by": ["keyword_data.keyword_info.search_volume,desc"]}], a.limit, a)
        out = SEO / "competitors" / f"{a.args[0]}.csv"
        out.parent.mkdir(exist_ok=True)
        with out.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["keyword", "search_volume", "keyword_difficulty", "rank", "url"])
            for it in items_of(d):
                kd = it.get("keyword_data", {})
                se = (it.get("ranked_serp_element") or {}).get("serp_item", {})
                w.writerow([kd.get("keyword"), kd.get("keyword_info", {}).get("search_volume"),
                            kd.get("keyword_properties", {}).get("keyword_difficulty"), se.get("rank_absolute"), se.get("url")])
        print(f"wrote {out}")
    elif a.cmd == "import-json":
        data = json.loads(Path(a.args[0]).read_text())
        its = list(items_of(data)) if isinstance(data, dict) and "tasks" in data else (data if isinstance(data, list) else [])
        merge(its, "dataforseo mcp import")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
