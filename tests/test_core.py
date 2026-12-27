import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from arabic_captions import ass, check, subs, text  # noqa: E402
from arabic_captions.render import Cover  # noqa: E402

SRT = """1
00:00:00,500 --> 00:00:02,000
WhatsApp أطلق ميزة جديدة!

2
00:00:02,100 --> 00:00:04,000
<i>تحديث</i> Android 16
"""

VTT = """WEBVTT

00:00.500 --> 00:02.000 align:middle
مرحبا

NOTE ignored

00:01:02.100 --> 00:01:04.000
سطر ثاني
"""


class SubsTest(unittest.TestCase):
    def test_parse_srt(self):
        cues = subs.parse(SRT)
        self.assertEqual(len(cues), 2)
        self.assertEqual((cues[0].start, cues[0].end), (500, 2000))
        self.assertEqual(cues[1].text, "تحديث Android 16")  # tags removed

    def test_parse_vtt(self):
        cues = subs.parse(VTT)
        self.assertEqual([c.text for c in cues], ["مرحبا", "سطر ثاني"])
        self.assertEqual(cues[1].start, 62100)

    def test_roundtrip(self):
        cues = subs.parse(SRT)
        self.assertEqual(subs.parse(subs.to_srt(cues)), cues)
        self.assertEqual(subs.parse(subs.to_vtt(cues)), cues)

    def test_time(self):
        self.assertEqual(subs.format_time(3723004), "01:02:03,004")
        self.assertEqual(subs.parse_time("1:02:03.4"), 3723400)

    def test_cp1256(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "a.srt"
            p.write_bytes(SRT.encode("cp1256"))
            self.assertEqual(subs.load(p)[0].text, "WhatsApp أطلق ميزة جديدة!")


class TextTest(unittest.TestCase):
    def test_digits(self):
        self.assertEqual(text.convert_digits("عام 2026", "arabic"), "عام ٢٠٢٦")
        self.assertEqual(text.convert_digits("عام ٢٠٢٦ و۵", "western"), "عام 2026 و5")

    def test_direction(self):
        self.assertTrue(text.fix_direction("WhatsApp جديد").startswith(text.RLM))
        self.assertEqual(text.fix_direction("Hello"), "Hello")
        once = text.fix_direction(text.fix_direction("Android جديد"))
        self.assertEqual(once.count(text.RLM), 1)

    def test_wrap_balanced(self):
        lines = text.wrap("الترجمة العربية بحروف متصلة وترتيب صحيح بلا ما تتقطع الكلمات", 32)
        self.assertEqual(len(lines), 2)
        self.assertLessEqual(max(map(len, lines)) - min(map(len, lines)), 10)

    def test_wrap_short(self):
        self.assertEqual(text.wrap("كلمة قصيرة", 30), ["كلمة قصيرة"])

    def test_tashkeel(self):
        self.assertEqual(text.strip_tashkeel("مَرْحَبًا"), "مرحبا")


class AssTest(unittest.TestCase):
    def test_color(self):
        self.assertEqual(ass.ass_color("#FF8800"), "&H000088FF")
        self.assertEqual(ass.ass_color("#fff", 255), "&HFFFFFFFF")
        with self.assertRaises(ValueError):
            ass.ass_color("red")

    def test_build(self):
        doc = ass.build(subs.parse(SRT), 1080, 1920, ass.Style())
        self.assertIn("PlayResX: 1080", doc)
        self.assertIn("Style: Default,Tajawal,", doc)
        self.assertTrue(doc.rstrip().splitlines()[-1].startswith("Dialogue: 0,0:00:02.10,0:00:04.00"))
        self.assertIn(text.RLM + "WhatsApp", doc)
        self.assertTrue(doc.split("Style: Default,")[1].split("\n")[0].endswith(",-1"))

    def test_escape_braces(self):
        doc = ass.build([subs.Cue(0, 1000, "نص {مهم}")], 640, 360, ass.Style())
        self.assertIn("\\{مهم\\}", doc)


class CheckTest(unittest.TestCase):
    def test_problems(self):
        cues = [subs.Cue(0, 300, "سريع"), subs.Cue(200, 2000, "تداخل")]
        found = "\n".join(check.check(cues))
        self.assertIn("only 300 ms", found)
        self.assertIn("overlaps", found)
        fixed = check.fix_overlaps(cues)
        self.assertLess(fixed[0].end, fixed[1].start)


class CoverTest(unittest.TestCase):
    def test_percent(self):
        self.assertEqual(Cover.parse("0:80%:100%:10%").box(1080, 1920), (0, 1536, 1080, 192))

    def test_clamped(self):
        x, y, w, h = Cover.parse("100:100:5000:5000").box(640, 360)
        self.assertEqual((x + w, y + h), (640, 360))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg")
class RenderTest(unittest.TestCase):
    def test_burn(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            src, srt, out = t / "in.mp4", t / "a.srt", t / "out.mp4"
            srt.write_text(SRT, encoding="utf-8")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                            "color=c=navy:s=360x640:d=2", "-pix_fmt", "yuv420p", str(src)],
                           check=True)
            proc = subprocess.run([sys.executable, "-m", "arabic_captions", "burn", str(src),
                                   str(srt), "-o", str(out), "--cover", "0:80%:100%:10%",
                                   "--preset", "ultrafast"],
                                  env={"PYTHONPATH": str(ROOT / "src"), "PATH": _path()},
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertGreater(out.stat().st_size, 1000)


def _path():
    import os
    return os.environ.get("PATH", "")


if __name__ == "__main__":
    unittest.main()
