# Iron & Amen SEO strategy (living document)

Last reviewed: 2026-12-11

## Platform decision

**Chosen: GitHub Pages, integrated into the existing site** (`Anonflex/iron-and-amen-`, served at https://anonflex.github.io/iron-and-amen-/).

| Option | Cost | Why / why not |
|---|---|---|
| GitHub Pages (chosen) | $0 | Iron & Amen's App Store developer site and privacy policy already live here, so the blog builds authority for the same URL Apple links to. Git-based publishing lets Claude publish on a schedule with a push. HTTPS, custom domain support, fast static hosting. |
| Cloudflare Pages | $0 | Excellent (unlimited bandwidth, edge CDN). Best move if we buy a custom domain later. Needs a Cloudflare account the user would create. |
| Netlify | $0 tier (credit-based) | Fine, but adds a second host for no gain today. |
| Blogger | $0 | Weak design control, poor technical SEO, no clean schema control. Rejected. |
| WordPress.com free | $0 | Ads on free plan, plugins paywalled, no custom domain on free. Rejected. |

Builder: `_blog/build.py` (Python static generator, no paid plugins). Output goes to the repo root; Jekyll on GitHub Pages ignores `_blog/`, `_seo/` and `.claude/`.

### Recommended upgrade (needs the user's approval, about $10–15/year)
A custom domain (for example ironandamen.com) is the single biggest long-term SEO improvement: it gives the site its own root (`robots.txt` at the root, a clean Search Console domain property) and survives any future host change. Do not buy without explicit approval. If bought, set `base_url` in `_blog/config.json`, add a `CNAME` file, and update the App Store marketing/support URLs.

### Known limitation of the current URL
On a GitHub project site, `robots.txt` is only honored at `anonflex.github.io/robots.txt` (a different repo). Ours is generated for the future custom domain; meanwhile submit `sitemap.xml` directly in Google Search Console.

## Clusters (topical authority)

| Cluster | Hub / pillar | Role |
|---|---|---|
| Christian Fitness | /christian-fitness/ | Brand moat. Weak SERPs, high relevance. Thursday slot. |
| Workout Tracking | /blog/category/workout-tracking/ | Closest to the product; highest conversion. |
| App Comparisons | /blog/category/app-comparisons/ | Commercial intent; must be scrupulously fair and current. |
| Workout Programs | /workout-programs/ | High volume; supports "24 programs / 12-week blocks". |
| Bodybuilding & Strength | /exercise-guides/ | Supporting depth; feature tie-ins (rest timer, RPE, deloads). |

## Opportunity score (0–100)

Full formula, once DataForSEO metrics exist:

    demand      = min(100, 25 * log10(search_volume + 1))      # 100 → 50, 1,000 → 75, 10,000 → 100
    ease        = 100 - keyword_difficulty
    relevance   = relevance_1to5 * 20
    conversion  = conversion_1to5 * 20
    weakness    = serp_weakness_1to5 * 20   (from a real SERP check)
    score = 0.30*demand + 0.25*ease + 0.20*relevance + 0.15*conversion + 0.10*weakness

Until volume and KD are fetched, `_seo/keywords.csv` holds a **provisional** score from relevance, conversion and (where checked) SERP weakness only. Provisional scores are not comparable with full scores and must never be reported as traffic predictions.

Targets: KD 0–30, volume > 100 where possible, but keep low-volume Christian-fitness terms with strong conversion.

## Cannibalization rules

- One primary keyword per URL. Check `_seo/keywords.csv` `assigned_to` before assigning.
- Before writing, search the existing posts for the primary keyword; if an existing post already satisfies the intent, update it instead.
- Known close pairs (keep distinct): progressive overload ↔ gym progress ↔ workout journal; weightlifting verses ↔ strength verses ↔ athlete verses ↔ discipline verses.

## Conversion measurement

- App Store button clicks: GoatCounter events named `appstore-<campaign>` (set `goatcounter_code` in config). A click is **not** a download.
- Confirmed downloads from the blog: App Store Connect campaign links. Set `app_store_provider_token` in config (App Store Connect → App Analytics → Campaigns → Generate Campaign Link shows the `pt` value). Installs then appear by campaign (`ct=blog-<slug>`) in App Analytics. Only these are "confirmed downloads".
