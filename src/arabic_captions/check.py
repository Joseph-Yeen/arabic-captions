"""Find common problems in a subtitle file before burning it."""

from __future__ import annotations

from .subs import Cue, format_time
from .text import has_arabic, visible_len


def check(cues: list[Cue], max_chars: int = 42, max_cps: float = 20.0,
          min_ms: int = 700) -> list[str]:
    problems: list[str] = []
    if not cues:
        return ["no subtitles found in the file"]
    if not any(has_arabic(c.text) for c in cues):
        problems.append("no Arabic text found (is this the right file?)")
    prev: Cue | None = None
    for i, c in enumerate(cues, 1):
        at = f"#{i} {format_time(c.start)}"
        dur = c.end - c.start
        if dur <= 0:
            problems.append(f"{at}: ends before it starts")
            continue
        if dur < min_ms:
            problems.append(f"{at}: shown for only {dur} ms")
        chars = sum(visible_len(ln) for ln in c.text.split("\n"))
        cps = chars / (dur / 1000)
        if cps > max_cps:
            problems.append(f"{at}: {cps:.0f} characters per second, hard to read (max {max_cps:g})")
        for ln in c.text.split("\n"):
            if visible_len(ln) > max_chars:
                problems.append(f"{at}: line has {visible_len(ln)} characters (max {max_chars})")
        if len(c.text.split("\n")) > 2:
            problems.append(f"{at}: more than 2 lines")
        if prev and c.start < prev.end:
            problems.append(f"{at}: overlaps the previous subtitle by {prev.end - c.start} ms")
        prev = c
    return problems


def fix_overlaps(cues: list[Cue], gap_ms: int = 40) -> list[Cue]:
    out: list[Cue] = []
    for i, c in enumerate(cues):
        end = c.end
        if i + 1 < len(cues) and end > cues[i + 1].start - gap_ms:
            end = max(c.start + 1, cues[i + 1].start - gap_ms)
        out.append(Cue(c.start, end, c.text))
    return out
