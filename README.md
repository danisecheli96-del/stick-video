# stick-video

A free Claude Code skill by **Plug & Done**. You type one sentence, and Claude makes a finished stick figure video: script, voices, animated hosts, pop-ups timed to the spoken words, a self-check, then the render.

## Install

1. Download [stick-video.zip](../../releases/latest/download/stick-video.zip) and unzip it.
2. Put the `stick-video` folder in your skills folder:
   - Windows: `C:\Users\<you>\.claude\skills\stick-video`
   - Mac/Linux: `~/.claude/skills/stick-video`
3. Restart Claude Code.
4. Make an empty folder for your videos, open Claude Code in it and type `/stick-video`, then one sentence:

   > make a thirty second short about why plants need sunlight

Claude shows you the script first and waits for your okay.

## What you need

- Claude Code (it comes with the paid Claude plans)
- Node 18+, Python 3.10+ and FFmpeg

Claude helps you install the rest and asks before every command. The first video downloads the voice model (about 340 MB). After that, the voices run on your computer.

## Make it yours

Hosts, hats, glasses, props, colours and voices are in `style.json`. You can also just tell Claude: "give Sam a yellow hard hat and a coffee mug".

## Licences

The skill is MIT. It uses these tools, each under its own licence:

- [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) voices: Apache 2.0
- [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) and [faster-whisper](https://github.com/SYSTRAN/faster-whisper): MIT
- [Remotion](https://www.remotion.dev/docs/license): free for individuals and companies of up to 3 people; bigger companies need a paid licence
- [FFmpeg](https://ffmpeg.org/legal.html): LGPL/GPL

Use music only if you have the rights to it.
