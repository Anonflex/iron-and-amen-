#!/usr/bin/env python3
"""Build the SEO dashboard data and the monthly report from real data only.

Inputs (each optional; missing sources are reported as "not connected", never estimated):
  _blog/posts/*.md                    published / scheduled articles
  _seo/editorial_calendar.csv         upcoming slots
  _seo/keywords.csv                   keyword opportunities
  _seo/internal_links.csv, link_health.md
  _seo/api_ledger.csv                 API spend
  _seo/gsc/queries.csv, _seo/gsc/pages.csv
        Google Search Console > Performance > Export (CSV). Columns used:
        Top queries / Top pages, Clicks, Impressions, CTR, Position
  _seo/gsc/indexing.csv               optional: Pages report export (URL, status)
  _seo/analytics/appstore_clicks.csv  GoatCounter export, or rows: date,event,count
  _seo/appstore/campaign_installs.csv App Store Connect campaign export: campaign,units  (confirmed downloads)

Outputs: _seo/dashboard.json, _seo/dashboard.md, and with --monthly, _seo/reports/YYYY-MM.md
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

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
TODAY = dt.datetime.now(ZoneInfo("America/Chicago")).date()


def rows(p: Path):
    if not p.exists():
        return None
    with p.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def num(v):
    try:
        return float(str(v).replace("%", "").replace(",", ""))
    except (TypeError, ValueError):
        return None


def posts():
    import yaml
    out = []
    for p in sorted((ROOT / "_blog/posts").glob("*.md")):
        m = re.match(r"^---\s*\n(.*?)\n---", p.read_text(), re.S)
        meta = yaml.safe_load(m.group(1))
        d = meta["date"] if isinstance(meta["date"], dt.date) else dt.date.fromisoformat(str(meta["date"]))
        live = meta.get("status", "published") != "draft" and d <= TODAY
        out.append({"title": meta["title"], "slug": meta["slug"], "date": d.isoformat(), "live": live,
                    "category": meta["category"], "primary_keyword": meta.get("primary_keyword", "")})
    return out


def first_key(r: dict, *names):
    for n in names:
        for k in r:
            if k.strip().lower() == n:
                return r[k]
    return None


def build():
    ps = posts()
    live = [p for p in ps if p["live"]]
    cal = rows(SEO / "editorial_calendar.csv") or []
    upcoming = [r for r in cal if r["status"] in ("planned", "drafted", "scheduled") and r["publish_date"] >= TODAY.isoformat()][:8]
    kw = rows(SEO / "keywords.csv") or []
    have_metrics = [r for r in kw if r.get("search_volume")]
    top_kw = sorted(kw, key=lambda r: -(num(r["opportunity_score"]) or 0))[:15]
    links = rows(SEO / "internal_links.csv") or []
    broken = [r for r in links if r.get("status") != "ok"]
    health = (SEO / "link_health.md").read_text() if (SEO / "link_health.md").exists() else ""
    orphans = re.search(r"Orphans[^:]*: (.*)", health)
    ledger = rows(SEO / "api_ledger.csv") or []
    spend = sum(num(r.get("cost_usd")) or 0 for r in ledger)

    d = {"generated": TODAY.isoformat(),
         "articles": {"published": len(live), "scheduled_or_draft_files": len(ps) - len(live),
                      "list": live},
         "upcoming": [{k: r[k] for k in ("publish_date", "title", "primary_keyword", "status")} for r in upcoming],
         "keywords": {"total": len(kw), "with_volume_and_kd": len(have_metrics),
                      "top": [{k: r[k] for k in ("keyword", "cluster", "search_volume", "keyword_difficulty", "opportunity_score", "score_basis", "assigned_to")} for r in top_kw]},
         "links": {"in_body_links": len(links), "broken": len(broken),
                   "orphans": (orphans.group(1).strip() if orphans else "unknown")},
         "api_spend_usd": round(spend, 4),
         "search_console": None, "indexing": None, "appstore_clicks": None, "confirmed_downloads": None}

    q = rows(SEO / "gsc/queries.csv")
    pg = rows(SEO / "gsc/pages.csv")
    if q or pg:
        src = pg or q
        clicks = sum(num(first_key(r, "clicks")) or 0 for r in src)
        impr = sum(num(first_key(r, "impressions")) or 0 for r in src)
        pos_w = sum((num(first_key(r, "position")) or 0) * (num(first_key(r, "impressions")) or 0) for r in src)
        d["search_console"] = {
            "source_file": "gsc/pages.csv" if pg else "gsc/queries.csv",
            "clicks": int(clicks), "impressions": int(impr),
            "ctr_pct": round(100 * clicks / impr, 2) if impr else None,
            "avg_position_weighted": round(pos_w / impr, 1) if impr else None,
            "top_pages": sorted(([first_key(r, "top pages", "page"), num(first_key(r, "clicks")), num(first_key(r, "impressions")), num(first_key(r, "position"))] for r in (pg or [])), key=lambda x: -(x[1] or 0))[:10],
            "top_queries": sorted(([first_key(r, "top queries", "query"), num(first_key(r, "clicks")), num(first_key(r, "impressions")), num(first_key(r, "position"))] for r in (q or [])), key=lambda x: -(x[2] or 0))[:15],
        }
        # underperformers: many impressions, low CTR, page 1-2
        if pg:
            d["search_console"]["underperforming"] = [
                r for r in d["search_console"]["top_pages"] if r[2] and r[2] >= 100 and r[1] is not None and r[1] / r[2] < 0.01]
    idx = rows(SEO / "gsc/indexing.csv")
    if idx:
        d["indexing"] = {"rows": len(idx), "indexed": sum(1 for r in idx if "indexed" in (first_key(r, "status") or "").lower() and "not" not in (first_key(r, "status") or "").lower())}
    ac = rows(SEO / "analytics/appstore_clicks.csv")
    if ac:
        total = 0
        by = {}
        for r in ac:
            ev = first_key(r, "event", "path", "name") or ""
            if "appstore" not in ev:
                continue
            n = num(first_key(r, "count", "total")) or 0
            total += n
            by[ev] = by.get(ev, 0) + n
        d["appstore_clicks"] = {"total": int(total), "by_campaign": sorted(by.items(), key=lambda x: -x[1])[:15],
                                "note": "Clicks on App Store buttons. Not downloads."}
    inst = rows(SEO / "appstore/campaign_installs.csv")
    if inst:
        d["confirmed_downloads"] = {"total": int(sum(num(first_key(r, "units", "app units", "first-time downloads")) or 0 for r in inst)),
                                    "source": "App Store Connect campaign report"}
    return d


def md(d):
    def na(x, label):
        return x if x is not None else f"_{label}: not connected_"
    out = [f"# Iron & Amen SEO dashboard", f"Generated {d['generated']} from real data files only.", "",
           "| Metric | Value |", "|---|---|",
           f"| Published articles | {d['articles']['published']} |",
           f"| Indexed articles | {na(d['indexing'] and d['indexing']['indexed'], 'Search Console indexing export')} |"]
    sc = d["search_console"]
    out += [f"| Organic clicks | {sc['clicks'] if sc else '_Search Console: not connected_'} |",
            f"| Organic impressions | {sc['impressions'] if sc else '—'} |",
            f"| CTR | {(str(sc['ctr_pct']) + '%') if sc and sc['ctr_pct'] is not None else '—'} |",
            f"| Average position | {sc['avg_position_weighted'] if sc else '—'} |",
            f"| App Store button clicks | {d['appstore_clicks']['total'] if d['appstore_clicks'] else '_analytics: not connected_'} |",
            f"| Confirmed downloads (App Store campaigns) | {d['confirmed_downloads']['total'] if d['confirmed_downloads'] else '_campaign links: not set up_'} |",
            f"| Keywords tracked / with volume+KD | {d['keywords']['total']} / {d['keywords']['with_volume_and_kd']} |",
            f"| In-body internal links / broken | {d['links']['in_body_links']} / {d['links']['broken']} |",
            f"| Orphan articles | {d['links']['orphans']} |",
            f"| API spend to date | ${d['api_spend_usd']:.2f} |", "", "## Upcoming", ""]
    out += [f"- {u['publish_date']}: {u['title']} ({u['primary_keyword']}) [{u['status']}]" for u in d["upcoming"]] or ["- none"]
    out += ["", "## Top keyword opportunities", "", "| Keyword | Vol | KD | Score | Basis | Assigned |", "|---|---|---|---|---|---|"]
    out += [f"| {k['keyword']} | {k['search_volume'] or '—'} | {k['keyword_difficulty'] or '—'} | {k['opportunity_score']} | {k['score_basis']} | {k['assigned_to']} |" for k in d["keywords"]["top"]]
    if sc:
        out += ["", "## Top queries", "", "| Query | Clicks | Impr. | Pos. |", "|---|---|---|---|"]
        out += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |" for r in sc["top_queries"]]
    return "\n".join(out) + "\n"


def monthly(d):
    ym = TODAY.strftime("%Y-%m")
    body = md(d).replace("# Iron & Amen SEO dashboard", f"# Monthly SEO report: {ym}")
    body += ("\n## What's working / not working / what to change\n\n"
             "_Fill in from the numbers above only. If Search Console or analytics are not connected, say so and "
             "base recommendations on content coverage and keyword data, labelled as such._\n")
    out = SEO / "reports" / f"{ym}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(body)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--monthly", action="store_true")
    a = ap.parse_args()
    d = build()
    (SEO / "dashboard.json").write_text(json.dumps(d, indent=1, default=str))
    (SEO / "dashboard.md").write_text(md(d))
    print(md(d))
    if a.monthly:
        print("wrote", monthly(d))
