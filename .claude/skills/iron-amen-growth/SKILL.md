---
name: iron-amen-growth
description: Monitor Iron & Amen's search performance, App Store click conversions and content health; build the SEO dashboard and monthly report; recommend which articles to update, consolidate or write next. Use for /iron-amen-growth, "how is the blog doing", "monthly SEO report", "what should we improve", or the first run of each month.
---

# Iron & Amen growth

Measures what's working using real data only, and turns it into a short list of changes. Works in the `Anonflex/iron-and-amen-` repo.

## Data sources (connect what's available; never estimate what isn't)

| Metric | Source | Where it goes |
|---|---|---|
| Impressions, clicks, CTR, average position, queries | Google Search Console → Performance → Export (Pages and Queries CSV); or a Search Console connector if one is connected | `_seo/gsc/pages.csv`, `_seo/gsc/queries.csv` |
| Indexed pages | Search Console → Pages report export | `_seo/gsc/indexing.csv` |
| App Store button clicks | GoatCounter export (events `appstore-*`) | `_seo/analytics/appstore_clicks.csv` |
| Confirmed downloads | App Store Connect → App Analytics → Campaigns (needs `app_store_provider_token`) | `_seo/appstore/campaign_installs.csv` |
| Articles, links, keywords, API spend | Repo files | already in `_seo/` |

If the user pastes numbers or uploads exports, save them to those paths first. A click on an App Store button is **never** reported as a download.

## Workflow

1. Gather any new exports into the paths above (ask the user for them if needed; don't block on it).
2. Run `python3 .claude/skills/iron-amen-growth/scripts/report.py` (add `--monthly` on the first run of a month). It writes `_seo/dashboard.json`, `_seo/dashboard.md` and `_seo/reports/YYYY-MM.md`. Missing sources show as "not connected".
3. Analyse, and write the "What's working / not working / what to change" section of the monthly report:
   - **Low CTR, good position** (impressions ≥ 100, position ≤ 15, CTR < 2%): rewrite `seo_title` and `description`.
   - **Position 8–20**: strengthen the article (answer intent sooner, add missing subtopics from the query list, more internal links into it).
   - **Declining clicks** month over month: check for outdated facts, app changes, new competitors in the SERP.
   - **Queries with impressions but no matching article**: add to `keywords.csv` and the calendar.
   - **Two pages sharing queries**: run the internal-links cannibalization check; consolidate if same intent.
   - **High clicks, few App Store clicks**: improve the CTA placement and relevance; test a feature-specific CTA.
4. **Content refresh review** (monthly): for each live post check outdated information, broken external links, app features that changed (compare with the current App Store listing), missing internal links, weak introduction, missing keywords from GSC queries. Prefer updating an existing post over writing a duplicate when the data says so; put refreshes into the calendar with a reason.
5. **Dashboard artifact** (if the user wants the visual dashboard): republish it from `_seo/dashboard.json`, showing every number with its source and "not connected" where data is missing.
6. Commit `_seo/` changes with the publisher script (message `Report: YYYY-MM`).

## Report format to the user

3–6 bullets: the real numbers that changed, the single most important fix, the next two actions. Label projections as projections, or better, don't make them.

## Quality checklist

- [ ] Every number traces to a file in `_seo/` or a connected tool
- [ ] Clicks and downloads kept separate
- [ ] API spend reported against the cap
- [ ] Recommendations tied to specific URLs and specific data
