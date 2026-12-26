"""Make one voice file per script line with Kokoro (free, Apache 2.0, runs on your computer), plus the start time of every word.

    python <skill>/scripts/voice.py <slug>            only lines that are new or changed
    python <skill>/scripts/voice.py <slug> 3 7        redo lines 3 and 7
    python <skill>/scripts/voice.py --list            the English voices
    python <skill>/scripts/voice.py --sample af_heart "Hi, I'm your new host."    writes sample.mp3

Writes public/voice/<slug>/NNN.mp3 and stories/<slug>/words.json.
The first run downloads the voice model (about 340 MB) into ~/.cache/stick-video.
Set KOKORO_DIR to a folder that already holds the two model files to skip the download.
"""
import difflib
import hashlib
import os
import re
import subprocess
import sys
import urllib.request

import numpy as np

from common import PROJECT, die, load_json, read_script, save_json, story_dir, style

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODEL, VOICES = "kokoro-v1.0.onnx", "voices-v1.0.bin"
CACHE = os.environ.get("KOKORO_DIR") or os.path.join(os.path.expanduser("~"), ".cache", "stick-video")
LEVEL = 0.075  # every line leaves at the same speech level


def model_file(name):
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        print(f"downloading {name} (first time only)...", flush=True)
        urllib.request.urlretrieve(BASE + name, path + ".part")
        os.replace(path + ".part", path)
    return path


def load_voice():
    try:
        from kokoro_onnx import Kokoro
    except ImportError:
        die("kokoro-onnx is missing. Install it with: pip install kokoro-onnx")
    return Kokoro(model_file(MODEL), model_file(VOICES))


def speed(rate):
    """"+6%" -> 1.06"""
    m = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)%", str(rate or "+0%").strip())
    if not m:
        die(f'rate "{rate}": write it like "+6%" or "-3%"')
    return min(2.0, max(0.5, 1 + float(m[1]) / 100))


def speak(kokoro, text, voice, rate, path):
    if voice not in kokoro.get_voices():
        die(f'no voice called "{voice}". See them with: voice.py --list')
    x, sr = kokoro.create(text, voice=voice, speed=speed(rate), lang="en-gb" if voice[0] == "b" else "en-us")
    x = np.asarray(x, np.float32).flatten()
    loud = x[np.abs(x) > 0.01]
    if not len(loud):
        raise RuntimeError("the voice came out silent")
    x = x * (LEVEL / np.sqrt(np.mean(loud ** 2)))
    x = x * min(1.0, 0.97 / np.abs(x).max())
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-",
                    "-ar", "48000", "-b:a", "192k", path], input=x.astype("<f4").tobytes(), check=True)
    return len(x) / sr


def align(heard, script, end):
    """Put the times Whisper heard onto the script's own words; words it missed are spread between neighbours."""
    def nz(w):
        return re.sub(r"[^a-z0-9]", "", w.lower())
    sm = difflib.SequenceMatcher(None, [nz(h[0]) for h in heard], [nz(w) for w in script], autojunk=False)
    times = [None] * len(script)
    for a, b, size in sm.get_matching_blocks():
        for k in range(size):
            times[b + k] = heard[a + k][1:]
    i = 0
    while i < len(script):
        if times[i]:
            i += 1
            continue
        j = i
        while j < len(script) and not times[j]:
            j += 1
        a = times[i - 1][1] if i else 0.0
        z = times[j][0] if j < len(script) else end
        step = max(0.04, (z - a) / (j - i))
        for k in range(i, j):
            times[k] = (a + (k - i) * step, a + (k - i + 1) * step)
        i = j
    return [{"w": w, "s": round(float(s), 3), "e": round(float(max(e, s + 0.03)), 3)}
            for w, (s, e) in zip(script, times)]


def word_times(asr, path, text, end):
    from check_voice import pcm
    segs, _ = asr.transcribe(pcm(path), language="en", word_timestamps=True, initial_prompt=text)
    heard = [(w.word, w.start, w.end) for s in segs for w in s.words]
    script = [w.strip(".,!?:;\"“”()[]…") for w in text.split()]
    return align(heard, [w for w in script if re.search(r"\w", w)], end)


def main():
    if len(sys.argv) < 2:
        die("usage: voice.py <slug> [line numbers to redo]  |  --list  |  --sample <voice> \"text\"")
    if sys.argv[1] == "--list":
        print("\n".join(v for v in load_voice().get_voices() if v[0] in "ab"))
        print("\na = American, b = British; f = female, m = male")
        return
    if sys.argv[1] == "--sample":
        if len(sys.argv) != 4:
            die('usage: voice.py --sample <voice> "text"')
        speak(load_voice(), sys.argv[3], sys.argv[2], "+0%", os.path.join(PROJECT, "sample.mp3"))
        print("wrote sample.mp3")
        return

    slug, redo = sys.argv[1], {int(x) for x in sys.argv[2:]}
    hosts = {h["id"]: h for h in style()["hosts"]}
    lines = read_script(slug)
    wpath = os.path.join(story_dir(slug), "words.json")
    old = load_json(wpath, {})
    outdir = os.path.join(PROJECT, "public", "voice", slug)
    os.makedirs(outdir, exist_ok=True)
    done, todo = {}, []
    for ln in lines:
        h, key = hosts[ln["host"]], f'{ln["i"]:03d}'
        sig = hashlib.md5(f'{ln["text"]}|{h["voice"]}|{h.get("rate")}'.encode()).hexdigest()
        path = os.path.join(outdir, key + ".mp3")
        if ln["i"] not in redo and old.get(key, {}).get("sig") == sig and os.path.exists(path):
            done[key] = old[key]
        else:
            todo.append((ln, h, key, sig, path))
    if todo:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            die("faster-whisper is missing. Install it with: pip install faster-whisper")
        kokoro = load_voice()
        asr = WhisperModel("base.en", device="cpu", compute_type="int8")
        for ln, h, key, sig, path in todo:
            secs = speak(kokoro, ln["text"], h["voice"], h.get("rate"), path)
            done[key] = {"sig": sig, "words": word_times(asr, path, ln["text"], secs)}
            save_json(wpath, done)
            print(f"  {key} {h['name']}: {ln['text'][:60]}", flush=True)
    save_json(wpath, dict(sorted(done.items())))
    print(f"voice: {len(todo)} made, {len(lines) - len(todo)} unchanged")


if __name__ == "__main__":
    main()
