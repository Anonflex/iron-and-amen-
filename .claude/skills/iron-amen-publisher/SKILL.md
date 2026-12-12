---
name: iron-amen-publisher
description: Build, publish and verify the Iron & Amen website on GitHub Pages - scheduling posts, updating the sitemap and RSS, validating URLs and confirming deployment. Use for /iron-amen-publisher, "publish", "deploy the site", "is it live?", or the publish step of the weekly run.
---

# Iron & Amen publisher

The site is plain files in the repo `Anonflex/iron-and-amen-`; GitHub Pages serves `main` at **https://anonflex.github.io/iron-and-amen-/**. Publishing = build → commit → push → verify.

## Protected files (never edit, never delete)

`privacy.html` (the App Store privacy URL), `support.html` (App Store support URL), `app-ads.txt` (AdMob), `_config.yml`. The builder refuses to overwrite them.

## How scheduling works

- A post's `date:` is its publish date (America/Chicago). `build.py` skips posts dated in the future and `status: draft` posts, so a post can be committed early and goes live on the first build on or after its date.
- The twice-weekly scheduled tasks (Monday and Thursday, 8 AM Central) run the blog manager, which writes the due post and runs this skill. A build on any day also releases any post whose date has arrived.

## Workflow

1. `cd` to the repo; `git pull --ff-only`.
2. Validate content: `python3 -I .claude/skills/iron-amen-blog-writer/scripts/kjv_check.py _blog/posts/*.md` (0 problems).
3. Build and publish:
   `bash .claude/skills/iron-amen-publisher/scripts/publish.sh "Publish: <title>"`
   This runs `build.py --check` (fails on broken internal links), blocks anything that looks like a credential, commits, pushes to `main`, and waits for the GitHub Pages build when `gh` can see it.
4. **Verify live** (required before saying "published"): WebFetch `https://anonflex.github.io/iron-and-amen-/blog/<slug>/` and confirm the title appears. Also confirm the post is in `/sitemap.xml` and `/feed.xml`. GitHub Pages can take 1–3 minutes; retry a few times. The cloud shell can't reach github.io directly, so use the WebFetch tool.
5. Update `_seo/editorial_calendar.csv` (`status` = `published`, `published_url`), then push that change (the script again, message `Record: <slug> published`).
6. Search engines: the sitemap is at `/sitemap.xml`. Once Google Search Console is connected (see below), new URLs can be submitted with URL Inspection by the user; Claude can't press that button without their account.

## One-time setup the user may need to do

- **Search Console:** add a URL-prefix property for exactly `https://anonflex.github.io/iron-and-amen-/` (note the trailing hyphen), choose the HTML tag method, paste the `content` value into `_blog/config.json` → `google_site_verification`, publish, then click Verify and submit `sitemap.xml`.
- **Analytics (free, cookie-free):** create a GoatCounter site, put its code in `goatcounter_code`. The website privacy page updates itself on the next build.
- **Download attribution:** App Store Connect campaign provider token → `app_store_provider_token`.
- **Custom domain** (optional, paid; ask first): add `CNAME`, set `base_url`, update App Store URLs.

## Rollback

`git revert <sha> && git push origin HEAD:main`, then verify. Never force-push `main`.

## Quality checklist

- [ ] `build.py --check` passed; KJV check passed
- [ ] Protected files untouched (`git diff --stat` shows none of them)
- [ ] Pushed commit SHA recorded
- [ ] Live URL fetched and title confirmed before reporting
- [ ] Calendar updated

## Errors

- Push rejected (non-fast-forward) → `git pull --rebase`, rebuild, push again. Never force.
- Pages build errored → read the build error with `gh api repos/Anonflex/iron-and-amen-/pages/builds/latest`; most often a Jekyll problem from a file starting with `---` outside `_blog/`.
- Live URL 404 after 10 minutes → check that `blog/<slug>/index.html` exists in the commit and that the post's date isn't in the future.
- No push access in a scheduled run → leave work on branch `draft/<slug>` if possible, otherwise report the full article path and what access is missing.
