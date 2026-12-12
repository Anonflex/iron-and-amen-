#!/usr/bin/env python3
"""Brand graphics for Iron & Amen (no AI generation; typography only).

    make_graphic.py verse  --text "..." --ref "Book 1:2" --out assets/img/blog/name   (1080x1080)
    make_graphic.py pin    --title "..." --kicker "..." --out ...                      (1000x1500)
    make_graphic.py square --title "..." --kicker "..." --out ...                      (1080x1080)
    make_graphic.py optimize --in photo.jpg --out assets/img/blog/name                 (WebP 1200 + 600 wide)

Writes <out>.png and <out>.webp. Fonts are read from _blog/fonts/ in the repo.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _repo_root() -> Path:
    env = os.environ.get("IRON_AMEN_REPO")
    cands = [Path(env)] if env else []
    cwd = Path.cwd().resolve()
    cands += [cwd, *cwd.parents, *Path(__file__).resolve().parents]
    for c in cands:
        if (c / "_blog" / "config.json").exists():
            return c
    sys.exit("Can't find the iron-and-amen- repo; cd into it or set IRON_AMEN_REPO")


ROOT = _repo_root()
BLACK, RED, GOLD, WHITE, MUTED = (11, 11, 12), (178, 24, 38), (212, 165, 55), (246, 242, 234), (185, 179, 168)


def font(name, size, wght):
    f = ImageFont.truetype(str(ROOT / "_blog/fonts" / name), size)
    try:
        f.set_variation_by_axes([wght])
    except Exception:  # noqa: BLE001
        pass
    return f


def wrap(d, text, f, width):
    lines, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if d.textlength(t, font=f) > width and line:
            lines.append(line)
            line = w
        else:
            line = t
    lines.append(line)
    return lines


def fit(d, text, fname, wght, width, max_h, start, minimum, leading=1.15):
    size = start
    while size > minimum:
        f = font(fname, size, wght)
        lines = wrap(d, text, f, width)
        if len(lines) * size * leading <= max_h:
            return f, lines, size
        size -= 2
    f = font(fname, minimum, wght)
    return f, wrap(d, text, f, width), minimum


def frame(W, H):
    im = Image.new("RGB", (W, H), BLACK)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 10], fill=RED)
    return im, d


def footer(d, W, H, pad):
    f = font("oswald.ttf", 34, 700)
    d.rectangle([pad, H - 120, W - pad, H - 117], fill=GOLD)
    x = pad
    logo = ROOT / "assets/img/logo-512.png"
    if logo.exists():
        lg = Image.open(logo).convert("RGB").resize((56, 56), Image.LANCZOS)
        d._image.paste(lg, (pad, H - 100))
        x = pad + 72
    d.text((x, H - 95), "IRON & AMEN", font=f, fill=WHITE)
    s = font("oswald.ttf", 26, 500)
    t = "Your Strength. His Glory."
    d.text((W - pad - d.textlength(t, font=s), H - 90), t, font=s, fill=GOLD)


def verse(a):
    W = H = 1080
    pad = 90
    im, d = frame(W, H)
    d.text((pad, 90), "“", font=font("source-serif-4.ttf", 200, 600), fill=GOLD)
    f, lines, size = fit(d, a.text, "source-serif-4.ttf", 500, W - 2 * pad, 560, 64, 34, 1.3)
    y = 300
    for ln in lines:
        d.text((pad, y), ln, font=f, fill=WHITE)
        y += int(size * 1.3)
    r = font("oswald.ttf", 36, 600)
    d.text((pad, y + 30), (a.ref + " (KJV)").upper(), font=r, fill=GOLD)
    footer(d, W, H, pad)
    return im


def titled(a, W, H):
    pad = 80
    im, d = frame(W, H)
    k = font("oswald.ttf", 34, 500)
    d.text((pad, 110), (a.kicker or "").upper(), font=k, fill=GOLD)
    f, lines, size = fit(d, a.title.upper(), "oswald.ttf", 700, W - 2 * pad, H - 520, 130, 54, 1.08)
    y = 180
    for ln in lines:
        d.text((pad, y), ln, font=f, fill=WHITE)
        y += int(size * 1.08)
    if a.sub:
        sf, sl, ss = fit(d, a.sub, "source-serif-4.ttf", 400, W - 2 * pad, 200, 40, 28, 1.35)
        y += 50
        for ln in sl:
            d.text((pad, y), ln, font=sf, fill=MUTED)
            y += int(ss * 1.35)
    cta = font("oswald.ttf", 30, 600)
    label = "FREE ON THE APP STORE"
    d.rounded_rectangle([pad, H - 230, pad + 48 + int(d.textlength(label, font=cta)), H - 160], radius=6, fill=RED)
    d.text((pad + 24, H - 216), label, font=cta, fill=WHITE)
    footer(d, W, H, pad)
    return im


def save(im, out):
    out = ROOT / out if not Path(out).is_absolute() else Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out.with_suffix(".png"), "PNG")
    im.save(out.with_suffix(".webp"), "WEBP", quality=82, method=6)
    for p in (out.with_suffix(".png"), out.with_suffix(".webp")):
        print(f"{p.relative_to(ROOT) if ROOT in p.parents else p}  {im.size[0]}x{im.size[1]}  {p.stat().st_size // 1024} KB")


def optimize(a):
    src = Image.open(a.inp).convert("RGB")
    out = ROOT / a.out if not Path(a.out).is_absolute() else Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    for w, suffix in ((1200, ""), (600, "-600")):
        im = src.copy()
        if im.width > w:
            im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        p = out.parent / f"{out.name}{suffix}.webp"
        im.save(p, "WEBP", quality=80, method=6)
        print(f"{p}  {im.size[0]}x{im.size[1]}  {p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["verse", "pin", "square", "optimize"])
    ap.add_argument("--text")
    ap.add_argument("--ref")
    ap.add_argument("--title")
    ap.add_argument("--kicker", default="")
    ap.add_argument("--sub", default="")
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.kind == "verse":
        save(verse(a), a.out)
    elif a.kind == "pin":
        save(titled(a, 1000, 1500), a.out)
    elif a.kind == "square":
        save(titled(a, 1080, 1080), a.out)
    else:
        optimize(a)
