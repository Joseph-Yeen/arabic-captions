"""Build an Advanced SubStation (.ass) file that libass renders with proper
Arabic shaping (HarfBuzz) and right-to-left order (FriBidi)."""

from __future__ import annotations

from dataclasses import dataclass

from .subs import Cue
from .text import prepare

FONTS = {
    "tajawal": "Tajawal",
    "almarai": "Almarai",
    "amiri": "Amiri",
    "lalezar": "Lalezar",
}

ALIGN = {"bottom": 2, "center": 5, "top": 8}


def ass_color(hex_color: str, alpha: int = 0) -> str:
    """'#RRGGBB' -> '&HAABBGGRR' (alpha 0 = opaque, 255 = transparent)."""
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6 or any(ch not in "0123456789abcdefABCDEF" for ch in h):
        raise ValueError(f"bad color: {hex_color!r} (use #RRGGBB)")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


@dataclass
class Style:
    font: str = "tajawal"
    size: int = 0  # pixels; 0 = automatic from the video size
    color: str = "#FFFFFF"
    outline_color: str = "#000000"
    box_color: str = "#000000"
    box_opacity: float = 0.6
    look: str = "outline"  # outline | shadow | box
    outline: float = 0  # pixels; 0 = automatic
    position: str = "bottom"  # bottom | center | top
    margin: float = 10.0  # percent of video height from the edge
    max_chars: int = 0  # 0 = automatic
    digits: str = "keep"  # keep | western | arabic
    tashkeel: bool = True
    rtl: bool = True

    def resolved(self, width: int, height: int) -> "Style":
        s = Style(**self.__dict__)
        short = min(width, height)
        if not s.size:
            s.size = max(18, round(short * 0.07))
        if not s.outline:
            s.outline = max(1.0, round(s.size * 0.07, 1))
        if not s.max_chars:
            # an average Arabic glyph (bold, with spaces) is about 0.42 em wide
            usable = width * 0.88
            s.max_chars = max(10, int(usable / (s.size * 0.42)))
        return s


def _escape(line: str) -> str:
    return line.replace("{", "\\{").replace("}", "\\}")


def _time(ms: int) -> str:
    cs = max(0, int(round(ms / 10)))
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build(cues: list[Cue], width: int, height: int, style: Style) -> str:
    s = style.resolved(width, height)
    if s.font.lower() not in FONTS and not s.font:
        raise ValueError("font name required")
    fontname = FONTS.get(s.font.lower(), s.font)
    if s.position not in ALIGN:
        raise ValueError(f"position must be one of {', '.join(ALIGN)}")

    primary = ass_color(s.color)
    if s.look == "box":
        border_style, outline, shadow = 3, max(4.0, s.size * 0.18), 0
        outline_c = ass_color(s.box_color, round((1 - s.box_opacity) * 255))
        back_c = outline_c
    elif s.look == "shadow":
        border_style, outline, shadow = 1, max(1.0, s.outline * 0.5), max(2.0, s.size * 0.06)
        outline_c = ass_color(s.outline_color)
        back_c = ass_color(s.outline_color, 96)
    elif s.look == "outline":
        border_style, outline, shadow = 1, s.outline, max(1.0, s.size * 0.03)
        outline_c = ass_color(s.outline_color)
        back_c = ass_color(s.outline_color, 128)
    else:
        raise ValueError("look must be outline, shadow or box")

    margin_v = 0 if s.position == "center" else round(height * s.margin / 100)
    margin_h = round(width * 0.05)

    head = [
        "[Script Info]",
        "; Made with arabic-captions",
        "ScriptType: v4.00+",
        f"PlayResX: {width}",
        f"PlayResY: {height}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{fontname},{s.size},{primary},{primary},{outline_c},{back_c},"
        f"-1,0,0,0,100,100,0,0,{border_style},{outline:g},{shadow:g},{ALIGN[s.position]},"
        f"{margin_h},{margin_h},{margin_v},{-1 if s.rtl else 1}",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    events = []
    for c in cues:
        lines = prepare(c.text, max_chars=s.max_chars, digits=s.digits,
                        tashkeel=s.tashkeel, rtl=s.rtl)
        if not lines or c.end <= c.start:
            continue
        text = "\\N".join(_escape(ln) for ln in lines)
        events.append(f"Dialogue: 0,{_time(c.start)},{_time(c.end)},Default,,0,0,0,,{text}")
    return "\n".join(head + events) + "\n"
