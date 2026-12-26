"""Listen to every voice line with Whisper (faster-whisper, free, runs on your computer) and flag wrong words.

    python <skill>/scripts/check_voice.py <slug>

A line FAILS when what Whisper heard differs from the script by more than a word or two.
Redo the failed lines with: python <skill>/scripts/voice.py <slug> <line numbers>
The first run downloads the small English model (about 140 MB).
"""
import difflib
import os
import re
import subprocess
import sys

import numpy as np

from common import PROJECT, die, read_script

NUM = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven",
       "8": "eight", "9": "nine", "10": "ten"}


def words(t):
    ws = re.findall(r"[a-z0-9']+", t.lower().replace("’", "'"))
    return [NUM.get(w, w) for w in ws]


def pcm(path):
    """Decode with FFmpeg to 16 kHz mono (works whatever PyAV version is installed)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768.0


def main():
    if len(sys.argv) != 2:
        die("usage: check_voice.py <slug>")
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        die("faster-whisper is missing. Install it with: pip install faster-whisper")
    slug = sys.argv[1]
    model = WhisperModel("base.en", device="cpu", compute_type="int8")
    bad = []
    for ln in read_script(slug):
        key = f'{ln["i"]:03d}'
        mp3 = os.path.join(PROJECT, "public", "voice", slug, key + ".mp3")
        if not os.path.exists(mp3):
            die(f"line {ln['i']} has no voice yet. Run voice.py {slug} first.")
        segs, _ = model.transcribe(pcm(mp3), language="en", beam_size=5)
        heard = " ".join(s.text for s in segs).strip()
        a, b = words(ln["text"]), words(heard)
        sm = difflib.SequenceMatcher(None, a, b)
        score = sm.ratio()
        diffs = [f'"{" ".join(a[i1:i2])}" -> "{" ".join(b[j1:j2])}"' for op, i1, i2, j1, j2 in sm.get_opcodes()
                 if op != "equal"]
        ok = score >= 0.9 and len(diffs) <= 1
        print(f'  {key} {"ok  " if ok else "FAIL"} {score:.2f}  {"; ".join(diffs)}')
        if not ok:
            bad.append(ln["i"])
    if bad:
        print(f"\n{len(bad)} line(s) to check: {' '.join(map(str, bad))}")
        print("Listen to them. If the voice really said the wrong word, rephrase that line or redo it with voice.py.")
        sys.exit(1)
    print("\nAll lines heard as written.")


if __name__ == "__main__":
    main()
