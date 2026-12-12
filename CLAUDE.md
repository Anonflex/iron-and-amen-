# Iron & Amen website and blog

This repo is the live website for the Iron & Amen iPhone app (GitHub Pages, branch `main`,
https://anonflex.github.io/iron-and-amen-/). It is public: never commit credentials.

- Site source: `_blog/` (config, pages, posts, `build.py`). Output is written to the repo root.
- SEO data: `_seo/` (keywords, editorial calendar, link database, API ledger, dashboard, reports).
- Skills: `.claude/skills/iron-amen-*`. Start with `iron-amen-blog-manager` for any blog task.
- Do not edit `privacy.html`, `support.html` or `app-ads.txt`: the App Store and AdMob link to them.
- Build: `pip install markdown pyyaml pillow pythonbible pythonbible-kjv` then `python3 _blog/build.py --check`.
