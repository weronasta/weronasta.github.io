#!/usr/bin/env python3
"""Build the static site from the Design canvas export.

Usage:
    python3 tools/build.py --src <canvas project dir> [--img <dir of original images>]

<canvas project dir> holds Home.dc.html, Main.dc.html, Research.dc.html and
Blueprint.dc.html as exported from the canvas. <dir of original images> holds
each canvas upload as <blob id>.png; images are only regenerated when given.

The canvas markup is kept as the designer wrote it. This script only:
  * strips the canvas runtime (<x-dc>, <helmet>, <sc-if>, {{ }} holes, scripts),
  * inlines tools/site.css plus each page's own rules into <head>,
  * rewrites links between artboards to real URLs,
  * swaps /_blob/<id> uploads for responsive, lazy-loaded WebP files.
Needs Pillow (pip install Pillow).
"""
import argparse
import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://weronasta.github.io"
NAME = "Weronika Stachurska-Magnuszewska"

PAGES = {
    "Home.dc.html": {
        "out": "index.html",
        "url": "/",
        "title": f"{NAME}, Senior Product Designer",
        "desc": "Senior Product Designer for health and nutrition apps. I turn user research into products people come back to.",
    },
    "Main.dc.html": {
        "out": "work/start-and-physical-health/index.html",
        "url": "/work/start-and-physical-health/",
        "title": f"Redesign of Start and Physical Health · {NAME}",
        "desc": "Merging nutrition and activity into one area, and a home screen tailored to each user’s onboarding choice.",
    },
    "Research.dc.html": {
        "out": "work/nutrition-research/index.html",
        "url": "/work/nutrition-research/",
        "title": f"What 18 users and their dietitians taught us · {NAME}",
        "desc": "Mixed-methods research that led to a barcode scanner, better AI meal analysis and a new direction for user care.",
    },
    "Blueprint.dc.html": {
        "out": "work/care-blueprint/index.html",
        "url": "/work/care-blueprint/",
        "title": f"Care Blueprint: A User’s First 30 Days · {NAME}",
        "desc": "A 30-day care journey, with over 80% of its steps built on existing features.",
    },
}

# Canvas upload id -> (file name, kind). Kind picks the widths and `sizes`.
IMAGES = {
    "0190f156615d65a1e8f40189041a27a3": ("start-personal-development", "phone"),
    "c372c9af1989df4d85e0f55e355d513d": ("start-physical-health", "phone"),
    "1a005d6774d68ba0c662db0d42e99e33": ("start-mental-health", "phone"),
    "f50ee5f045f5d0c3b49fddfd34e553ba": ("start-empty", "phone"),
    "86b9bdc9a6f49f5adef1e9de707c8e43": ("old-start", "phone"),
    "6783dde9acf969cf49898a3660d04559": ("old-achieve", "phone"),
    "0522870bf4232adeb783a3b4f16351af": ("achieve-first-version", "phone"),
    "6b48500892346463d8febabfab83163a": ("achieve-second-version", "phone"),
    "a9a7dc0ed8ea3f46b1f7cb2626558f70": ("achieve-final-version", "phone"),
    "fcdcfe3b460f3e2dfe0635442a9ef5bd": ("onboarding", "phone"),
    "aa1288fbb1d7eccf17e5fab13a9afe38": ("widget-explored-1", "card"),
    "6456a8c9c184270c866027b1f9f59dbf": ("widget-explored-2", "card"),
    "83b426fae0c126a6b6201a4327a9aba3": ("widget-explored-3", "card"),
    "cbf5c5db3221568070644e4d77a5e427": ("widget-final-1", "card"),
    "d95cdfd5d9796d0a68d7b00421e9fedc": ("widget-final-2", "card"),
    "90ff68b7a1bab29b55395b8b871437ef": ("widget-final-3", "card"),
    "9d4c157d14f8cc5a9f11e1b59af33e61": ("desktop-first-version", "desk"),
    "09e40a62b351208c1ebd02fb6153c58d": ("desktop-second-version", "desk"),
    "75d18c2abdd12893a5248aad2a22da0a": ("desktop-final-version", "deskbig"),
    "030a822d2334cbc4a4b1b75cc7f1d958": ("shopping-list", "phone"),
    "944b595e4b2ceeba673a3b97d0686de1": ("copy-meal", "phone"),
    "ccef8295702e8da152f471aaa5093e99": ("barcode-scanner", "phone"),
}
KINDS = {
    "phone": ([360, 720], "(max-width: 760px) 50vw, 280px"),
    "card": ([400, 800], "(max-width: 760px) 33vw, 360px"),
    "desk": ([700, 1200], "(max-width: 1180px) 50vw, 340px"),
    "deskbig": ([900, 1600], "(max-width: 1180px) 95vw, 62vw"),
}
IMG_DIR = ROOT / "assets" / "img"

# Rules every canvas page repeats; they live in tools/site.css instead.
SHARED_RULES = (
    "body{margin:0;background:var(--background)}",
    "a{color:var(--text);",
    "a:focus-visible{",
    ".skip{",
    "@media (max-width:760px){div .display{",
)


def build_images(src_dir):
    from PIL import Image

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for blob, (name, kind) in IMAGES.items():
        im = Image.open(src_dir / f"{blob}.png")
        im.load()
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGBA")
        for w in KINDS[kind][0]:
            w = min(w, im.width)
            h = round(im.height * w / im.width)
            out = im.resize((w, h), Image.LANCZOS) if w != im.width else im
            out.save(IMG_DIR / f"{name}-{w}.webp", "WEBP", quality=82, method=6)
        print(f"  {name}: {im.width}x{im.height}")


def image_info(blob):
    from PIL import Image

    name, kind = IMAGES[blob]
    widths, sizes = KINDS[kind]
    files = []
    for w in widths:
        f = IMG_DIR / f"{name}-{w}.webp"
        if not f.exists():
            # Smaller original than the target width: use the largest file made.
            cands = sorted(IMG_DIR.glob(f"{name}-*.webp"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
            f = cands[-1]
        if f not in files:
            files.append(f)
    with Image.open(files[-1]) as im:
        size = im.size
    srcset = ", ".join(f"/assets/img/{f.name} {f.stem.rsplit('-', 1)[1]}w" for f in files)
    return f"/assets/img/{files[-1].name}", srcset, sizes, size


def swap_image(m):
    before, blob, after = m.group(1), m.group(2), m.group(3)
    if blob not in IMAGES:
        sys.exit(f"Unknown image /_blob/{blob}: add it to IMAGES")
    src, srcset, sizes, (w, h) = image_info(blob)
    attrs = before + after
    extra = f' srcset="{srcset}" sizes="{sizes}"'
    if "width=" not in attrs:
        extra += f' width="{w}" height="{h}"'
    extra += ' loading="lazy" decoding="async"'
    return f'<img {before}src="{src}"{extra}{after}>'


def convert(text, links):
    title = re.search(r"<title>(.*?)</title>", text, re.S).group(1)
    body = re.search(r"<x-dc>(.*)</x-dc>", text, re.S).group(1)

    style = re.search(r"<helmet>.*?<style>(.*?)</style>.*?</helmet>", body, re.S).group(1)
    page_css = "\n".join(
        line for line in style.strip().splitlines() if line.strip() and not line.startswith(SHARED_RULES)
    )
    body = re.sub(r"<helmet>.*?</helmet>\s*", "", body, flags=re.S)

    # Canvas runtime: show every part, use the default (Ocean) palette.
    body = re.sub(r"</?sc-if[^>]*>", "", body)
    body = body.replace('<div data-theme="{{ theme }}" style="{{ own }}">', "<div>")
    if "{{" in body:
        sys.exit("Unhandled {{ }} hole: " + re.search(r".{40}\{\{.{40}", body).group(0))

    # Sections that don't exist yet: About, Contact and the CV download.
    body = re.sub(r'<a href="#(about|contact)"[^>]*>[^<]*</a>', "", body)
    body = re.sub(r'<a class="btn b2" href="#cv">[^<]*</a>', "", body)

    # Links between artboards. "Work" links land on the project list.
    body = re.sub(
        r'href="Home\.dc\.html"( style="[^"]*">)(Work|← All work|Back to all work)<',
        r'href="/#work"\1\2<',
        body,
    )
    for src, url in links.items():
        body = body.replace(f'href="{src}"', f'href="{url}"')
    if ".dc.html" in body:
        sys.exit("Unmapped artboard link: " + re.search(r'href="[^"]*\.dc\.html"', body).group(0))

    body = re.sub(r'<img ([^>]*?)src="/_blob/([0-9a-f]+)"([^>]*)>', swap_image, body)
    return title, page_css, body.strip()


def page(meta, page_css, body, site_css):
    css = site_css + ("\n" + page_css if page_css else "")
    t, d = html.escape(meta["title"]), html.escape(meta["desc"])
    url = SITE + meta["url"]
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:image" content="{SITE}/assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#d6e6eb">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preload" href="/assets/fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/host-grotesk-latin.woff2" as="font" type="font/woff2" crossorigin>
<style>
{css}
</style>
<script src="/assets/js/analytics.js" defer></script>
</head>
<body>
{body}
</body>
</html>
"""


NOT_FOUND = """<div class="body" style="position: relative; color: var(--text); background: var(--background); min-height: 100vh; display: flex; flex-direction: column">
<a class="skip" href="#main">Skip to content</a>
<header style="background: var(--accent-soft); display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 32px; padding: 16px clamp(20px, 5.5vw, 80px)">
<a href="/" style="padding: 10px 0; font-weight: 500; text-decoration: none">Weronika Stachurska-Magnuszewska</a>
<nav aria-label="Main" style="display: flex; gap: 32px"><a href="/#work" style="padding: 10px 0; text-decoration: none">Work</a></nav>
</header>
<main id="main" style="flex: 1; background: var(--accent-soft); padding: clamp(40px, 6vw, 96px) clamp(20px, 5.5vw, 80px); display: flex; flex-direction: column; align-items: flex-start; gap: 22px">
<p class="label" style="margin: 0; color: var(--accent)">404</p>
<h1 class="display" style="margin: 0; text-wrap: balance">This page doesn’t exist</h1>
<p style="margin: 0; max-width: 32em">It may have moved when the portfolio was redesigned.</p>
<a href="/#work" style="margin-top: 14px; display: inline-flex; align-items: center; min-height: 56px; box-sizing: border-box; padding: 0 30px; border-radius: 999px; font-weight: 500; text-decoration: none; background: var(--accent); color: var(--on-accent)">See my work</a>
</main>
<footer style="padding: 16px clamp(20px, 5.5vw, 80px) 40px; display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px 32px">
<a href="/" style="padding: 10px 0">Back to home</a><span style="padding: 10px 0">Designed and built by me, 2026</span>
</footer>
</div>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True, type=pathlib.Path, help="canvas project dir with the .dc.html files")
    ap.add_argument("--img", type=pathlib.Path, help="dir of original images named <blob id>.png")
    args = ap.parse_args()

    if args.img:
        print("Images:")
        build_images(args.img)

    site_css = (ROOT / "tools" / "site.css").read_text().strip()
    links = {src: meta["url"] for src, meta in PAGES.items()}
    print("Pages:")
    for src, meta in PAGES.items():
        _, page_css, body = convert((args.src / src).read_text(), links)
        out = ROOT / meta["out"]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(meta, page_css, body, site_css))
        print(f"  {meta['out']}: {out.stat().st_size // 1024} KB")

    meta = {"url": "/404.html", "title": f"Page not found · {NAME}", "desc": PAGES["Home.dc.html"]["desc"]}
    (ROOT / "404.html").write_text(page(meta, "", NOT_FOUND, site_css).replace(
        '<link rel="canonical"', '<meta name="robots" content="noindex">\n<link rel="canonical"'))

    urls = "\n".join(f"  <url><loc>{SITE}{m['url']}</loc></url>" for m in PAGES.values())
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n'
    )


if __name__ == "__main__":
    main()
