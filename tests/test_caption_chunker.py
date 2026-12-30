import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from caption_chunker import chunk_words, words_from_text, words_from_whisper
from caption_chunker.core import Word
from caption_chunker import formats


def timed(text, start=0.0, step=0.3):
    return [Word(t, start + i * step, start + (i + 1) * step)
            for i, t in enumerate(text.split())]


def test_max_four_words():
    chunks = chunk_words(timed("one two three four five six seven eight"))
    assert all(len(c.words) <= 4 for c in chunks)
    assert " ".join(c.text for c in chunks).split() == \
        "one two three four five six seven eight".split()


def test_pause_break():
    words = timed("hello there") + timed("new thought here", start=2.0)
    chunks = chunk_words(words)
    assert chunks[0].text == "hello there"
    assert chunks[1].start == 2.0


def test_sentence_break():
    chunks = chunk_words(timed("It worked. Then we celebrated loudly today"))
    assert chunks[0].text == "It worked."


def test_orphan_merge():
    chunks = chunk_words(timed("one two three four five"))
    assert len(chunks[-1].words) >= 2


def test_number_unit_kept_together():
    chunks = chunk_words(timed("the missile flew 2000 km without stopping once"))
    assert any("2000 km" in c.text for c in chunks)


def test_hinglish_pair():
    chunks = chunk_words(
        timed("papa ka dil tha sabse bada"), hinglish=True)
    assert any("dil tha" in c.text for c in chunks)


def test_whisper_json_shapes():
    data = {"segments": [{"start": 0, "end": 1.2, "text": "hi there friend",
                          "words": [{"word": "hi", "start": 0, "end": 0.4},
                                    {"word": "there", "start": 0.4, "end": 0.8},
                                    {"word": "friend", "start": 0.8, "end": 1.2}]}]}
    assert [w.text for w in words_from_whisper(data)] == ["hi", "there", "friend"]
    flat = {"words": [{"word": "solo", "start": 0, "end": 0.5}]}
    assert words_from_whisper(flat)[0].text == "solo"


def test_text_fallback_proportional():
    words = words_from_text("a verylongword here", 3.0)
    assert words[0].start == 0
    assert abs(words[-1].end - 3.0) < 1e-6
    assert (words[1].end - words[1].start) > (words[0].end - words[0].start)


def test_formats():
    chunks = chunk_words(timed("send this to someone you miss"))
    assert "-->" in formats.to_srt(chunks)
    assert formats.to_vtt(chunks).startswith("WEBVTT")
    ass = formats.to_ass(chunks)
    assert "\\k" in ass and "PlayResX: 1080" in ass
    parsed = json.loads(formats.to_json(chunks))
    assert parsed[0]["words"]


def test_empty_input():
    assert chunk_words([]) == []
    assert words_from_text("", 5) == []
