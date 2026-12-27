"""Burn captions into a video with FFmpeg (libass)."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

from . import ass
from .subs import Cue


class RenderError(RuntimeError):
    pass


@dataclass
class Cover:
    """A rectangle to hide (old burned-in captions, a watermark...)."""
    x: str
    y: str
    w: str
    h: str
    mode: str = "blur"  # blur | fill
    color: str = "#000000"

    @classmethod
    def parse(cls, value: str, mode: str = "blur", color: str = "#000000") -> "Cover":
        parts = [p.strip() for p in value.replace(",", ":").split(":")]
        if len(parts) != 4 or not all(parts):
            raise ValueError("cover must be x:y:w:h, in pixels or % (e.g. 0:78%:100%:14%)")
        return cls(*parts, mode=mode, color=color)

    def box(self, width: int, height: int) -> tuple[int, int, int, int]:
        def px(v: str, total: int) -> int:
            return round(float(v[:-1]) * total / 100) if v.endswith("%") else round(float(v))
        x, y = px(self.x, width), px(self.y, height)
        w, h = px(self.w, width), px(self.h, height)
        x, y = max(0, min(x, width - 2)), max(0, min(y, height - 2))
        w, h = max(2, min(w, width - x)), max(2, min(h, height - y))
        # even sizes keep yuv420p happy
        return x - x % 2, y - y % 2, w - w % 2, h - h % 2


def ffmpeg_bin() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RenderError("FFmpeg not found. Install it (it must include libass).")
    return exe


def probe(video: str | Path) -> tuple[int, int, float]:
    exe = shutil.which("ffprobe")
    if not exe:
        raise RenderError("ffprobe not found (it comes with FFmpeg).")
    out = subprocess.run(
        [exe, "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height:stream_side_data=rotation:format=duration",
         "-of", "json", str(video)],
        capture_output=True, text=True)
    if out.returncode != 0:
        raise RenderError(f"cannot read video: {out.stderr.strip() or video}")
    data = json.loads(out.stdout or "{}")
    streams = data.get("streams") or []
    if not streams:
        raise RenderError("no video stream found")
    w, h = int(streams[0]["width"]), int(streams[0]["height"])
    rot = 0
    for sd in streams[0].get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    if abs(rot) % 180 == 90:  # phone videos recorded in portrait
        w, h = h, w
    dur = float((data.get("format") or {}).get("duration") or 0)
    return w, h, dur


def _filters(width: int, height: int, cover: Cover | None, scale: int | None) -> str:
    chain = []
    if scale:
        chain.append(f"[0:v]scale=-2:{scale}[v0]")
        src = "[v0]"
    else:
        src = "[0:v]"
    if cover:
        x, y, w, h = cover.box(width, height)
        if cover.mode == "fill":
            color = cover.color.lstrip("#")
            chain.append(f"{src}drawbox=x={x}:y={y}:w={w}:h={h}:color=0x{color}@1:t=fill[v1]")
        elif cover.mode == "blur":
            # boxblur radius must stay under half of the (chroma) plane size
            lr = max(1, min(w, h) // 2 - 1, 1)
            lr = min(lr, 40)
            cr = max(1, min(lr, min(w, h) // 4 - 1))
            chain.append(f"{src}split[base][part];[part]crop={w}:{h}:{x}:{y},"
                         f"boxblur=lr={lr}:lp=3:cr={cr}:cp=3[blur];"
                         f"[base][blur]overlay={x}:{y}[v1]")
        else:
            raise ValueError("cover mode must be blur or fill")
        src = "[v1]"
    chain.append(f"{src}ass=captions.ass:fontsdir=fonts[out]")
    return ";".join(chain)


def _prepare_dir(tmp: Path, cues: list[Cue], width: int, height: int,
                 style: ass.Style, fonts_dir: Path | None) -> None:
    (tmp / "captions.ass").write_text(ass.build(cues, width, height, style), encoding="utf-8")
    fonts = tmp / "fonts"
    fonts.mkdir()
    bundled = resources.files("arabic_captions") / "fonts"
    for f in bundled.iterdir():
        if f.name.lower().endswith((".ttf", ".otf")):
            (fonts / f.name).write_bytes(f.read_bytes())
    if fonts_dir:
        for f in Path(fonts_dir).iterdir():
            if f.suffix.lower() in (".ttf", ".otf"):
                shutil.copy(f, fonts / f.name)


def _run(cmd: list[str], cwd: Path, quiet: bool) -> None:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=quiet, text=True)
    if proc.returncode != 0:
        tail = (proc.stderr or "").strip().splitlines()[-8:] if quiet else []
        raise RenderError("FFmpeg failed" + (":\n" + "\n".join(tail) if tail else ""))


def output_size(width: int, height: int, scale: int | None) -> tuple[int, int]:
    if not scale:
        return width, height
    w = round(width * scale / height)
    return w - w % 2, scale


def burn(video: str | Path, cues: list[Cue], output: str | Path, style: ass.Style,
         cover: Cover | None = None, crf: int = 18, preset: str = "medium",
         scale: int | None = None, fonts_dir: Path | None = None,
         quiet: bool = True) -> Path:
    video, output = Path(video).resolve(), Path(output).resolve()
    if video == output:
        raise RenderError("output must be a different file than the input video")
    w, h, _ = probe(video)
    ow, oh = output_size(w, h, scale)
    if cover and scale:
        # cover is given in source pixels or %, convert to output pixels
        x, y, cw, ch = cover.box(w, h)
        f = oh / h
        cover = Cover(str(round(x * f)), str(round(y * f)), str(round(cw * f)),
                      str(round(ch * f)), cover.mode, cover.color)
    with tempfile.TemporaryDirectory(prefix="arcap-") as t:
        tmp = Path(t)
        _prepare_dir(tmp, cues, ow, oh, style, fonts_dir)
        cmd = [ffmpeg_bin(), "-hide_banner", "-y", "-i", str(video),
               "-filter_complex", _filters(ow, oh, cover, scale),
               "-map", "[out]", "-map", "0:a?",
               "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
               "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
               str(output)]
        _run(cmd, tmp, quiet)
    return output


def preview(video: str | Path, cues: list[Cue], output: str | Path, at: float,
            style: ass.Style, cover: Cover | None = None,
            fonts_dir: Path | None = None, quiet: bool = True) -> Path:
    """Render one frame (PNG/JPG) at `at` seconds, to try a style quickly."""
    video, output = Path(video).resolve(), Path(output).resolve()
    w, h, _ = probe(video)
    with tempfile.TemporaryDirectory(prefix="arcap-") as t:
        tmp = Path(t)
        _prepare_dir(tmp, cues, w, h, style, fonts_dir)
        cmd = [ffmpeg_bin(), "-hide_banner", "-y", "-ss", f"{at:.3f}", "-copyts",
               "-i", str(video), "-filter_complex", _filters(w, h, cover, None),
               "-map", "[out]", "-frames:v", "1", str(output)]
        _run(cmd, tmp, quiet)
    return output
