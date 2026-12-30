"""Command line interface.

Examples:
  caption-chunker words.json --format ass -o captions.ass
  caption-chunker --text "Papa ne kabhi apni thakan nahi ginayi" \
      --duration 6.5 --hinglish --format srt
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import formats
from .core import chunk_words, words_from_text, words_from_whisper

RENDERERS = {
    "srt": formats.to_srt,
    "vtt": formats.to_vtt,
    "ass": formats.to_ass,
    "json": formats.to_json,
}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="caption-chunker",
        description="Turn word timings (or a script) into 3-4 word "
                    "karaoke captions for Shorts / Reels / TikTok.",
    )
    p.add_argument("input", nargs="?", help="Whisper-style JSON with word timestamps")
    p.add_argument("--text", help="plain script text (needs --duration; timings approximate)")
    p.add_argument("--duration", type=float, help="narration duration in seconds for --text")
    p.add_argument("--format", choices=sorted(RENDERERS), default="srt")
    p.add_argument("-o", "--output", help="output file (default: stdout)")
    p.add_argument("--max-words", type=int, default=4)
    p.add_argument("--min-words", type=int, default=2)
    p.add_argument("--max-chars", type=int, default=26)
    p.add_argument("--pause-break", type=float, default=0.45,
                   help="pause (s) that forces a new caption")
    p.add_argument("--max-duration", type=float, default=2.2)
    p.add_argument("--hinglish", action="store_true",
                   help="keep common Roman-Hinglish word pairs together")
    args = p.parse_args(argv)

    if args.text:
        if not args.duration:
            p.error("--text needs --duration")
        words = words_from_text(args.text, args.duration)
    elif args.input:
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        words = words_from_whisper(data)
    else:
        p.error("give a Whisper JSON file or --text with --duration")

    if not words:
        print("caption-chunker: no words found in input", file=sys.stderr)
        return 1

    chunks = chunk_words(
        words,
        max_words=args.max_words,
        min_words=args.min_words,
        max_chars=args.max_chars,
        pause_break=args.pause_break,
        max_duration=args.max_duration,
        hinglish=args.hinglish,
    )
    rendered = RENDERERS[args.format](chunks)
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
        print(f"{len(chunks)} captions -> {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
