---
name: iron-amen-seo
description: Keyword research, DataForSEO lookups, competitor research, search-intent analysis, clustering and opportunity scoring for the Iron & Amen blog. Use for /iron-amen-seo, "find keywords", "check this keyword", "research competitors", or before writing any Iron & Amen article.
---

# Iron & Amen SEO research

Finds and prioritizes what to write. Works on `_seo/keywords.csv`, `_seo/competitors.md`, `_seo/strategy.md` and `_seo/editorial_calendar.csv` in the `Anonflex/iron-and-amen-` repo (see iron-amen-blog-manager §0 to get it).

## Cost rules (read first)

- DataForSEO is pay-as-you-go. The account starts with **$1.00 free credit**; the minimum top-up is $50. **Never** top up, and never exceed the cap, without the user's explicit "yes" in chat.
- Default cap: `DATAFORSEO_MAX_USD=1.00` total, tracked in `_seo/api_ledger.csv`.
- Always try the cache first (`_seo/cache/`, 30 days). Batch keywords (one `keyword_overview` call takes up to 700 keywords for about $0.01 plus $0.0001 each).
- Credentials only from environment variables `DATAFORSEO_LOGIN` / `DATAFORSEO_PASSWORD`, or from the DataForSEO connector. Never write them to any file.

## Ways to reach DataForSEO

1. **DataForSEO MCP connector** (best in the Claude app and scheduled runs). The user adds a custom connector with URL `https://mcp.dataforseo.com/v3/mcp` and their API login. Use its Labs keyword overview, keyword ideas, SERP and ranked-keywords tools; save each raw JSON response to `_seo/cache/mcp-<date>-<topic>.json`, then merge with `python3 .claude/skills/iron-amen-seo/scripts/dataforseo.py import-json <file>`; add a ledger row with the reported cost.
2. **Script** (Claude Code, or a cloud session whose network allows `api.dataforseo.com`):
   ```
   python3 .claude/skills/iron-amen-seo/scripts/dataforseo.py balance
   python3 .claude/skills/iron-amen-seo/scripts/dataforseo.py overview --from-csv --limit 700
   python3 .claude/skills/iron-amen-seo/scripts/dataforseo.py ideas "christian workout" --limit 100
   python3 .claude/skills/iron-amen-seo/scripts/dataforseo.py serp "christian workout app"
   python3 .claude/skills/iron-amen-seo/scripts/dataforseo.py ranked hevyapp.com --limit 100
   ```
   Add `--dry-run` to see the request and estimated cost first.
3. **No credits or no access:** use free sources and label metrics `pending DataForSEO`:
   - Google autocomplete via WebFetch: `https://suggestqueries.google.com/complete/search?client=firefox&hl=en&gl=us&q=<seed>` (rate-limited: fetch one at a time).
   - WebSearch to sample who ranks (note: a search tool sample, not a Google rank check).
   - Google Search Console query exports once connected (real impressions and positions for this site).

## Workflow

1. **Load state:** read `_seo/strategy.md` (scoring formula, cannibalization rules) and the relevant rows of `keywords.csv`.
2. **Expand:** seeds from the cluster, autocomplete and DataForSEO ideas. Add new rows with cluster, source, intent, `relevance_1to5` (fit with a Christian lifting logbook) and `conversion_1to5` (likelihood a reader downloads the app).
3. **Measure:** batch `overview` for rows without volume. Targets: KD 0–30, volume > 100 where possible; keep valuable low-volume Christian terms.
4. **Check the SERP** for anything you'll write: who ranks (forums, thin aggregators and small sites = weak; Healthline, Bodybuilding.com, big app blogs = strong), dominant format, SERP features, what's missing. Record `serp_weakness_1to5` and one line of `serp_notes` with the date. A low KD alone is not enough.
5. **Score:** the script recomputes `opportunity_score` (formula in `strategy.md`). Scores without volume/KD stay `provisional` and are never presented as traffic forecasts.
6. **Cluster and assign:** one primary keyword per URL. Fill `assigned_to`. Close variants with the same intent become secondary keywords of the same article.
7. **Feed the calendar:** propose or adjust rows in `editorial_calendar.csv` (Monday = fitness/tracking/app; Thursday = Christian/high opportunity). Keep seasonal timing (New Year, Lent/fasting).
8. **Competitors** (quarterly, or when asked): Hevy, Strong, Fitbod, JEFIT, StrengthLog, Boostcamp, Gymshark, Muscle & Strength, Bodybuilding.com, Christian fitness sites. Update `_seo/competitors.md`: their top relevant content, keywords they rank for (from `ranked` when budget allows), weaknesses, gaps, comparison opportunities. Never copy their content.

## Output to the user

A short table: keyword, volume, KD, intent, score, basis, recommendation. State plainly which numbers are measured and which are pending.

## Quality checklist

- [ ] Every number has a source column value; none typed by hand
- [ ] Ledger updated for every paid call; spend vs cap reported
- [ ] No two live posts share a primary keyword
- [ ] SERP notes dated

## Errors

- `REFUSED: would exceed` → stop, tell the user the estimated cost, ask.
- HTTP 403 from the proxy → the workspace blocks the host; switch to the connector or free sources.
- DataForSEO 40xxx errors → read `status_message`; 40200 = no money (ask the user, never top up yourself).
