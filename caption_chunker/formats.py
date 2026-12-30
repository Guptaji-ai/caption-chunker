"""Render chunks as SRT, WebVTT, ASS (karaoke) or JSON."""
from __future__ import annotations

import json

from .core import Chunk


def _srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _ass_time(t: float) -> str:
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360_000)
    m, cs = divmod(cs, 6_000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def to_srt(chunks: list[Chunk]) -> str:
    blocks = [
        f"{i}\n{_srt_time(c.start)} --> {_srt_time(c.end)}\n{c.text}\n"
        for i, c in enumerate(chunks, 1)
    ]
    return "\n".join(blocks)


def to_vtt(chunks: list[Chunk]) -> str:
    body = "\n".join(
        f"{_srt_time(c.start).replace(',', '.')} --> "
        f"{_srt_time(c.end).replace(',', '.')}\n{c.text}\n"
        for c in chunks
    )
    return "WEBVTT\n\n" + body


def to_ass(chunks: list[Chunk], *, width: int = 1080, height: int = 1920,
           font_size: int = 64) -> str:
    """ASS with per-word karaoke timing (\\k centiseconds).

    Burn in with: ffmpeg -i in.mp4 -vf "ass=captions.ass" out.mp4
    (ffmpeg must be built with libass; on macOS: brew install ffmpeg-full)
    """
    header = f"""[Script Info]
Title: caption-chunker
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{font_size},&H0000FFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,2,2,60,60,420,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for c in chunks:
        karaoke = "".join(
            "{\\k%d}%s " % (max(1, int(round((w.end - w.start) * 100))), w.text.strip())
            for w in c.words
        ).strip()
        lines.append(
            f"Dialogue: 0,{_ass_time(c.start)},{_ass_time(c.end)},"
            f"Default,,0,0,0,,{karaoke}"
        )
    return header + "\n".join(lines) + "\n"


def to_json(chunks: list[Chunk]) -> str:
    return json.dumps([c.to_dict() for c in chunks], indent=2, ensure_ascii=False) + "\n"
