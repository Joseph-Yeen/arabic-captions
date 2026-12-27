# arabic-captions

**Burn clean, correctly shaped Arabic captions into any video, with one command.**
Free, open source (MIT), no Python dependencies, and it runs from your phone.

[![tests](https://github.com/Joseph-Yeen/arabic-captions/actions/workflows/tests.yml/badge.svg)](https://github.com/Joseph-Yeen/arabic-captions/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/Joseph-Yeen/arabic-captions?style=social)](https://github.com/Joseph-Yeen/arabic-captions/stargazers)
[![Sponsor](https://img.shields.io/badge/Sponsor-%E2%9D%A4-db61a2?logo=githubsponsors)](https://github.com/sponsors/Joseph-Yeen)

**English** · [العربية](README.ar.md)

![Basic text tools break Arabic letters, plain FFmpeg puts WhatsApp on the wrong side, arcap gets both right](docs/before-after.png)

Most tools that put text on video break Arabic: the letters come out disconnected, or a line
that starts with an English word (`WhatsApp`, `iPhone`, `Android 16`) is printed in the wrong
order, with the `!` on the wrong side. `arcap` fixes both and gives you reel-ready captions.

**Made for** Arabic content creators, news and tech pages, translators and anyone who subtitles
reels, shorts or YouTube videos in Arabic (Persian and Urdu should work too, testers welcome).

```bash
pip install git+https://github.com/Joseph-Yeen/arabic-captions
arcap burn video.mp4 arabic.srt        # saves video-ar.mp4
```

If it saves you time, a ⭐ star helps other creators find it.

## What it does

- **Connected letters, right-to-left order**, also on mixed lines like `WhatsApp أطلق ميزة جديدة!`
- **Hides old captions**: blur or fill the area where English captions were burned in, then put
  the Arabic ones in the same spot
- **Balanced line wrapping** sized to the video (9:16 reels, 16:9, square)
- **4 open-licensed Arabic fonts included**: Tajawal, Almarai, Amiri, Lalezar, or bring your own
- **Looks**: outline, soft shadow, or a box behind the text
- **Digits**: keep them, or write them as `123` or `١٢٣`
- **Checks your .srt** for subtitles that are too fast, too long or overlapping
- **Fixes .srt files for upload** (YouTube, Facebook, TikTok) so mixed lines show in the right order
- **Runs from a phone**: a GitHub Action does the work in the cloud, no computer needed
- No Python dependencies, only FFmpeg

![Replacing burned-in English captions with Arabic ones](docs/demo.gif)

## Install

You need Python 3.10+ and FFmpeg built with libass (the standard FFmpeg packages on Linux,
macOS Homebrew and Windows builds from gyan.dev all have it).

```bash
pip install git+https://github.com/Joseph-Yeen/arabic-captions
arcap --version
```

## Use

```bash
# Burn captions (saves video-ar.mp4 next to the video)
arcap burn video.mp4 video.srt

# Replace English captions burned into the bottom of a reel
arcap burn reel.mp4 arabic.srt --cover 0:78%:100%:12% --margin 12

# Try a style on one frame before rendering the whole video
arcap preview video.mp4 video.srt --font almarai --look box --at 3.5

# Check timing and line length
arcap check video.srt

# Clean an .srt before uploading it to YouTube or Facebook
arcap fix video.srt --max-chars 38 -o video-fixed.srt

# Convert to a styled .ass file (for players and editors that read it)
arcap convert video.srt -o video.ass --font amiri
```

### Main options

| Option | What it does |
|---|---|
| `--font` | `tajawal` (default), `almarai`, `amiri`, `lalezar`, or a font name from `--fonts-dir` |
| `--size` | Font size in pixels. Default: about 7% of the short side of the video |
| `--look` | `outline` (default), `shadow` or `box` |
| `--color`, `--outline-color`, `--box-color` | Colors as `#RRGGBB` |
| `--position`, `--margin` | `bottom`, `center` or `top`, and the distance from the edge in % |
| `--max-chars` | Characters per line before wrapping. Default: from the video width |
| `--digits` | `keep`, `western` (123) or `arabic` (١٢٣) |
| `--cover x:y:w:h` | Area to hide, in pixels or %. `--cover-mode blur` (default) or `fill` |
| `--shift` | Move all subtitles by N seconds, e.g. `--shift -0.3` |
| `--height` | Resize the output, e.g. `--height 1920` |

Run `arcap burn --help` for everything.

## Use it from your phone (GitHub Actions)

No computer? Let GitHub render the video for you.

1. Copy [`examples/caption-from-phone.yml`](examples/caption-from-phone.yml) into your repository as
   `.github/workflows/captions.yml`.
2. Upload your video and `.srt` into an `input/` folder.
3. Open **Actions**, pick **Arabic captions**, tap **Run workflow**.
4. Download **captioned-video** from the run page.

Or call the action from your own workflow:

```yaml
- uses: Joseph-Yeen/arabic-captions@main
  with:
    video: input/video.mp4
    subtitles: input/video.srt
    output: captions-out/video-ar.mp4
    args: --font almarai --look box
```

## Why this works

FFmpeg's `subtitles`/`ass` filter uses libass, which can shape Arabic with HarfBuzz and order it
with FriBidi. But by default libass lays every line out left-to-right, so a line that starts with a
Latin word or a number is printed in the wrong order. `arcap` turns on automatic base direction,
marks each Arabic line as right-to-left, sizes and wraps the text for the video, and bundles fonts
that have Arabic glyphs, so you get the same result on every machine.

## Contributing

Issues and pull requests are welcome, especially: more fonts, word-by-word highlight for reels,
automatic transcription with Whisper, and Persian/Urdu testing. Run the tests with:

```bash
python -m unittest discover -s tests -v
```

## Support the project

`arcap` is free and stays free. If it saves you time or money, you can help keep it going:

- ⭐ **Star the repo** so more Arabic creators find it
- 💚 **[Become a sponsor](https://github.com/sponsors/Joseph-Yeen)**: sponsorship pays for the
  time spent on the next features (word-by-word highlight for reels, automatic transcription,
  more fonts) and on answering issues
- 🐞 **[Report a bug](https://github.com/Joseph-Yeen/arabic-captions/issues)** or share a video where the captions came out wrong

Questions: support@atteqni.com

## License

MIT for the code. The bundled fonts keep their own SIL Open Font License 1.1
(see `src/arabic_captions/fonts/`).

---

<div dir="rtl">

## بالعربية

أداة مجانية ومفتوحة المصدر لإضافة ترجمة عربية واضحة على الفيديو بأمر واحد.
اقرأ الشرح الكامل بالعربية في [README.ar.md](README.ar.md).

</div>
