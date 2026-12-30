"""caption-chunker: 3-4 word captions for Shorts/Reels/TikTok.

Clean-room original implementation. The *behaviour* (word-timed karaoke
captions, 3-4 words at a time, no big subtitle box) was observed in
public short-video caption tools; no code was copied from any of them.
"""
from .core import Chunk, Word, chunk_words, words_from_text, words_from_whisper

__all__ = ["Chunk", "Word", "chunk_words", "words_from_text", "words_from_whisper"]
__version__ = "0.1.0"
