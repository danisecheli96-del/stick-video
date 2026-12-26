"""Turn script + voices + pop-ups into src/episode.json, the file the Remotion video reads.

    python <skill>/scripts/build.py <slug>

stories/<slug>/pops.json (optional) lists pop-ups. Each one appears ON a spoken word:
  [{"line": 2, "word": "sunlight", "text": "Sunlight = food", "emoji": "☀️", "kind": "card"},
   {"line": 4, "word": "water", "nth": 2, "text": "WATER", "kind": "big", "until": 5}]
  line   = script line number (1 = first reply)
  word   = the spoken word it waits for (nth = which time, if the word comes twice)
  kind   = card | big | stamp           until = stays until the end of that line (default: its own line)
"""
import json
import os
import re
import subprocess
import sys

from common import PROJECT, die, load_json, read_script, save_json, story_dir, video_settings

FPS = 30
GAP = 0.25  # seconds of air after every line
SIZES = {"vertical": (1080, 1920), "wide": (1920, 1080)}


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        die(f"ffprobe could not read {path}. Is FFmpeg installed?")


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def main():
    if len(sys.argv) != 2:
        die("usage: build.py <slug>")
    slug = sys.argv[1]
    s = video_settings(slug)
    fmt = s.get("format", "vertical")
    if fmt not in SIZES:
        die(f"format must be vertical or wide, not {fmt}")
    width, height = SIZES[fmt]
    lines = read_script(slug)
    words = load_json(os.path.join(story_dir(slug), "words.json"), {})
    used = []
    for ln in lines:
        if ln["host"] not in used:
            used.append(ln["host"])
    hosts = [h for h in s["hosts"] if h["id"] in used]
    if len(hosts) > 2:
        die("a video can have one or two hosts")

    out_lines, t = [], 0
    for ln in lines:
        key = f'{ln["i"]:03d}'
        mp3 = os.path.join(PROJECT, "public", "voice", slug, key + ".mp3")
        if key not in words or not os.path.exists(mp3):
            die(f"line {ln['i']} has no voice yet. Run voice.py {slug} first.")
        d = duration(mp3) + GAP
        f0, n = round(t * FPS), max(1, round(d * FPS))
        out_lines.append({"i": ln["i"], "host": ln["host"], "text": ln["text"], "audio": f"voice/{slug}/{key}.mp3",
                          "from": f0, "dur": n, "words": words[key]["words"]})
        t += d
    total = round(t * FPS) + FPS // 2  # half a second at the end

    pops, problems = [], []
    for k, p in enumerate(load_json(os.path.join(story_dir(slug), "pops.json"), []), 1):
        li = p.get("line")
        if not isinstance(li, int) or not 1 <= li <= len(out_lines):
            problems.append(f"pop {k}: line {li} does not exist")
            continue
        L = out_lines[li - 1]
        target, nth = norm(p.get("word", "")), p.get("nth", 1)
        hits = [w for w in L["words"] if norm(w["w"]) == target]
        if len(hits) < nth:
            heard = " ".join(w["w"] for w in L["words"])
            problems.append(f'pop {k}: word "{p.get("word")}" (#{nth}) is not spoken in line {li}: "{heard}"')
            continue
        at = L["from"] + round(hits[nth - 1]["s"] * FPS)
        until = p.get("until", li)
        if not 1 <= until <= len(out_lines) or until < li:
            problems.append(f"pop {k}: until {until} must be a line at or after {li}")
            continue
        U = out_lines[until - 1]
        pops.append({"at": at, "end": U["from"] + U["dur"], "text": p.get("text", ""), "emoji": p.get("emoji"),
                     "kind": p.get("kind", "card")})
    if problems:
        print("Pop-up problems (fix pops.json, then run build.py again):")
        for x in problems:
            print("  ", x)
        sys.exit(1)

    music = None
    m = s.get("music")
    if m and os.path.exists(os.path.join(PROJECT, "public", m["src"])):
        music = {"src": m["src"], "volume": m.get("volume", 0.12)}

    ep = {"fps": FPS, "width": width, "height": height, "total": total, "colors": s["colors"],
          "hosts": [{"id": h["id"], "name": h["name"], "look": h["look"]} for h in hosts],
          "lines": out_lines, "pops": sorted(pops, key=lambda p: p["at"]), "music": music,
          "captions": s.get("captions", True), "slug": slug}
    save_json(os.path.join(PROJECT, "src", "episode.json"), ep)
    print(f"built {slug}: {len(out_lines)} lines, {len(pops)} pop-ups, {total / FPS:.1f} s, {fmt} {width}x{height}, "
          f"music {'on' if music else 'off (no public/' + (m or {}).get('src', 'music.mp3') + ')'}")
    target = s.get("seconds")
    if target and abs(total / FPS - target) > max(5, target * 0.2):
        print(f"NOTE: the target was {target} s. Shorten or lengthen the script.")


if __name__ == "__main__":
    main()
