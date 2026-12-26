"""Shared helpers for the stick-video skill. Run every script from the video project folder."""
import json
import os
import sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT = os.getcwd()


def die(msg):
    print("ERROR:", msg)
    sys.exit(1)


def style():
    with open(os.path.join(SKILL, "style.json"), encoding="utf-8-sig") as f:
        s = json.load(f)
    return s


def story_dir(slug):
    d = os.path.join(PROJECT, "stories", slug)
    if not os.path.isdir(d):
        die(f"no folder stories/{slug}. Make it and put script.txt inside.")
    return d


def video_settings(slug):
    """style.json, with stories/<slug>/video.json on top (e.g. {"format": "wide"})."""
    s = style()
    p = os.path.join(story_dir(slug), "video.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8-sig") as f:
            s.update(json.load(f))
    return s


def read_script(slug):
    """script.txt: one reply per line, `host_id|what they say`. Lines starting with # are ignored."""
    hosts = {h["id"]: h for h in style()["hosts"]}
    out = []
    with open(os.path.join(story_dir(slug), "script.txt"), encoding="utf-8-sig") as f:
        for n, raw in enumerate(f, 1):
            raw = raw.strip()
            if not raw or raw.startswith("#"):
                continue
            if "|" not in raw:
                die(f"script.txt line {n} has no `host|text`: {raw}")
            host, text = [x.strip() for x in raw.split("|", 1)]
            if host not in hosts:
                die(f"script.txt line {n}: unknown host '{host}'. Hosts in style.json: {', '.join(hosts)}")
            out.append({"i": len(out) + 1, "host": host, "text": text})
    if not out:
        die("script.txt is empty")
    return out


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8-sig") as f:  # -sig: a file saved by PowerShell starts with a BOM
        return json.load(f)


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
