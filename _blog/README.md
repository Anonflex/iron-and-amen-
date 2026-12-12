# Iron & Amen site builder

```
pip install markdown pyyaml pillow pythonbible pythonbible-kjv
python3 _blog/build.py            # build what's due today (America/Chicago)
python3 _blog/build.py --preview  # also render future-dated posts (noindex) for review; don't commit this build
python3 _blog/build.py --check    # fail on broken internal links
```

- `config.json`: base URL, App Store link, analytics/verification IDs, categories.
- `authors.json`: author profiles.
- `pages/*.md`: static pages (front matter `permalink`, `template`, `hub_category`, `schema`).
- `posts/YYYY-MM-DD-slug.md`: articles. Future-dated or `status: draft` posts are skipped.
- `fonts/`: TTF copies of the site fonts for generated images (SIL Open Font License).
- `.generated.json`: list of files the builder made, so stale ones are removed.

Never touched by the builder: `privacy.html`, `support.html`, `app-ads.txt`, `_config.yml`, `CNAME`.
