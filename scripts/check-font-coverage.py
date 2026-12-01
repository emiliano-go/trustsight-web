#!/usr/bin/env python3
"""Fails when a character on the page is missing from the shipped font.

The font is subsetted by hand (21.4% smaller) rather than at build time, because
Cloudflare Pages builds this project without Python tooling. That trade means a
page edit can introduce a glyph the font no longer carries, and the visitor sees
a fallback face instead. This gate makes that loud.

  python scripts/check-font-coverage.py [dist_dir]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
FONT = ROOT / "public" / "fonts" / "inter-latin-wght-normal.woff2"
LIMIT = 21 * 1024

# Symbols the page draws from a monospace fallback, never from Inter: the box
# drawing in the review-flow figure, arrows, the middot separator and NBSP.
FROM_FALLBACK = {0x00A0, 0x00B7, 0x2192, 0x2197, 0x2500, 0x2502, 0x256D, 0x256E,
                 0x256F, 0x2570}


def main() -> int:
    from fontTools.ttLib import TTFont

    font = TTFont(FONT)
    try:
        cmap = set()
        for table in font["cmap"].tables:
            cmap.update(table.cmap.keys())
    finally:
        font.close()

    used: set[int] = set()
    for page in DIST.rglob("*.html"):
        html = re.sub(r"<script[\s\S]*?</script>", "", page.read_text(encoding="utf-8"))
        used.update(ord(ch) for ch in html)

    missing = sorted(
        cp for cp in used
        if cp >= 0x20 and cp not in cmap and cp not in FROM_FALLBACK
    )
    size = FONT.stat().st_size

    problems = []
    if missing:
        sample = ", ".join(f"{chr(cp)!r} (U+{cp:04X})" for cp in missing[:8])
        problems.append(f"{len(missing)} characters used on the page are not in the font: {sample}")
    if size > LIMIT:
        problems.append(f"font is {size} B, over the {LIMIT} B budget")

    for problem in problems:
        print(f"fonts: {problem}", file=sys.stderr)
    if problems:
        return 1
    print(f"fonts: {size} B, {len(cmap)} glyphs, covers every character on the page")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
