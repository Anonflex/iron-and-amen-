#!/usr/bin/env python3
"""Iron & Amen static site builder.

Reads Markdown sources in _blog/pages and _blog/posts, writes the public site
to the repository root (GitHub Pages serves the root of `main`).

Never touches the hand-made app files: privacy.html, support.html, app-ads.txt.

Usage:
    python3 _blog/build.py            # build what is due today (America/Chicago)
    python3 _blog/build.py --preview  # also render scheduled (future) posts, for review only
    python3 _blog/build.py --check    # build, then fail if any internal link is broken

Requires: markdown, pyyaml (pip install markdown pyyaml). Pillow is optional (social cards).
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import markdown
import yaml

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "_blog"
SEO = ROOT / "_seo"
CONFIG = json.loads((SRC / "config.json").read_text())
AUTHORS = json.loads((SRC / "authors.json").read_text())
MANIFEST = SRC / ".generated.json"
PROTECTED = {"privacy.html", "support.html", "app-ads.txt", "_config.yml", "CNAME"}

BASE_URL = CONFIG["base_url"].rstrip("/")
BASE_PATH = urlparse(BASE_URL).path.rstrip("/")  # "/iron-and-amen-" or "" on a custom domain
TZ = ZoneInfo(CONFIG.get("timezone", "America/Chicago"))
NOW = dt.datetime.now(TZ)
TODAY = NOW.date()
CATS = CONFIG["categories"]

# ----------------------------------------------------------------- helpers

def esc(s) -> str:
    return html.escape(str(s or ""), quote=True)


def url(path: str) -> str:
    """Site path -> root-relative URL including the base path."""
    if not path.startswith("/"):
        return path
    return BASE_PATH + path


def abs_url(path: str) -> str:
    return BASE_URL + path if path.startswith("/") else path


def read_source(p: Path):
    text = p.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if not m:
        raise SystemExit(f"{p}: missing front matter")
    meta = yaml.safe_load(m.group(1)) or {}
    return meta, m.group(2)


def to_date(v) -> dt.date:
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    return dt.date.fromisoformat(str(v))


def app_store_link(campaign: str) -> str:
    u = CONFIG["app_store_url"]
    pt = CONFIG.get("app_store_provider_token")
    if pt:  # App Store Connect campaign link: real installs show up under App Analytics > Campaigns
        u += f"?pt={pt}&ct={campaign[:40]}&mt=8"
    return u


MD_EXT = ["extra", "sane_lists", "smarty", "toc"]
MD_CFG = {"toc": {"toc_depth": "2-3", "permalink": False}}


def render_md(body: str, campaign: str):
    md = markdown.Markdown(extensions=MD_EXT, extension_configs=MD_CFG, output_format="html")
    out = md.convert(body)
    out = postprocess(out, campaign)
    return out, md.toc_tokens


def postprocess(h: str, campaign: str) -> str:
    # App Store placeholder -> tracked campaign link
    h = re.sub(r'href="APP_STORE_URL"',
               lambda m: f'href="{esc(app_store_link(campaign))}" class="app-link" '
                         f'data-goatcounter-click="appstore-{esc(campaign)}" '
                         f'data-goatcounter-title="App Store click: {esc(campaign)}"', h)
    # Google Play placeholder, and a line holding only STORE_BUTTONS -> both store buttons
    h = re.sub(r'href="GOOGLE_PLAY_URL"',
               lambda m: f'href="{esc(CONFIG["google_play_url"])}" class="app-link" '
                         f'data-goatcounter-click="googleplay-{esc(campaign)}" '
                         f'data-goatcounter-title="Google Play click: {esc(campaign)}"', h)
    h = h.replace("<p>STORE_BUTTONS</p>", f'<div class="cta-actions">{store_buttons(campaign)}</div>')
    # root-relative internal links get the base path
    h = re.sub(r'(href|src)="/(?!/)', lambda m: f'{m.group(1)}="{BASE_PATH}/', h)
    # external links open safely; mark outbound
    def ext(m):
        tag = m.group(0)
        if "app-link" in tag or "rel=" in tag:
            return tag
        return tag[:-1] + ' rel="noopener"' + ">"
    h = re.sub(r'<a href="https?://[^"]+"[^>]*>', ext, h)
    # lazy-load images
    h = h.replace("<img ", '<img loading="lazy" decoding="async" ')
    return h


def words(text: str) -> int:
    return len(re.findall(r"\w+", re.sub(r"<[^>]+>", " ", text)))


def fmt_date(d: dt.date) -> str:
    return d.strftime("%B %-d, %Y")

# ----------------------------------------------------------------- layout

FAVICON = "data:image/svg+xml," + (
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Crect width='64' height='64' rx='12' fill='%230b0b0c'/%3E"
    "%3Cpath d='M28 12h8v14h14v8H36v18h-8V34H14v-8h14z' fill='%23d4a537'/%3E%3C/svg%3E")

NAV = [("Blog", "/blog/"), ("Christian Fitness", "/christian-fitness/"),
       ("Programs", "/workout-programs/"), ("Exercise Guides", "/exercise-guides/"),
       ("Features", "/features/"), ("About", "/about/")]


def store_button(campaign: str, label: str = "Download free on the App Store", cls: str = "btn btn-store") -> str:
    return (f'<a class="{cls} app-link" href="{esc(app_store_link(campaign))}" '
            f'data-goatcounter-click="appstore-{esc(campaign)}" '
            f'data-goatcounter-title="App Store click: {esc(campaign)}">'
            f'<span class="btn-kicker">iPhone</span>{esc(label)}</a>')


def play_button(campaign: str, label: str = "Get it free on Google Play", cls: str = "btn btn-store") -> str:
    return (f'<a class="{cls} app-link" href="{esc(CONFIG["google_play_url"])}" '
            f'data-goatcounter-click="googleplay-{esc(campaign)}" '
            f'data-goatcounter-title="Google Play click: {esc(campaign)}">'
            f'<span class="btn-kicker">Android</span>{esc(label)}</a>')


def store_buttons(campaign: str) -> str:
    return store_button(campaign) + play_button(campaign)


def cta_band(campaign: str, heading="Log today. Beat last time. Give God the glory.",
             text="Iron & Amen is a free logbook for iPhone and Android, built for Christians who lift: last session's sets sit above today's, 24 programs, a rest timer with a King James verse, and a daily verse you can switch off.") -> str:
    return f"""<aside class="cta-band" aria-label="Download Iron &amp; Amen">
  <div class="wrap cta-inner">
    <div><p class="eyebrow">Iron &amp; Amen for iPhone and Android</p><h2>{esc(heading)}</h2><p>{esc(text)}</p></div>
    <div class="cta-actions">{store_buttons(campaign)}<a class="btn btn-ghost" href="{url('/features/')}">See every feature</a></div>
  </div>
</aside>"""


def layout(*, title: str, description: str, path: str, body: str, og_type="website",
           og_image: str | None = None, jsonld: list | None = None, extra_head: str = "",
           campaign: str = "site", noindex=False, body_class="", raw_title=False) -> str:
    canonical = abs_url(path)
    img = abs_url(og_image or CONFIG["default_og_image"])
    site = CONFIG["site_name"]
    full_title = title if (raw_title or site in title) else f"{title} | {site}"
    ld = ""
    for block in jsonld or []:
        ld += '<script type="application/ld+json">' + json.dumps(block, ensure_ascii=False) + "</script>\n"
    verify = ""
    if CONFIG.get("google_site_verification"):
        verify += f'<meta name="google-site-verification" content="{esc(CONFIG["google_site_verification"])}">\n'
    if CONFIG.get("bing_site_verification"):
        verify += f'<meta name="msvalidate.01" content="{esc(CONFIG["bing_site_verification"])}">\n'
    analytics = ""
    if CONFIG.get("goatcounter_code"):
        analytics = (f'<script data-goatcounter="https://{esc(CONFIG["goatcounter_code"])}.goatcounter.com/count" '
                     'async src="https://gc.zgo.at/count.js"></script>')
    nav = "".join(f'<li><a href="{url(p)}"{" aria-current=\"page\"" if path.startswith(p) else ""}>{esc(n)}</a></li>' for n, p in NAV)
    logo = (f'<img class="logo" src="{url("/assets/img/logo-96.webp")}" alt="" width="40" height="40">' if CONFIG.get("logo_path")
            else '<span class="mark" aria-hidden="true">+</span>')
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
{'<meta name="robots" content="noindex">' if noindex else '<meta name="robots" content="index,follow,max-image-preview:large">'}
<meta name="theme-color" content="#0b0b0c">
<meta name="apple-itunes-app" content="app-id={esc(CONFIG['app_store_id'])}">
<meta property="og:site_name" content="{esc(site)}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(img)}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{esc(img)}">
{icons()}
<link rel="preload" href="{url('/assets/fonts/oswald.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{url('/assets/site.css')}?v={STAMP}">
<link rel="alternate" type="application/rss+xml" title="{esc(site)} Blog" href="{url('/feed.xml')}">
{verify}{extra_head}{ld}</head>
<body class="{body_class}">
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="{url('/')}" aria-label="Iron &amp; Amen home">{logo}<span class="wordmark">IRON <em>&amp;</em> AMEN</span></a>
    <details class="menu"><summary aria-label="Menu">Menu</summary>
      <nav aria-label="Main"><ul>{nav}</ul></nav>
    </details>
    <nav class="nav-wide" aria-label="Main"><ul>{nav}</ul></nav>
    <a class="btn btn-store btn-sm" href="{url('/download/')}">Get the app</a>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap footer-grid">
    <div><p class="brand">{logo}<span class="wordmark">IRON <em>&amp;</em> AMEN</span></p><p class="slogan">{esc(CONFIG['tagline'])}<br>{esc(CONFIG['tagline_2'])}</p>
      <div class="cta-actions">{store_buttons(campaign + '-footer')}</div></div>
    <div><h2>Read</h2><ul><li><a href="{url('/blog/')}">Blog</a></li><li><a href="{url('/christian-fitness/')}">Christian Fitness</a></li><li><a href="{url('/workout-programs/')}">Workout Programs</a></li><li><a href="{url('/exercise-guides/')}">Exercise Guides</a></li><li><a href="{url('/resources/')}">Fitness Resources</a></li></ul></div>
    <div><h2>App</h2><ul><li><a href="{url('/features/')}">Features</a></li><li><a href="{url('/download/')}">Download</a></li><li><a href="{url('/support.html')}">Support</a></li><li><a href="{url('/privacy.html')}">App privacy policy</a></li></ul></div>
    <div><h2>About</h2><ul><li><a href="{url('/about/')}">About Iron &amp; Amen</a></li><li><a href="{url('/author/iron-and-amen-team/')}">Our writers</a></li><li><a href="{url('/contact/')}">Contact</a></li><li><a href="{url('/privacy/')}">Website privacy</a></li><li><a href="{url('/feed.xml')}">RSS feed</a></li></ul></div>
  </div>
  <div class="wrap fine"><p>&copy; {TODAY.year} {esc(CONFIG['publisher'])}. Scripture quotations are from the King James Version (public domain in the United States). Content is for general education and is not medical advice. Apple and App Store are trademarks of Apple Inc. Android and Google Play are trademarks of Google LLC.</p><p>Website by <a href="https://238webworks.com/">238 Webworks</a>.</p></div>
</footer>
{analytics}
</body>
</html>
"""


STAMP = NOW.strftime("%Y%m%d%H%M")


def icons() -> str:
    if not CONFIG.get("logo_path"):
        return f'<link rel="icon" href="{FAVICON}">'
    return (f'<link rel="icon" type="image/png" sizes="32x32" href="{url("/assets/img/favicon-32.png")}">\n'
            f'<link rel="icon" type="image/png" sizes="192x192" href="{url("/assets/img/logo-192.png")}">\n'
            f'<link rel="apple-touch-icon" href="{url("/assets/img/apple-touch-icon.png")}">')

# ----------------------------------------------------------------- schema

def org_ld():
    return {"@type": "Organization", "@id": BASE_URL + "/#org", "name": CONFIG["site_name"],
            "url": BASE_URL + "/", "slogan": CONFIG["tagline"],
            **({"logo": abs_url(CONFIG["logo_path"])} if CONFIG.get("logo_path") else {}),
            "sameAs": [CONFIG["app_store_url"], CONFIG["google_play_url"]]}


def breadcrumb_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": abs_url(p)}
                                for i, (n, p) in enumerate(items)]}


def app_ld():
    return {"@context": "https://schema.org", "@type": "MobileApplication", "name": "Iron & Amen",
            "operatingSystem": "iOS 17.0 or later, Android 8.0 or later", "applicationCategory": "HealthApplication",
            "url": CONFIG["app_store_url"], "downloadUrl": [CONFIG["app_store_url"], CONFIG["google_play_url"]],
            "description": "A free bodybuilding and workout logbook for Christians who lift.",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "publisher": {"@id": BASE_URL + "/#org"}}


def crumbs_html(items):
    lis = "".join(
        (f'<li><a href="{url(p)}">{esc(n)}</a></li>' if i < len(items) - 1 else f'<li aria-current="page">{esc(n)}</li>')
        for i, (n, p) in enumerate(items))
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{lis}</ol></nav>'

# ----------------------------------------------------------------- content model

def load_posts(preview: bool):
    posts, skipped = [], []
    for p in sorted((SRC / "posts").glob("*.md")):
        meta, body = read_source(p)
        meta["_file"] = p.name
        meta["date"] = to_date(meta["date"])
        meta["updated"] = to_date(meta.get("updated") or meta["date"])
        status = meta.get("status", "published")
        due = meta["date"] <= TODAY
        if status == "draft" or (not due and not preview):
            skipped.append(meta)
            continue
        meta["_preview_only"] = not due
        meta["_body"] = body
        meta["path"] = f"/blog/{meta['slug']}/"
        if meta.get("category") not in CATS:
            raise SystemExit(f"{p.name}: unknown category {meta.get('category')}")
        posts.append(meta)
    posts.sort(key=lambda m: (m["date"], m["slug"]), reverse=True)
    return posts, skipped


def related(post, posts, n=3):
    tags = set(post.get("tags") or [])
    scored = []
    for o in posts:
        if o is post:
            continue
        s = (3 if o["category"] == post["category"] else 0) + len(tags & set(o.get("tags") or []))
        s += 0.001 * o["date"].toordinal() / 1e6
        scored.append((s, o))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [o for s, o in scored[:n]]


def card(p) -> str:
    cat = CATS[p["category"]]
    return f"""<article class="card">
  <p class="eyebrow"><a href="{url(cat['hub'])}">{esc(cat['name'])}</a></p>
  <h3><a href="{url(p['path'])}">{esc(p['title'])}</a></h3>
  <p>{esc(p['description'])}</p>
  <p class="meta"><time datetime="{p['date'].isoformat()}">{fmt_date(p['date'])}</time> · {p['_minutes']} min read</p>
</article>"""


def card_grid(items, empty="New articles arrive every Monday and Thursday.") -> str:
    if not items:
        return f'<p class="empty">{esc(empty)}</p>'
    return '<div class="cards">' + "".join(card(p) for p in items) + "</div>"

# ----------------------------------------------------------------- renderers

def render_post(p, posts):
    body_html, toc_tokens = render_md(p["_body"], f"blog-{p['slug']}")
    p["_words"] = words(body_html)
    cat = CATS[p["category"]]
    author = AUTHORS[p.get("author") or CONFIG["default_author"]]
    toc = ""
    h2s = [t for t in toc_tokens if t["level"] == 2] if toc_tokens else []
    if len(h2s) >= 3:
        toc = '<nav class="toc" aria-label="In this article"><p class="eyebrow">In this article</p><ol>' + "".join(
            f'<li><a href="#{esc(t["id"])}">{esc(html.unescape(t["name"]))}</a></li>' for t in h2s) + "</ol></nav>"
    faq = ""
    if p.get("faq"):
        items = "".join(
            f'<details class="faq-item"><summary><h3>{esc(f["q"])}</h3></summary>{postprocess(markdown.markdown(f["a"], extensions=["smarty"]), "blog-" + p["slug"])}</details>'
            for f in p["faq"])
        faq = f'<section class="faq" aria-labelledby="faq"><h2 id="faq">Frequently asked questions</h2>{items}</section>'
    refs = ""
    if p.get("references"):
        refs = '<section class="refs"><h2 id="sources">Sources</h2><ol>' + "".join(
            f'<li><a href="{esc(r["url"])}" rel="noopener">{esc(r["title"])}</a>{(" — " + esc(r["publisher"])) if r.get("publisher") else ""}</li>'
            for r in p["references"]) + "</ol></section>"
    rel = related(p, posts)
    rel_html = f'<section class="related" aria-labelledby="rel"><h2 id="rel" class="section-title">Keep reading</h2>{card_grid(rel)}</section>' if rel else ""
    crumbs = [("Home", "/"), ("Blog", "/blog/"), (cat["name"], cat["hub"]), (p["title"], p["path"])]
    img = p.get("featured_image")
    hero_img = (f'<figure class="hero-img"><img src="{url(img)}" alt="{esc(p.get("featured_image_alt", ""))}" width="1200" height="630" fetchpriority="high"></figure>'
                if img else "")
    og = img or (f"/assets/og/{p['slug']}.png" if (ROOT / f"assets/og/{p['slug']}.png").exists() else None)
    updated = (f' · Updated <time datetime="{p["updated"].isoformat()}">{fmt_date(p["updated"])}</time>'
               if p["updated"] > p["date"] else "")
    body = f"""<article class="post" itemscope itemtype="https://schema.org/BlogPosting">
<header class="post-head wrap narrow">
  {crumbs_html(crumbs)}
  <p class="eyebrow"><a href="{url(cat['hub'])}">{esc(cat['name'])}</a></p>
  <h1 itemprop="headline">{esc(p['title'])}</h1>
  <p class="dek">{esc(p.get('dek') or p['description'])}</p>
  <p class="byline">By <a href="{url('/author/' + author['slug'] + '/')}" rel="author">{esc(author['name'])}</a> · <time datetime="{p['date'].isoformat()}">{fmt_date(p['date'])}</time>{updated} · {p['_minutes']} min read</p>
</header>
{hero_img}
<div class="wrap narrow post-body">
  {toc}
  <div class="prose" itemprop="articleBody">
{body_html}
  </div>
  {faq}
  {refs}
  <aside class="author-box"><p class="eyebrow">Written by</p><p><a href="{url('/author/' + author['slug'] + '/')}">{esc(author['name'])}</a></p><p>{esc(author['bio'])}</p></aside>
</div>
</article>
{cta_band('blog-' + p['slug'] + '-band')}
<div class="wrap">{rel_html}</div>"""
    ld = [
        {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"][:110],
         "description": p["description"], "datePublished": p["date"].isoformat(),
         "dateModified": p["updated"].isoformat(), "mainEntityOfPage": abs_url(p["path"]),
         "url": abs_url(p["path"]), "image": [abs_url(og or CONFIG["default_og_image"])],
         "author": {"@type": "Person" if author["slug"] != "iron-and-amen-team" else "Organization",
                    "name": author["name"], "url": abs_url("/author/" + author["slug"] + "/")},
         "publisher": org_ld(), "articleSection": cat["name"], "keywords": ", ".join(
             [p.get("primary_keyword", "")] + list(p.get("secondary_keywords") or [])),
         "wordCount": p["_words"], "inLanguage": "en-US"},
        breadcrumb_ld(crumbs)]
    return layout(title=p.get("seo_title") or p["title"], description=p["description"], path=p["path"],
                  raw_title=bool(p.get("seo_title")), body=body, og_type="article", og_image=og, jsonld=ld, campaign="blog-" + p["slug"],
                  noindex=p.get("_preview_only", False),
                  extra_head=f'<meta property="article:published_time" content="{p["date"].isoformat()}">\n'
                             f'<meta property="article:modified_time" content="{p["updated"].isoformat()}">\n'
                             f'<meta property="article:section" content="{esc(cat["name"])}">\n')


def render_page(meta, body_md, posts):
    path = meta["permalink"]
    campaign = "page-" + (path.strip("/").replace("/", "-") or "home")
    if CONFIG.get("goatcounter_code"):
        analytics = ("We count page views with [GoatCounter](https://www.goatcounter.com/help/privacy), a privacy-friendly "
                     "service that uses no cookies and doesn't track you across sites. We also count clicks on our App Store "
                     "and Google Play buttons to learn which articles help people find the app. A click is not a download, and we can't see who you are.")
    else:
        analytics = "We don't currently use analytics, cookies or tracking scripts on this website."
    body_md = body_md.replace("{{ANALYTICS}}", analytics)
    body_html, _ = render_md(body_md, campaign)
    tpl = meta.get("template", "page")
    crumbs = [("Home", "/"), (meta.get("short_title") or meta["title"], path)]
    ld = [breadcrumb_ld(crumbs)] if path != "/" else []
    listing = ""
    if meta.get("hub_category"):
        cat_posts = [p for p in posts if p["category"] == meta["hub_category"]]
        listing = f'<section class="wrap"><h2 class="section-title">Latest {esc(CATS[meta["hub_category"]]["name"])} articles</h2>{card_grid(cat_posts)}</section>'
    if tpl == "home":
        latest = card_grid(posts[:6])
        body = f"""<section class="hero">
  <div class="wrap hero-inner">
    <p class="eyebrow">Christian strength training</p>
    <h1>{esc(meta['headline'])}</h1>
    <p class="dek">{esc(meta['dek'])}</p>
    <div class="cta-actions">{store_buttons(campaign + '-hero')}<a class="btn btn-ghost" href="{url('/blog/')}">Read the blog</a></div>
    <p class="verse">“{esc(meta['verse_text'])}” <cite>{esc(meta['verse_ref'])} (KJV)</cite></p>
    <p class="hero-art" aria-hidden="true"><span>Your</span><span>Strength.</span><span class="gold">His</span><span class="gold">Glory.</span></p>
  </div>
</section>
<section class="wrap"><h2 class="section-title">Latest from the blog</h2>{latest}<p class="more"><a href="{url('/blog/')}">All articles →</a></p></section>
<section class="wrap prose-wide">{body_html}</section>
{cta_band(campaign + '-band')}"""
        ld = [{"@context": "https://schema.org", "@graph": [
            org_ld(), {"@type": "WebSite", "@id": BASE_URL + "/#site", "url": BASE_URL + "/",
                       "name": CONFIG["site_name"], "publisher": {"@id": BASE_URL + "/#org"}, "inLanguage": "en-US"}]},
              app_ld()]
    else:
        if meta.get("schema") == "app":
            ld.append(app_ld())
        if meta.get("schema") == "contact":
            ld.append({"@context": "https://schema.org", "@type": "ContactPage", "url": abs_url(path), "name": meta["title"]})
        if meta.get("schema") == "about":
            ld.append({"@context": "https://schema.org", "@type": "AboutPage", "url": abs_url(path), "name": meta["title"], "about": org_ld()})
        body = f"""<header class="page-head wrap narrow">{crumbs_html(crumbs)}<p class="eyebrow">{esc(meta.get('eyebrow', 'Iron & Amen'))}</p><h1>{esc(meta['title'])}</h1>{f'<p class="dek">{esc(meta["dek"])}</p>' if meta.get('dek') else ''}</header>
<div class="wrap narrow"><div class="prose">{body_html}</div></div>
{listing}
{'' if meta.get('no_cta') else cta_band(campaign + '-band')}"""
    return layout(title=meta.get("seo_title") or meta["title"], description=meta["description"], path=path,
                  raw_title=bool(meta.get("seo_title")), body=body, jsonld=ld, campaign=campaign, body_class=f"tpl-{tpl}")


def render_blog_index(posts):
    chips = "".join(f'<li><a href="{url("/blog/category/" + k + "/")}">{esc(v["name"])}</a></li>'
                    for k, v in CATS.items() if any(p["category"] == k for p in posts))
    body = f"""<header class="page-head wrap">{crumbs_html([("Home", "/"), ("Blog", "/blog/")])}<p class="eyebrow">The Iron &amp; Amen Blog</p><h1>Strength training for Christians who lift</h1><p class="dek">Practical training guides, honest app comparisons and King James Scripture for the gym. New articles every Monday and Thursday.</p>
<ul class="chips" aria-label="Categories">{chips}</ul></header>
<section class="wrap">{card_grid(posts)}</section>
{cta_band('blog-index-band')}"""
    ld = [breadcrumb_ld([("Home", "/"), ("Blog", "/blog/")]),
          {"@context": "https://schema.org", "@type": "Blog", "name": "Iron & Amen Blog", "url": abs_url("/blog/"),
           "publisher": org_ld(), "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": abs_url(p["path"]),
                                                "datePublished": p["date"].isoformat()} for p in posts[:20]]}]
    return layout(title="Christian Strength Training Blog",
                  description="Practical strength-training guides, workout tracking tips and King James Bible encouragement for Christians who lift. New articles every Monday and Thursday.",
                  path="/blog/", body=body, jsonld=ld, campaign="blog-index")


def render_category(key, posts):
    c = CATS[key]
    path = f"/blog/category/{key}/"
    items = [p for p in posts if p["category"] == key]
    crumbs = [("Home", "/"), ("Blog", "/blog/"), (c["name"], path)]
    hub_link = f'<p><a href="{url(c["hub"])}">Visit the {esc(c["name"])} hub →</a></p>' if c["hub"] != path else ""
    body = f"""<header class="page-head wrap">{crumbs_html(crumbs)}<p class="eyebrow">Category</p><h1>{esc(c['name'])}</h1><p class="dek">{esc(c['description'])}</p>{hub_link}</header>
<section class="wrap">{card_grid(items)}</section>{cta_band('cat-' + key)}"""
    return layout(title=f"{c['name']} Articles", description=c["description"], path=path, body=body,
                  jsonld=[breadcrumb_ld(crumbs)], campaign="cat-" + key, noindex=not items)


def render_author(a, posts):
    path = f"/author/{a['slug']}/"
    mine = [p for p in posts if (p.get("author") or CONFIG["default_author"]) == a["slug"]]
    crumbs = [("Home", "/"), (a["name"], path)]
    body = f"""<header class="page-head wrap narrow">{crumbs_html(crumbs)}<p class="eyebrow">Author</p><h1>{esc(a['name'])}</h1><p class="dek">{esc(a['role'])}</p></header>
<div class="wrap narrow prose"><p>{esc(a['bio'])}</p>
<h2>Our editorial standards</h2>
<ul>
<li>Scripture is quoted from the King James Version and checked word for word. We give the reference and the surrounding context so a verse is never bent to fit a fitness point.</li>
<li>Training and health information is checked against published sources, which we link at the end of each article. Nothing here is medical advice; talk to your doctor before starting a new program, especially with an injury or health condition.</li>
<li>We never invent testimonials, statistics or personal stories, and we only describe app features that exist in the current App Store version of Iron &amp; Amen.</li>
<li>When we compare apps, we say where other apps do something well.</li>
</ul></div>
<section class="wrap"><h2 class="section-title">Articles</h2>{card_grid(mine)}</section>"""
    ld = [breadcrumb_ld(crumbs), {"@context": "https://schema.org", "@type": "ProfilePage", "url": abs_url(path),
          "mainEntity": {"@type": "Organization" if a["slug"] == "iron-and-amen-team" else "Person", "name": a["name"], "description": a["bio"]}}]
    return layout(title=f"{a['name']}: Author", description=a["bio"][:155], path=path, body=body, jsonld=ld, campaign="author")


def render_404():
    body = f"""<header class="page-head wrap narrow"><p class="eyebrow">404</p><h1>This page isn't here</h1>
<p class="dek">“Seek, and ye shall find.” (Matthew 7:7, KJV) Try one of these instead:</p></header>
<div class="wrap narrow prose"><ul><li><a href="{url('/blog/')}">The blog</a></li><li><a href="{url('/christian-fitness/')}">Christian fitness</a></li><li><a href="{url('/workout-programs/')}">Workout programs</a></li><li><a href="{url('/features/')}">App features</a></li></ul></div>"""
    return layout(title="Page not found", description="The page you were looking for could not be found.",
                  path="/404.html", body=body, campaign="404", noindex=True)

# ----------------------------------------------------------------- feeds

def sitemap(entries):
    rows = "".join(f"<url><loc>{esc(abs_url(p))}</loc><lastmod>{d.isoformat()}</lastmod></url>" for p, d in entries)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + rows + "</urlset>\n")


def rss(posts):
    items = ""
    for p in posts[:20]:
        pub = dt.datetime.combine(p["date"], dt.time(8, 0), TZ).strftime("%a, %d %b %Y %H:%M:%S %z")
        items += (f"<item><title>{esc(p['title'])}</title><link>{esc(abs_url(p['path']))}</link>"
                  f"<guid isPermaLink=\"true\">{esc(abs_url(p['path']))}</guid><pubDate>{pub}</pubDate>"
                  f"<category>{esc(CATS[p['category']]['name'])}</category><description>{esc(p['description'])}</description></item>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            f"<title>Iron &amp; Amen Blog</title><link>{esc(abs_url('/blog/'))}</link>"
            f"<atom:link href=\"{esc(abs_url('/feed.xml'))}\" rel=\"self\" type=\"application/rss+xml\"/>"
            f"<description>Strength training and Christian fitness from the makers of Iron &amp; Amen.</description>"
            f"<language>en-us</language>{items}</channel></rss>\n")


def robots():
    return f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n"

# ----------------------------------------------------------------- social cards

def social_card(slug, title, kicker):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False
    out = ROOT / "assets" / "og" / f"{slug}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), (11, 11, 12))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 14, H], fill=(178, 24, 38))
    d.rectangle([60, 520, W - 60, 523], fill=(212, 165, 55))
    f_head = ImageFont.truetype(str(SRC / "fonts/oswald.ttf"), 76)
    f_head.set_variation_by_axes([700])
    f_kick = ImageFont.truetype(str(SRC / "fonts/oswald.ttf"), 30)
    f_kick.set_variation_by_axes([500])
    f_mark = ImageFont.truetype(str(SRC / "fonts/oswald.ttf"), 34)
    f_mark.set_variation_by_axes([700])
    d.text((60, 60), kicker.upper(), font=f_kick, fill=(212, 165, 55))
    # wrap title
    size = 76
    while True:
        f_head = ImageFont.truetype(str(SRC / "fonts/oswald.ttf"), size)
        f_head.set_variation_by_axes([700])
        lines, line = [], ""
        for w in title.upper().split():
            t = (line + " " + w).strip()
            if d.textlength(t, font=f_head) > W - 120:
                lines.append(line)
                line = w
            else:
                line = t
        lines.append(line)
        if len(lines) * size * 1.12 < 380 or size <= 44:
            break
        size -= 4
    y = 120
    for ln in lines:
        d.text((60, y), ln, font=f_head, fill=(242, 237, 228))
        y += int(size * 1.12)
    lx = 60
    if CONFIG.get("logo_path") and (ROOT / CONFIG["logo_path"].lstrip("/")).exists():
        lg = Image.open(ROOT / CONFIG["logo_path"].lstrip("/")).convert("RGB").resize((64, 64), Image.LANCZOS)
        im.paste(lg, (60, 545))
        lx = 140
    d.text((lx, 553), "IRON & AMEN", font=f_mark, fill=(242, 237, 228))
    d.text((W - 60 - d.textlength("Free on the App Store", font=f_kick), 550), "Free on the App Store", font=f_kick, fill=(212, 165, 55))
    im.save(out, "PNG")
    return True

# ----------------------------------------------------------------- link audit

def audit_links(written: dict[str, str]):
    """Return (rows, broken). Only checks links that point inside the site."""
    known = set()
    for rel in written:
        p = "/" + rel
        known.add(p)
        if rel.endswith("index.html"):
            known.add("/" + rel[: -len("index.html")])
    for extra in ["privacy.html", "support.html", "app-ads.txt"]:
        known.add("/" + extra)
    for f in (ROOT / "assets").rglob("*"):
        if f.is_file():
            known.add("/" + f.relative_to(ROOT).as_posix())
    rows, broken = [], []
    for rel, page in written.items():
        if not rel.endswith(".html"):
            continue
        src = "/" + (rel[: -len("index.html")] if rel.endswith("index.html") else rel)
        main = re.search(r'<main id="main">(.*)</main>', page, re.S)
        scope = main.group(1) if main else page
        prose = re.search(r'<div class="prose"[^>]*>(.*?)</div>\s*(?:<section class="faq"|<section class="refs"|<aside class="author-box"|</div>)', scope, re.S)
        for m in re.finditer(r'<a [^>]*href="([^"#?]*)(?:[#?][^"]*)?"[^>]*>(.*?)</a>', scope, re.S):
            href, anchor = m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).strip()
            if not href.startswith(BASE_PATH + "/") and not (BASE_PATH == "" and href.startswith("/")):
                continue
            target = href[len(BASE_PATH):] or "/"
            in_body = bool(prose and m.group(0) in prose.group(1))
            ok = target in known or (target.rstrip("/") + "/") in known
            rows.append({"source": src, "destination": target, "anchor": anchor, "in_body": in_body, "ok": ok})
            if not ok:
                broken.append((src, target, anchor))
    return rows, broken

# ----------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="render scheduled posts too (noindex); do not commit the result")
    ap.add_argument("--check", action="store_true", help="exit non-zero on broken internal links")
    args = ap.parse_args()

    posts, skipped = load_posts(args.preview)
    for p in posts:
        p["_minutes"] = max(1, math.ceil(words(markdown.markdown(p["_body"])) / 230))
        social_card(p["slug"], p.get("card_title") or p["title"], CATS[p["category"]]["name"])
    social_card("og-default", "Build your body. Strengthen your faith.", "Christian strength training")
    og_default = ROOT / "assets/og/og-default.png"
    (ROOT / "assets/img").mkdir(parents=True, exist_ok=True)
    shutil.copy(og_default, ROOT / "assets/img/og-default.png")

    written: dict[str, str] = {}

    def emit(rel: str, content: str):
        written[rel] = content

    sm = []
    for p in posts:
        emit(f"blog/{p['slug']}/index.html", render_post(p, posts))
        if not p["_preview_only"]:
            sm.append((p["path"], p["updated"]))
    live = [p for p in posts if not p["_preview_only"]]

    for f in sorted((SRC / "pages").glob("*.md")):
        meta, body = read_source(f)
        path = meta["permalink"]
        rel = "index.html" if path == "/" else path.strip("/") + "/index.html"
        emit(rel, render_page(meta, body, live))
        sm.append((path, to_date(meta.get("updated", TODAY))))

    emit("blog/index.html", render_blog_index(live))
    sm.append(("/blog/", live[0]["date"] if live else TODAY))
    for key in CATS:
        emit(f"blog/category/{key}/index.html", render_category(key, live))
        if any(p["category"] == key for p in live):
            sm.append((f"/blog/category/{key}/", TODAY))
    for a in AUTHORS.values():
        emit(f"author/{a['slug']}/index.html", render_author(a, live))
        sm.append((f"/author/{a['slug']}/", TODAY))
    sm.append(("/support.html", TODAY))
    emit("404.html", render_404())
    emit("sitemap.xml", sitemap(sm))
    emit("feed.xml", rss(live))
    emit("robots.txt", robots())

    # write, and remove files this builder made before but no longer makes
    old = set(json.loads(MANIFEST.read_text())) if MANIFEST.exists() else set()
    for rel, content in written.items():
        if rel in PROTECTED:
            raise SystemExit(f"refusing to overwrite protected file {rel}")
        out = ROOT / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")
    for rel in old - set(written):
        f = ROOT / rel
        if f.exists() and rel not in PROTECTED:
            f.unlink()
    MANIFEST.write_text(json.dumps(sorted(written), indent=0))

    rows, broken = audit_links(written)
    if not args.preview:
        write_link_db(rows, live)

    print(f"Built {len(written)} files: {len(live)} live posts, "
          f"{len(posts) - len(live)} preview-only, {len(skipped)} not yet due/draft.")
    for p in posts:
        flag = "PREVIEW" if p["_preview_only"] else "live"
        print(f"  [{flag}] {p['date']} /blog/{p['slug']}/  ~{p['_words']} words")
    if broken:
        print("BROKEN INTERNAL LINKS:")
        for b in broken:
            print("  ", b)
        if args.check:
            sys.exit(1)
    else:
        print("Internal links: all OK")


def write_link_db(rows, live):
    import csv
    SEO.mkdir(exist_ok=True)
    cat_of = {p["path"]: p["category"] for p in live}
    path = SEO / "internal_links.csv"
    prev = {}
    if path.exists():
        with path.open() as fh:
            for r in csv.DictReader(fh):
                prev[(r["source_url"], r["destination_url"], r["anchor_text"])] = r.get("first_seen", "")
    body_rows = [r for r in rows if r["in_body"]]
    with path.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["source_url", "destination_url", "anchor_text", "relationship", "status", "first_seen", "last_checked"])
        for r in sorted(body_rows, key=lambda r: (r["source"], r["destination"])):
            s, d = r["source"], r["destination"]
            if d == "/download/" or d == "/features/":
                rel = "conversion"
            elif s in cat_of and d in cat_of:
                rel = "same-cluster" if cat_of[s] == cat_of[d] else "cross-cluster"
            elif d.startswith(("/christian-fitness/", "/workout-programs/", "/exercise-guides/", "/blog/category/")):
                rel = "to-pillar"
            else:
                rel = "page"
            key = (s, d, r["anchor"])
            w.writerow([s, d, r["anchor"], rel, "ok" if r["ok"] else "BROKEN", prev.get(key) or TODAY.isoformat(), TODAY.isoformat()])
    # orphan report: live posts with no in-body link pointing at them from another post or page
    inbound = {}
    for r in body_rows:
        if r["source"] != r["destination"]:
            inbound.setdefault(r["destination"], set()).add(r["source"])
    report = ["# Internal link health", f"Checked {TODAY.isoformat()}.", "",
              "| Article | In-body links in | In-body links out |", "|---|---|---|"]
    for p in live:
        outs = len({r['destination'] for r in body_rows if r['source'] == p['path']})
        report.append(f"| {p['path']} | {len(inbound.get(p['path'], ()))} | {outs} |")
    orphans = [p["path"] for p in live if not inbound.get(p["path"])]
    report += ["", "Orphans (no in-body link from any other page): " + (", ".join(orphans) if orphans else "none"), ""]
    (SEO / "link_health.md").write_text("\n".join(report) + "\n")


if __name__ == "__main__":
    main()
