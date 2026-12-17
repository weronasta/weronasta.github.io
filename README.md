# weronasta.github.io

Portfolio of Weronika Stachurska-Magnuszewska, served by GitHub Pages straight from this branch's files. Plain HTML and CSS, no framework, no JavaScript and no analytics.

## Pages

| URL | Source artboard |
| --- | --- |
| `/` | Home |
| `/work/start-and-physical-health/` | 1. Start and Physical Health |
| `/work/nutrition-research/` | 2. Research with 18 users |
| `/work/care-blueprint/` | 3. Care Blueprint |
| `/404.html` | (not in the design) |

## Updating from the design canvas

The pages are generated from the Design canvas "Portfolio case studies mock-up". After changing the design:

1. Export the canvas's `project/*.dc.html` files to a folder, and (only if pictures changed) its uploads as `<blob id>.png` to another.
2. Run, with Python 3 and Pillow:

   ```bash
   python3 tools/build.py --src path/to/project --img path/to/uploads
   ```

   Leave out `--img` when no picture changed. A new picture needs a line in `IMAGES` in `tools/build.py`.
3. Commit the changed files.

`tools/site.css` holds the shared tokens and type styles; the build inlines it into every page.

## License

Only the code (`tools/build.py`, `tools/site.css`, `service-worker.js`) is MIT licensed. The text, case studies, screenshots, images and design are all rights reserved and not licensed for reuse. See [LICENSE](LICENSE).

## About, Contact, CV

The design links to these, but their content doesn't exist yet, so the build leaves those links out (see "Sections that don't exist yet" in `tools/build.py`).
