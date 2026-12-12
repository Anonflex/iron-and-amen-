---
name: iron-amen-blog-writer
description: Research, write, fact-check and optimize a complete Iron & Amen blog article (Markdown with front matter) ready for the site builder. Use for /iron-amen-blog-writer, "write a post about…", or the writing step of the weekly run.
---

# Iron & Amen blog writer

Writes one complete article into `_blog/posts/YYYY-MM-DD-<slug>.md` in the `Anonflex/iron-and-amen-` repo. Read `references/style-guide.md` and `references/post-template.md` before writing.

## Inputs

The calendar row (title, slug, primary/secondary keywords, cluster, link targets, conversion strategy) or the user's topic. If the keyword has no research yet, run iron-amen-seo first.

## Workflow

1. **Intent first.** Look at what currently ranks (WebSearch). Decide the format that serves the searcher (step-by-step guide, list, comparison, explainer) and the question the first 100 words must answer.
2. **Research facts.** Use primary or authoritative sources: ACSM, NSCA, CDC/ODPHP, NIH/MedlinePlus, peer-reviewed reviews on PubMed, official app listings. Note each source's URL for the `references` list. Search for anything current (app prices, features, guidelines) instead of relying on memory.
3. **App facts.** Only features in the current App Store listing (https://apps.apple.com/us/app/iron-amen/id6842609268) or `_blog/pages/features.md`. If unsure, re-fetch the listing. Iron & Amen is free with ads; an optional Supporter subscription removes ads. Say so honestly where pricing comes up.
4. **Scripture.** KJV only. Quote exactly, give the reference, and add one honest line of context when a verse is popularly misapplied (Philippians 4:13, 1 Corinthians 6:19–20, 1 Timothy 4:8). Never stretch a verse to make a fitness claim.
5. **Write** following the style guide: human, specific, no filler, no keyword stuffing.
6. **Optimize:** primary keyword in the title, slug, first 100 words, one H2 and the meta description, naturally. Secondary keywords where they read naturally. `seo_title` ≤ 60 characters; `description` 140–160 characters.
7. **Links:** 2–5 descriptive in-body links (pillar/hub, related posts, features or download). Only pages that exist: check `_blog/posts/` and `_blog/pages/`. Use root-relative paths like `/blog/slug/`. App Store link: `[Download Iron & Amen free](APP_STORE_URL)` once, near the end.
8. **FAQ:** 3–5 real questions (from "People also ask", autocomplete or the article's own gaps) in front matter.
9. **Verify:**
   ```
   python3 -I .claude/skills/iron-amen-blog-writer/scripts/kjv_check.py _blog/posts/<file>.md
   python3 _blog/build.py --preview --check
   ```
   `--preview` renders future-dated posts as noindex for review. Don't commit a preview build: run a normal build before publishing.
10. **Self-review** against the checklist below, fix, then hand off to iron-amen-internal-links.

## Quality checklist (all must pass)

- [ ] Answers the search intent early and completely; 800–2,500 words unless the topic needs less
- [ ] No invented testimonials, statistics, studies, quotes, personal experiences or reviews
- [ ] Every health, training or nutrition claim is general, safe and sourced; injury/medical topics include "talk to your doctor" guidance
- [ ] `kjv_check.py` reports 0 problems
- [ ] App features match the listing; no fabricated screenshots or UI descriptions
- [ ] Christian voice present, never preachy or manipulative; content still useful to non-Christians
- [ ] Title, meta description, slug, H1/H2/H3, FAQ, references, `image_suggestion`, `featured_image_alt` filled
- [ ] Links resolve (`build.py --check` passes)
- [ ] No near-duplicate of an existing post (if overlapping, update the old post instead)

## Errors

- A fact can't be verified → cut it or soften it to what the source supports.
- A verse doesn't match → fix the quote from the checker's KJV text; don't paraphrase inside quotation marks.
- Word count far below 800 because the topic is narrow → that's fine; don't pad.
