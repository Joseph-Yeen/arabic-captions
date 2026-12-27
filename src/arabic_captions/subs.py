"""Read and write SRT and WebVTT subtitle files."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path

_TIME = re.compile(
    r"(?:(\d+):)?(\d{1,2}):(\d{1,2})[,.](\d{1,3})"
)
_ARROW = re.compile(r"\s*-->\s*")
_TAG = re.compile(r"</?(?:i|b|u|font|c|v|lang|ruby|rt|span)(?:\s[^>]*)?>", re.I)


@dataclass(frozen=True)
class Cue:
    start: int  # milliseconds
    end: int  # milliseconds
    text: str  # lines separated by "\n"

    def shifted(self, ms: int) -> "Cue":
        return replace(self, start=max(0, self.start + ms), end=max(0, self.end + ms))


def parse_time(value: str) -> int:
    m = _TIME.fullmatch(value.strip())
    if not m:
        raise ValueError(f"bad timestamp: {value!r}")
    h, mnt, s, frac = m.groups()
    ms = int(frac.ljust(3, "0"))
    return ((int(h or 0) * 60 + int(mnt)) * 60 + int(s)) * 1000 + ms


def format_time(ms: int, sep: str = ",") -> str:
    ms = max(0, int(round(ms)))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def _clean(text: str) -> str:
    text = _TAG.sub("", text)
    lines = [ln.strip() for ln in text.replace("\r", "").split("\n")]
    return "\n".join(ln for ln in lines if ln)


def parse(content: str) -> list[Cue]:
    """Parse SRT or WebVTT text into cues, sorted by start time."""
    content = content.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    cues: list[Cue] = []
    for block in re.split(r"\n\s*\n", content):
        lines = [ln for ln in block.split("\n")]
        idx = next((i for i, ln in enumerate(lines) if "-->" in ln), None)
        if idx is None:
            continue  # WEBVTT header, NOTE, STYLE or junk
        left, right = _ARROW.split(lines[idx].strip(), maxsplit=1)
        right = right.split()[0] if right.split() else right  # drop VTT cue settings
        try:
            start, end = parse_time(left), parse_time(right)
        except ValueError:
            continue
        text = _clean("\n".join(lines[idx + 1:]))
        if text:
            cues.append(Cue(start, end, text))
    cues.sort(key=lambda c: (c.start, c.end))
    return cues


def load(path: str | Path) -> list[Cue]:
    data = Path(path).read_bytes()
    for enc in ("utf-8-sig", "utf-16", "cp1256"):
        try:
            return parse(data.decode(enc))
        except UnicodeDecodeError:
            continue
    return parse(data.decode("utf-8", errors="replace"))


def to_srt(cues: list[Cue]) -> str:
    out = []
    for i, c in enumerate(cues, 1):
        out.append(f"{i}\n{format_time(c.start)} --> {format_time(c.end)}\n{c.text}\n")
    return "\n".join(out)


def to_vtt(cues: list[Cue]) -> str:
    out = ["WEBVTT\n"]
    for c in cues:
        out.append(f"{format_time(c.start, '.')} --> {format_time(c.end, '.')}\n{c.text}\n")
    return "\n".join(out)
