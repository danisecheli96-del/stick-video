---
name: stick-video
description: Make a stick figure video (a short or a wide video) from one sentence - script, free voices, animated stick hosts, pop-ups timed to spoken words, a self-check, then the render. Use when the user asks for a stick figure video, an animated short, a faceless explainer, or types /stick-video.
---

# Stick video

One sentence in, a finished stick figure video out. You (Claude) do the work; the user reads the
script and says yes. Tools: Remotion (video from code), Kokoro (free voices that run on the computer, Apache 2.0),
faster-whisper (listens to the voices), FFmpeg (measures the sound). Everything except Claude Code is free.
Remotion is free for individuals and companies of up to 3 people; bigger companies need a license.

`<skill>` below means this skill's folder (the folder this file is in). Run every script from the
user's video project folder.

## Step 0. First time only: the project

Check, and install what is missing (ask before each command, say what it does):
- Node 18+ (`node -v`). If missing, the user installs it from nodejs.org (a normal installer).
- Python 3.10+ with `pip install kokoro-onnx faster-whisper pillow`.
- FFmpeg (`ffmpeg -version`). Windows: `winget install Gyan.FFmpeg`. Mac: `brew install ffmpeg`.

If the current folder has no `package.json`: `python <skill>/scripts/new_project.py`, then `npm install`.
Offer `npm run preview` (opens Remotion Studio in the browser; it updates as files change).

## Step 1. Two questions, then the script

Ask exactly two questions (skip any the user already answered):
1. Vertical (shorts, reels, TikTok) or wide (YouTube)?
2. One host or two?

Pick a slug (`plants-sunlight`). Write `stories/<slug>/script.txt`, one reply per line, `host_id|text`.
Host ids come from `<skill>/style.json` (default `sam` and `pip`). If the format differs from style.json,
write `stories/<slug>/video.json`: `{"format": "wide"}`.

Writing rules:
- Length: voices speak about 170 words a minute. 30 s = about 80 words. Say the count.
- First line = the hook: a problem or a surprising claim, under 12 words.
- Short sentences, at most about 9 words. Plain words. No dashes. No hype words.
- With two hosts: one explains, one asks the questions the viewer is thinking.
- Last line: one clear takeaway, or a short call to action.

**Stop here.** Show the script and the word count. Tell the user to read it out loud and cut anything
they would not say. Wait for "okay". Every later step hangs on the script.

## Step 2. Voices

`python <skill>/scripts/voice.py <slug>` (the first run downloads the voice model, about 340 MB;
finished lines are skipped when you run it again).
Then `python <skill>/scripts/check_voice.py <slug>`. For every FAIL, listen-check the diff it prints:
if the voice really said a different word, rephrase that line in script.txt (or spell it the way it is
said) and run voice.py again. Repeat until all lines pass.

## Step 3. Pop-ups on spoken words

Write `stories/<slug>/pops.json`. Every pop-up appears ON a word the host says, never on a time:
`{"line": 2, "word": "sunlight", "text": "Sunlight = food", "emoji": "☀️", "kind": "card"}`
(`kind`: card, big, stamp; `nth` if the word comes twice; `until` = keep it up to that line).
One to two pop-ups per line at most; short text (max 4 words); they must match what is said.

`python <skill>/scripts/build.py <slug>` builds `src/episode.json`. Fix any problem it lists.

## Step 4. Check before rendering (do not skip)

1. `python <skill>/scripts/check_frames.py <slug>`, then open `out/<slug>/check.png` with the Read tool
   and look at every frame: text or hands cut at the edge, an empty frame, a pop-up over a face or over
   the caption, a pop-up that does not match its line. Frames with something at the edge have a red border.
2. `python <skill>/scripts/loudness.py <slug>`: the voice must stand at least 15 LU above the music.
3. Fix (pops.json, style.json, script), build again, check again. Then tell the user in one or two lines
   what you found and fixed.

## Step 5. Render

`npx remotion render StickVideo out/<slug>.mp4`, then `python <skill>/scripts/loudness.py <slug> --final`
(sets the finished file to -14 LUFS in place). Tell the user where the file is and how long it is.

## Characters, colours, voices

All in `<skill>/style.json`. Hosts have `look`: `color`, `fill` (head), `hat` (none, cap, hardhat,
tophat, beanie), `hatColor`, `glasses`, `prop` (none, mug, phone, book, flower), `propColor`.
When the user describes a change ("yellow hard hat and a coffee mug"), edit style.json, run build.py and
let them look at the preview. Change one thing at a time. Arms are always mirror-symmetric; keep it so.

Voices: `python <skill>/scripts/voice.py --list` shows the English ones. Good first picks: `am_michael`,
`am_puck`, `am_fenrir`, `af_heart`, `af_bella`, `bf_emma`, `bm_george`. To let the user hear one:
`python <skill>/scripts/voice.py --sample af_heart "Hi, I'm your new host."` (writes `sample.mp3`).
A small speed-up often sounds livelier: `"rate": "+6%"`.

Music (optional): the user puts a track they have the rights to at `public/music.mp3`.

## Making it a series

When the user is happy with a video, offer to save what was decided into this skill, so the next video
matches: hosts, voices, colours and length go into `style.json`; their own rules (tone, topics, words to
avoid, how a video ends) go into the list below. Every fix the user asks for twice belongs there too.

## My rules

(Empty. Claude adds the user's own rules here.)
