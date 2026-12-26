"""Check page: one still per script line (taken when all its pop-ups are on screen), all on one picture.

    python <skill>/scripts/check_frames.py <slug>

Writes out/<slug>/check.png. Then LOOK at that picture (Claude: open it with the Read tool) and check:
  - nothing runs off the edge (text, hats, hands)          - no frame is empty or only background
  - pop-ups do not cover a face or the caption             - every pop-up matches what is being said
The script also flags frames where something touches the edge of the picture.
"""
import json
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from common import PROJECT, SKILL, die


def touches_edge(img, bg, band=4, tol=60, share=0.002):
    """True when non-background pixels sit in the outer band (something is cut at the edge)."""
    im = img.convert("RGB")
    w, h = im.size
    bgc = tuple(int(bg[i:i + 2], 16) for i in (1, 3, 5))
    px = im.load()
    sides = {"top": [(x, y) for y in range(band) for x in range(0, w, 3)],
             "left": [(x, y) for x in range(band) for y in range(0, h, 3)],
             "right": [(w - 1 - x, y) for x in range(band) for y in range(0, h, 3)]}
    hit = []
    for name, pts in sides.items():
        n = sum(1 for p in pts if sum(abs(a - b) for a, b in zip(px[p], bgc)) > tol)
        if n > len(pts) * share:
            hit.append(name)
    return hit


def main():
    if len(sys.argv) != 2:
        die("usage: check_frames.py <slug>")
    slug = sys.argv[1]
    ep_path = os.path.join(PROJECT, "src", "episode.json")
    with open(ep_path, encoding="utf8") as f:
        ep = json.load(f)
    if ep.get("slug") != slug:
        die(f"src/episode.json is for '{ep.get('slug')}'. Run build.py {slug} first.")
    frames = [ln["from"] + ln["dur"] - 4 for ln in ep["lines"]]
    out = os.path.join(PROJECT, "out", slug, "stills")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    r = subprocess.run(["node", os.path.join(SKILL, "scripts", "stills.mjs"), out, *map(str, frames)], cwd=PROJECT)
    if r.returncode:
        die("rendering the stills failed (see the error above)")

    cols = 6 if ep["height"] > ep["width"] else 4
    tw = 300 if cols == 6 else 440
    th = round(tw * ep["height"] / ep["width"])
    rows = -(-len(frames) // cols)
    sheet = Image.new("RGB", (cols * (tw + 16) + 16, rows * (th + 64) + 16), "#2a2a2a")
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    flags = []
    for k, (ln, fr) in enumerate(zip(ep["lines"], frames)):
        img = Image.open(os.path.join(out, f"f{fr:06d}.png"))
        edge = touches_edge(img, ep["colors"]["bg"])
        if edge:
            flags.append(f'line {ln["i"]}: something touches the {", ".join(edge)} edge')
        x, y = 16 + (k % cols) * (tw + 16), 16 + (k // cols) * (th + 64)
        sheet.paste(img.resize((tw, th)), (x, y))
        if edge:
            d.rectangle([x - 4, y - 4, x + tw + 3, y + th + 3], outline="#ff3b30", width=4)
        d.text((x, y + th + 8), f'{ln["i"]}. {ln["host"]}: {ln["text"][:20]}', fill="#ffffff", font=font)
    path = os.path.join(PROJECT, "out", slug, "check.png")
    sheet.save(path)
    print(f"check page: {path}")
    print("\n".join("  EDGE " + f for f in flags) if flags else "  no frame touches the edge")


if __name__ == "__main__":
    main()
