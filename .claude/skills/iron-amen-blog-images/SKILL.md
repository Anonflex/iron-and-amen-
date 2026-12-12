---
name: iron-amen-blog-images
description: Create Iron & Amen blog images or image-generation prompts - featured images, infographics, exercise illustrations, Pinterest pins, social graphics, app banners, Scripture graphics, workout diagrams. Use ONLY when the user asks, e.g. "Create blog images", /iron-amen-blog-images, or "make a Pinterest pin for this post". Never run automatically.
---

# Iron & Amen blog images

Runs only on request. Read `references/image-brief.md` (brand + modesty rules) before making or describing any image.

## What can be made, and how

| Asset | How | Honest label |
|---|---|---|
| Scripture graphics, quote cards, Pinterest pins, social banners, text infographics, workout tables/diagrams | Built here with `scripts/make_graphic.py` (Pillow, brand fonts and colors) | Real files, made now |
| Featured photos, exercise illustrations with people, lifestyle scenes | No photo generator in this environment unless a connected image tool exists. Write detailed prompts (template in the brief) for the user's image tool, or ask the user for their own photos | "Prompt ready", never "image created" |
| App screenshots or app banners showing the app UI | Only from real screenshots the user provides. Never mock up or invent the app's screens | — |
| Logo | Use the user's original Iron & Amen logo file only (path in `_blog/config.json` → `logo_path`). Never redraw or redesign it. If missing, ask for it | — |

Social cards (1200×630, title on brand background) are already made automatically by `_blog/build.py` for every post.

## Workflow

1. Confirm which post(s) and which asset types. Default set for "Create blog images" on a post: featured image prompt, one Scripture graphic (if the post quotes a verse), one Pinterest pin, one social square.
2. For built graphics:
   ```
   python3 .claude/skills/iron-amen-blog-images/scripts/make_graphic.py verse --text "Iron sharpeneth iron; so a man sharpeneth the countenance of his friend." --ref "Proverbs 27:17" --out assets/img/blog/iron-sharpeneth-iron-verse
   python3 .claude/skills/iron-amen-blog-images/scripts/make_graphic.py pin --title "How to Track Progressive Overload" --kicker "Workout Tracking" --out assets/img/blog/how-to-track-progressive-overload-pin
   python3 .claude/skills/iron-amen-blog-images/scripts/make_graphic.py square --title "25 KJV verses for the gym" --kicker "Christian Fitness" --out assets/img/blog/bible-verses-square
   ```
   Each writes a `.webp` (site use) and a `.png` (social upload). Verify any verse with the writer skill's `kjv_check.py` first.
3. For photo-style images: write the prompt using the template in the brief, including every modesty rule explicitly, plus filename, alt text, caption, dimensions and placement.
4. If the user provides generated or real photos: convert with `make_graphic.py optimize --in <file> --out assets/img/blog/<slug>` (WebP, 1200 px wide, plus 600 px), then set `featured_image:` and `featured_image_alt:` in the post's front matter and rebuild.
5. Look at every finished image before delivering it. Reject and redo anything that breaks the modesty rules, misspells text, or looks like generic AI art.

## Deliverable format (per image)

- Filename (lowercase, hyphens, descriptive: `push-pull-legs-split-weekly-schedule.webp`)
- Dimensions and format
- Alt text (describes the image; includes the topic naturally)
- Caption (optional)
- Placement (featured, after H2 "…", Pinterest, Instagram)
- Status: `created` (file exists) or `prompt only`

## Quality checklist

- [ ] Modesty rules met (see brief), no revealing clothing or inappropriate poses
- [ ] Brand colors and fonts; original logo only, unaltered
- [ ] No invented app screenshots or UI
- [ ] Scripture text verified KJV with reference
- [ ] WebP for the site; file under ~200 KB where possible
- [ ] Never said an image was generated when only a prompt exists
