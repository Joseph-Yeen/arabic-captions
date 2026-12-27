# Contributing

Thanks for helping. Keep changes small and focused.

- The package has no Python dependencies; please keep it that way. FFmpeg is the only requirement.
- Add or update a test in `tests/` for every change: `python -m unittest discover -s tests -v`.
- New fonts must have a free license that allows redistribution (SIL OFL is ideal). Add the
  license file next to the font in `src/arabic_captions/fonts/`.
- When a rendering change matters, attach a before/after frame (`arcap preview`) to the pull request.

Report bugs with the `arcap --version` output, your FFmpeg version (`ffmpeg -version`), and a
short .srt that shows the problem.
