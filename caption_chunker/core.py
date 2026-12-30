"""Core chunking logic. Python standard library only."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

UNITS = {
    "km", "m", "cm", "mm", "kg", "g", "s", "sec", "secs", "min", "mins",
    "hr", "hrs", "%", "percent", "crore", "lakh", "million", "billion",
    "rupees", "dollars", "aed", "usd", "inr", "x", "times",
}
# Roman-Hinglish pairs that read as one unit on screen.
HINGLISH_PAIRS = {
    ("nahi", "hai"), ("nahi", "tha"), ("nahi", "thi"), ("kar", "diya"),
    ("ho", "gaya"), ("ho", "gayi"), ("aa", "gaya"), ("aa", "gayi"),
    ("chala", "gaya"), ("reh", "gaya"), ("dil", "tha"), ("kya", "hai"),
    ("kyun", "hai"), ("kab", "tak"), ("ab", "tak"), ("phir", "bhi"),
}
SENTENCE_END = (".", "!", "?", "।", "…")


@dataclass
class Word:
    text: str
    start: float
    end: float


@dataclass
class Chunk:
    text: str
    start: float
    end: float
    words: list[Word]

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "start": round(self.start, 3),
            "end": round(self.end, 3),
            "words": [
                {"word": w.text, "start": round(w.start, 3), "end": round(w.end, 3)}
                for w in self.words
            ],
        }


def _clean(token: str) -> str:
    return token.strip().strip(",;:\"'()[]{}").lower()


def _is_number(token: str) -> bool:
    return bool(re.fullmatch(r"[₹$€]?\d[\d,]*(\.\d+)?%?", token.strip()))


def _keep_together(prev: Word, nxt: Word, hinglish: bool) -> bool:
    """True when splitting between prev and nxt would look wrong."""
    a, b = _clean(prev.text), _clean(nxt.text)
    if _is_number(prev.text) and b in UNITS:
        return True
    if hinglish and (a, b) in HINGLISH_PAIRS:
        return True
    return False


def chunk_words(
    words: list[Word],
    *,
    max_words: int = 4,
    min_words: int = 2,
    max_chars: int = 26,
    pause_break: float = 0.45,
    max_duration: float = 2.2,
    hinglish: bool = False,
) -> list[Chunk]:
    """Group timed words into short on-screen caption chunks.

    Rules, in priority order: never cross a sentence end or a long
    pause; cap words/chars/duration per chunk; keep number+unit and
    (optionally) Hinglish pairs together; never leave a 1-word orphan
    at the end (merge it backwards).
    """
    if max_words < 1:
        raise ValueError("max_words must be >= 1")
    words = [w for w in words if w.text.strip()]
    if not words:
        return []

    groups: list[list[Word]] = []
    cur: list[Word] = [words[0]]

    for prev, nxt in zip(words, words[1:]):
        gap = nxt.start - prev.end
        cur_text_len = sum(len(w.text) + 1 for w in cur)
        would_exceed = (
            len(cur) >= max_words
            or cur_text_len + len(nxt.text) > max_chars
            or (nxt.end - cur[0].start) > max_duration
        )
        hard_break = prev.text.rstrip().endswith(SENTENCE_END) or gap >= pause_break
        if (hard_break or would_exceed) and not _keep_together(prev, nxt, hinglish):
            # Respect min_words unless the break is forced by sentence/pause.
            if len(cur) >= min_words or hard_break:
                groups.append(cur)
                cur = [nxt]
                continue
        cur.append(nxt)
    groups.append(cur)

    # Orphan merge: a trailing 1-word chunk joins the previous chunk,
    # unless that would cross a sentence boundary.
    if len(groups) > 1 and len(groups[-1]) == 1:
        last_word_prev = groups[-2][-1]
        if not last_word_prev.text.rstrip().endswith(SENTENCE_END):
            groups[-2].extend(groups.pop())

    return [
        Chunk(
            text=" ".join(w.text.strip() for w in g),
            start=g[0].start,
            end=g[-1].end,
            words=g,
        )
        for g in groups
    ]


def words_from_whisper(data: dict) -> list[Word]:
    """Accept Whisper / faster-whisper JSON shapes.

    Supports {"segments": [{"words": [{word,start,end}]}]},
    {"words": [...]}, and segments without word timings (even split
    inside each segment, labelled approximate by the caller).
    """
    out: list[Word] = []

    def add_word(w: dict) -> None:
        text = str(w.get("word", w.get("text", ""))).strip()
        if text:
            out.append(Word(text, float(w["start"]), float(w["end"])))

    if isinstance(data.get("words"), list):
        for w in data["words"]:
            add_word(w)
        return out
    for seg in data.get("segments", []):
        seg_words = seg.get("words") or []
        if seg_words:
            for w in seg_words:
                add_word(w)
        elif seg.get("text"):
            out.extend(
                words_from_text(
                    str(seg["text"]),
                    float(seg["end"]) - float(seg["start"]),
                    offset=float(seg["start"]),
                )
            )
    return out


def words_from_text(text: str, duration: float, *, offset: float = 0.0) -> list[Word]:
    """Approximate timings for plain script text.

    Time is split in proportion to word length (+1 per word for the
    gap), which tracks speech better than a flat even split.
    """
    tokens = text.split()
    if not tokens or duration <= 0:
        return []
    weights = [len(t) + 1 for t in tokens]
    total = sum(weights)
    out, t = [], offset
    for token, weight in zip(tokens, weights):
        span = duration * weight / total
        out.append(Word(token, t, t + span))
        t += span
    return out
