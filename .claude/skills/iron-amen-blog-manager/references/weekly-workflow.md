# Weekly publishing run: checklist

Copy this list into the task list at the start of a run and tick items off.

## A. Setup
- [ ] Repo cloned/updated (`git pull --ff-only`), dependencies installed
- [ ] Today's date in America/Chicago confirmed
- [ ] Due slot found in `_seo/editorial_calendar.csv` (status `planned`, date ≤ today)

## B. Research (iron-amen-seo)
- [ ] Primary keyword not already assigned to another live post (`grep -ri "<keyword>" _blog/posts`)
- [ ] Metrics from cache or DataForSEO within the cap; otherwise "pending" (never guessed)
- [ ] One quick SERP look: who ranks, what they miss, which format wins (list, guide, comparison)
- [ ] Facts for any app comparison verified on each app's current App Store page or site, dated

## C. Write (iron-amen-blog-writer)
- [ ] Front matter complete (title, seo_title ≤ 60 chars, description 140–160, slug, date, category, tags, keywords, faq, references, image_suggestion, featured_image_alt)
- [ ] 800–2,500 words, answers the search intent in the first 100 words
- [ ] `kjv_check.py` → 0 problems
- [ ] Only real Iron & Amen features (compare with `_blog/pages/features.md`)
- [ ] `APP_STORE_URL` link once in the body near the end, plus a natural mention earlier if it fits
- [ ] Health/safety caveat where training, nutrition, injury or fasting is discussed

## D. Link (iron-amen-internal-links)
- [ ] 2–5 in-body links out: pillar/hub + related posts + features or download
- [ ] 1–3 older posts edited to link to the new post (descriptive anchors, no repeats)
- [ ] Every link points to a page that exists

## E. Publish (iron-amen-publisher)
- [ ] `python3 _blog/build.py --check` passes
- [ ] Commit: `Publish: <title>` and push to `main`
- [ ] Live URL returns the article (allow 1–3 minutes for GitHub Pages)
- [ ] Sitemap and feed include it

## F. Record and report
- [ ] Calendar: status `published`, `published_url`
- [ ] `keywords.csv`: `assigned_to` = `blog/<slug>`
- [ ] `python3 .claude/skills/iron-amen-growth/scripts/report.py`
- [ ] Commit `_seo/` changes, push
- [ ] Short report to the user
