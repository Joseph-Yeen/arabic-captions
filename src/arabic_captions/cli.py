"""Command line: arcap burn | preview | fix | convert | check."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__, ass, check as checker, subs
from .render import Cover, RenderError, burn, preview
from .text import prepare


def _style_args(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("caption style")
    g.add_argument("--font", default="tajawal",
                   help="tajawal (default), almarai, amiri, lalezar, or any font name in --fonts-dir")
    g.add_argument("--fonts-dir", type=Path, help="folder with your own .ttf/.otf fonts")
    g.add_argument("--size", type=int, default=0, help="font size in pixels (default: automatic)")
    g.add_argument("--look", choices=["outline", "shadow", "box"], default="outline",
                   help="outline (default), shadow, or box behind the text")
    g.add_argument("--color", default="#FFFFFF", help="text color, #RRGGBB")
    g.add_argument("--outline-color", default="#000000", help="outline/shadow color")
    g.add_argument("--box-color", default="#000000", help="box color for --look box")
    g.add_argument("--box-opacity", type=float, default=0.6, help="0 to 1 (default 0.6)")
    g.add_argument("--position", choices=["bottom", "center", "top"], default="bottom")
    g.add_argument("--margin", type=float, default=10.0,
                   help="distance from the bottom/top edge, in %% of the height (default 10)")
    g.add_argument("--max-chars", type=int, default=0,
                   help="characters per line before wrapping (default: automatic)")
    g.add_argument("--digits", choices=["keep", "western", "arabic"], default="keep",
                   help="keep digits, or write them as 123 (western) or ١٢٣ (arabic)")
    g.add_argument("--no-tashkeel", action="store_true", help="remove diacritics (harakat)")
    g.add_argument("--no-rtl-fix", action="store_true",
                   help="do not force right-to-left order on lines that start with Latin text")
    g.add_argument("--shift", type=float, default=0.0,
                   help="move all subtitles by this many seconds (negative = earlier)")
    c = p.add_argument_group("hide old captions")
    c.add_argument("--cover", help="area to hide, x:y:w:h in pixels or %% (e.g. 0:78%%:100%%:14%%)")
    c.add_argument("--cover-mode", choices=["blur", "fill"], default="blur")
    c.add_argument("--cover-color", default="#000000", help="color for --cover-mode fill")


def _style(a: argparse.Namespace) -> ass.Style:
    return ass.Style(font=a.font, size=a.size, color=a.color, outline_color=a.outline_color,
                     box_color=a.box_color, box_opacity=a.box_opacity, look=a.look,
                     position=a.position, margin=a.margin, max_chars=a.max_chars,
                     digits=a.digits, tashkeel=not a.no_tashkeel, rtl=not a.no_rtl_fix)


def _cues(a: argparse.Namespace) -> list[subs.Cue]:
    cues = subs.load(a.subtitles)
    if not cues:
        raise SystemExit(f"error: no subtitles found in {a.subtitles}")
    if a.shift:
        cues = [c.shifted(round(a.shift * 1000)) for c in cues]
    return cues


def _cover(a: argparse.Namespace) -> Cover | None:
    return Cover.parse(a.cover, a.cover_mode, a.cover_color) if a.cover else None


def cmd_burn(a: argparse.Namespace) -> int:
    out = a.output or Path(a.video).with_name(Path(a.video).stem + "-ar.mp4")
    burn(a.video, _cues(a), out, _style(a), cover=_cover(a), crf=a.crf, preset=a.preset,
         scale=a.height, fonts_dir=a.fonts_dir, quiet=not a.verbose)
    print(f"saved {out}")
    return 0


def cmd_preview(a: argparse.Namespace) -> int:
    cues = _cues(a)
    at = a.at if a.at is not None else (cues[0].start + cues[0].end) / 2000
    out = a.output or Path(a.video).with_name(Path(a.video).stem + "-preview.png")
    preview(a.video, cues, out, at, _style(a), cover=_cover(a), fonts_dir=a.fonts_dir,
            quiet=not a.verbose)
    print(f"saved {out} (frame at {at:.2f}s)")
    return 0


def cmd_fix(a: argparse.Namespace) -> int:
    cues = subs.load(a.subtitles)
    if a.fix_overlaps:
        cues = checker.fix_overlaps(cues)
    fixed = []
    for c in cues:
        lines = prepare(c.text, max_chars=a.max_chars, digits=a.digits,
                        tashkeel=not a.no_tashkeel, rtl=True)
        fixed.append(subs.Cue(c.start, c.end, "\n".join(lines)))
    out = a.output or Path(a.subtitles).with_name(Path(a.subtitles).stem + "-fixed.srt")
    text = subs.to_vtt(fixed) if str(out).lower().endswith(".vtt") else subs.to_srt(fixed)
    Path(out).write_text(text, encoding="utf-8")
    print(f"saved {out} ({len(fixed)} subtitles)")
    return 0


def cmd_convert(a: argparse.Namespace) -> int:
    cues = subs.load(a.subtitles)
    out = Path(a.output)
    ext = out.suffix.lower()
    if ext == ".ass":
        out.write_text(ass.build(cues, a.width, a.height_px, _style(a)), encoding="utf-8")
    elif ext == ".vtt":
        out.write_text(subs.to_vtt(cues), encoding="utf-8")
    elif ext == ".srt":
        out.write_text(subs.to_srt(cues), encoding="utf-8")
    else:
        raise SystemExit("error: output must end with .ass, .srt or .vtt")
    print(f"saved {out}")
    return 0


def cmd_check(a: argparse.Namespace) -> int:
    problems = checker.check(subs.load(a.subtitles), max_chars=a.max_chars, max_cps=a.max_cps)
    for p in problems:
        print(p)
    print("no problems found" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="arcap",
        description="Burn clean, correctly shaped Arabic captions into videos.")
    p.add_argument("--version", action="version", version=f"arcap {__version__}")
    sp = p.add_subparsers(dest="cmd", required=True)

    b = sp.add_parser("burn", help="burn subtitles into a video")
    b.add_argument("video")
    b.add_argument("subtitles", help=".srt or .vtt file")
    b.add_argument("-o", "--output", type=Path, help="output .mp4 (default: NAME-ar.mp4)")
    b.add_argument("--crf", type=int, default=18, help="quality, lower is better (default 18)")
    b.add_argument("--preset", default="medium", help="x264 preset (default medium)")
    b.add_argument("--height", type=int, help="resize to this height, e.g. 1080 or 1920")
    b.add_argument("-v", "--verbose", action="store_true", help="show FFmpeg output")
    _style_args(b)
    b.set_defaults(func=cmd_burn)

    pv = sp.add_parser("preview", help="render a single frame to try a style quickly")
    pv.add_argument("video")
    pv.add_argument("subtitles")
    pv.add_argument("--at", type=float, help="time in seconds (default: middle of the first subtitle)")
    pv.add_argument("-o", "--output", type=Path, help="output image (default: NAME-preview.png)")
    pv.add_argument("-v", "--verbose", action="store_true")
    _style_args(pv)
    pv.set_defaults(func=cmd_preview)

    f = sp.add_parser("fix", help="clean an .srt for upload (YouTube, Facebook, TikTok...)")
    f.add_argument("subtitles")
    f.add_argument("-o", "--output", type=Path, help="output .srt or .vtt")
    f.add_argument("--max-chars", type=int, default=0, help="wrap lines to this length")
    f.add_argument("--digits", choices=["keep", "western", "arabic"], default="keep")
    f.add_argument("--no-tashkeel", action="store_true")
    f.add_argument("--fix-overlaps", action="store_true", help="trim subtitles that overlap")
    f.set_defaults(func=cmd_fix)

    cv = sp.add_parser("convert", help="convert between .srt, .vtt and styled .ass")
    cv.add_argument("subtitles")
    cv.add_argument("-o", "--output", required=True)
    cv.add_argument("--width", type=int, default=1080, help="video width for .ass (default 1080)")
    cv.add_argument("--video-height", dest="height_px", type=int, default=1920,
                    help="video height for .ass (default 1920)")
    _style_args(cv)
    cv.set_defaults(func=cmd_convert)

    ck = sp.add_parser("check", help="find timing and length problems")
    ck.add_argument("subtitles")
    ck.add_argument("--max-chars", type=int, default=42)
    ck.add_argument("--max-cps", type=float, default=20.0, help="max characters per second")
    ck.set_defaults(func=cmd_check)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (RenderError, ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
