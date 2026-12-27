"""Arabic text helpers: digits, direction marks and balanced line wrapping."""

from __future__ import annotations

import re

RLM = "\u200f"
_ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
_TASHKEEL = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED]")
_BIDI_MARKS = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]")

WESTERN = "0123456789"
ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
PERSIAN = "۰۱۲۳۴۵۶۷۸۹"

_TO_WESTERN = str.maketrans(ARABIC_INDIC + PERSIAN, WESTERN * 2)
_TO_ARABIC = str.maketrans(WESTERN + PERSIAN, ARABIC_INDIC * 2)


def has_arabic(text: str) -> bool:
    return bool(_ARABIC.search(text))


def convert_digits(text: str, mode: str) -> str:
    """mode: 'keep', 'western' (0-9) or 'arabic' (٠-٩)."""
    if mode == "western":
        return text.translate(_TO_WESTERN)
    if mode == "arabic":
        return text.translate(_TO_ARABIC)
    if mode == "keep":
        return text
    raise ValueError(f"unknown digits mode: {mode}")


def strip_tashkeel(text: str) -> str:
    return _TASHKEEL.sub("", text)


def strip_marks(text: str) -> str:
    return _BIDI_MARKS.sub("", text)


def fix_direction(line: str) -> str:
    """Make an Arabic line read right-to-left even when it starts with a Latin
    word, a number or punctuation (e.g. "WhatsApp أطلق ميزة جديدة!")."""
    line = strip_marks(line)
    if not has_arabic(line):
        return line
    return RLM + line


def visible_len(text: str) -> int:
    return len(strip_marks(strip_tashkeel(text)))


def wrap(text: str, max_chars: int, max_lines: int = 2) -> list[str]:
    """Wrap text into at most `max_lines` lines of about `max_chars` characters,
    keeping lines balanced so the caption looks even on screen."""
    words = " ".join(text.split()).split(" ")
    if max_chars <= 0 or visible_len(" ".join(words)) <= max_chars or len(words) == 1:
        return [" ".join(words)]
    total = visible_len(" ".join(words))
    n = min(max_lines, max(2, -(-total // max_chars)))
    if n <= 1:
        return [" ".join(words)]
    best: list[str] | None = None
    best_score = None
    # try every split point (n is 2 or 3 in practice)
    def splits(ws: list[str], parts: int):
        if parts == 1:
            yield [ws]
            return
        for i in range(1, len(ws) - parts + 2):
            for rest in splits(ws[i:], parts - 1):
                yield [ws[:i]] + rest
    for parts in splits(words, n):
        lines = [" ".join(p) for p in parts]
        lens = [visible_len(ln) for ln in lines]
        over = sum(max(0, ln - max_chars) for ln in lens)
        # prefer no overflow, then balance; slightly prefer the top line shorter
        score = (over, max(lens) - min(lens), lens[0] > lens[-1])
        if best_score is None or score < best_score:
            best, best_score = lines, score
    return best or [" ".join(words)]


def prepare(text: str, *, max_chars: int = 0, digits: str = "keep",
            tashkeel: bool = True, rtl: bool = True) -> list[str]:
    """Clean one cue's text and return its display lines."""
    text = convert_digits(strip_marks(text), digits)
    if not tashkeel:
        text = strip_tashkeel(text)
    lines: list[str] = []
    for raw in text.split("\n"):
        raw = raw.strip()
        if not raw:
            continue
        lines.extend(wrap(raw, max_chars) if max_chars else [" ".join(raw.split())])
    if rtl:
        lines = [fix_direction(ln) for ln in lines]
    return lines
