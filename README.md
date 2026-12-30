# caption-chunker

**Turn word timings into 3–4 word karaoke captions for Shorts, Reels and TikTok — no API key, no big subtitle box, Python standard library only.**

Big paragraph subtitles kill retention on vertical video. The caption style that works is 3–4 words at a time, timed to the narration, with the active word highlighted. caption-chunker takes the word timestamps you already get from Whisper / faster-whisper (or just your script + duration) and emits ready-to-burn `.ass`, `.srt`, `.vtt` or `.json` captions.

```
This missile launches from   a moving train.   It can fly 2000 km.
        0.00–1.45               1.45–2.35            2.90–4.20
```

## Quick start (10 seconds)

```bash
git clone https://github.com/Guptaji-ai/caption-chunker
cd caption-chunker

# From Whisper word timestamps -> karaoke ASS for ffmpeg burn-in
python3 -m caption_chunker examples/words.json --format ass -o captions.ass

# No timestamps? Script + duration works too (timings approximate)
python3 -m caption_chunker --text "Papa ne kabhi apni thakan nahi ginayi" \
    --duration 4.5 --hinglish --format srt
```

Burn the ASS into a vertical video:

```bash
ffmpeg -i input.mp4 -vf "ass=captions.ass" -c:a copy output.mp4
# ffmpeg needs libass; on macOS: brew install ffmpeg-full
```

Optional install as a command: `pip install .` then use `caption-chunker …`.

## Why the chunks look right

Naive "every 4 words" splitting produces orphans and broken phrases. caption-chunker applies, in order:

1. **Never cross a sentence end or a long pause** (`--pause-break 0.45`)
2. **Caps**: `--max-words 4`, `--max-chars 26`, `--max-duration 2.2`
3. **Keep number + unit together** — `2000 km` never splits
4. **Hinglish mode** (`--hinglish`) keeps pairs like `nahi hai`, `dil tha`, `ho gaya` together for Roman Hindi/Urdu shayari captions
5. **No 1-word orphans** — a trailing single word merges backwards

## Input formats

- Whisper / faster-whisper JSON: `{"segments": [{"words": [{"word", "start", "end"}]}]}`
- Flat word list: `{"words": [...]}`
- Segments without word timings (even-split inside the segment)
- Plain script text with `--duration` (time split proportional to word length)

## Output formats

| Format | Use |
|---|---|
| `ass` | Karaoke burn-in with ffmpeg, 1080×1920, active word highlighted |
| `srt` / `vtt` | Upload as a caption track |
| `json` | Feed your own renderer (HyperFrames, Remotion, custom stack) |

## Tests

```bash
python3 -m pytest tests/ -q   # or: python3 -m unittest discover tests
```

## How this was built (clean-room note)

This is an original implementation from the [clipvault.ae](https://www.youtube.com/@Clipvaultdotae) video pipeline, where 3–4 word timed captions are a hard quality rule across English explainers and Hindi shayari. The *behaviour* of public word-by-word caption tools was observed and re-implemented from scratch; no code was copied from any other project.

## Licence

MIT — use it in monetised videos, no attribution required (a star is appreciated ⭐).
