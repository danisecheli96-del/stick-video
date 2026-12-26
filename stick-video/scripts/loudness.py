"""Measure the sound with FFmpeg, so Claude can judge it without ears.

    python <skill>/scripts/loudness.py <slug>          before the render: voice vs music
    python <skill>/scripts/loudness.py <slug> --final  after the render: the finished file, fixed in place if needed

Targets (YouTube, TikTok, Reels): the finished file about -14 LUFS, peaks below -1 dBTP,
and the voice at least 15 LU louder than the music under it.
"""
import json
import math
import os
import re
import subprocess
import sys

from common import PROJECT, die

TARGET, PEAK, GAP = -14.0, -1.0, 15.0


def measure(args):
    """Integrated loudness (LUFS) and true peak (dBTP) of whatever the ffmpeg input args produce."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", tail)
    p = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", tail)
    if not i:
        die("FFmpeg could not measure the audio:\n" + r.stderr[-800:])
    return float(i.group(1)), (float(p.group(1)) if p and p.group(1) != "-inf" else -99.0)


def main():
    if len(sys.argv) < 2:
        die("usage: loudness.py <slug> [--final]")
    slug, final = sys.argv[1], "--final" in sys.argv
    with open(os.path.join(PROJECT, "src", "episode.json"), encoding="utf8") as f:
        ep = json.load(f)

    if final:
        mp4 = os.path.join(PROJECT, "out", f"{slug}.mp4")
        if not os.path.exists(mp4):
            die(f"no out/{slug}.mp4 yet. Render first.")
        lufs, peak = measure(["-i", mp4])
        print(f"finished file: {lufs:.1f} LUFS, peak {peak:.1f} dBTP (target {TARGET} LUFS, peak below {PEAK})")
        if abs(lufs - TARGET) > 1.0 or peak > PEAK:
            tmp = mp4[:-4] + ".tmp.mp4"
            subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", mp4, "-c:v", "copy",
                            "-af", f"loudnorm=I={TARGET}:TP={PEAK - 0.5}:LRA=11", "-ar", "48000", "-c:a", "aac",
                            "-b:a", "192k", tmp], check=True)
            os.replace(tmp, mp4)
            lufs, peak = measure(["-i", mp4])
            print(f"fixed in place: {lufs:.1f} LUFS, peak {peak:.1f} dBTP")
        else:
            print("ok")
        return

    # voice track: every line placed at its start time
    ins, chains = [], []
    for k, ln in enumerate(ep["lines"]):
        ins += ["-i", os.path.join(PROJECT, "public", ln["audio"])]
        ms = round(ln["from"] / ep["fps"] * 1000)
        chains.append(f"[{k}:a]adelay={ms}|{ms}[a{k}]")
    mix = "".join(f"[a{k}]" for k in range(len(ep["lines"])))
    fc = ";".join(chains) + f";{mix}amix=inputs={len(ep['lines'])}:normalize=0,ebur128=peak=true"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *ins, "-filter_complex", fc, "-f", "null", "-"],
                       capture_output=True, text=True)
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    m = re.search(r"I:\s+(-?[\d.]+) LUFS", tail)
    if not m:
        die("FFmpeg could not measure the voice:\n" + r.stderr[-800:])
    voice = float(m.group(1))
    print(f"voice: {voice:.1f} LUFS")
    if not ep.get("music"):
        print("music: none (put a track at public/music.mp3 to add one)")
        return
    secs = ep["total"] / ep["fps"]
    music, _ = measure(["-stream_loop", "-1", "-t", f"{secs:.2f}", "-i",
                        os.path.join(PROJECT, "public", ep["music"]["src"])])
    music += 20 * math.log10(max(ep["music"]["volume"], 1e-4))
    gap = voice - music
    print(f"music at volume {ep['music']['volume']}: {music:.1f} LUFS, so the voice is {gap:.1f} LU above it")
    if gap < GAP:
        new = ep["music"]["volume"] * 10 ** ((gap - GAP - 1) / 20)
        print(f"TOO LOUD: the music buries the voice. Set music volume to {new:.3f} in style.json and build again.")
        sys.exit(1)
    if gap > GAP + 12:
        print("The music is barely audible. Raise its volume a little if you want it heard.")
    print("ok")


if __name__ == "__main__":
    main()
