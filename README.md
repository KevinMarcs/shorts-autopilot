<p align="center"><img src="assets/banner.svg" alt="Shorts Autopilot" width="720"></p>

<p align="center">
  <a href="https://github.com/KevinMarcs/shorts-autopilot/actions/workflows/tests.yml"><img alt="tests" src="https://github.com/KevinMarcs/shorts-autopilot/actions/workflows/tests.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="tested on python 3.12 and 3.13" src="https://img.shields.io/badge/python-3.12%20%7C%203.13%20tested-blue.svg">
  <img alt="requires ffmpeg" src="https://img.shields.io/badge/requires-ffmpeg-informational.svg">
</p>

**English** · [Português](README.pt-BR.md) · [Español](README.es.md)

A Python engine that turns a theme into a finished vertical short (1080x1920): a script written by Claude, narration by ElevenLabs, images by OpenAI, assembly with Ken Burns motion and burned-in captions with ffmpeg, and a metadata package ready to upload.

<p align="center"><img src="assets/pipeline.svg" alt="Pipeline: 01 pick_theme, 02 script, 03 voice, 04 images, 05 assemble, 06 captions, 07 publish package" width="900"></p>

Everything channel-specific (voice, captions, art style, loop lines, publishing slots) lives in one JSON file per channel under `config/`. The engine itself is generic.

## Start here

The complete step-by-step guide for beginners, for **Windows** (with Linux notes), covering Python, Git, ffmpeg, every account and key, spending limits, channel setup, each stage with its expected output, publishing and common errors:

**[Read the step-by-step guide](docs/guide.en.md)**

Quick start if you already know your way around (Python 3.10+, ffmpeg with libass on PATH):

```
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1      Linux: source .venv/bin/activate
pip install -r requirements.txt
python tests/run_all.py
python engine/runner/run_pipeline.py example-channel --dry-run
```

## Status, honestly

| Check | Result |
|---|---|
| Install, import of every module, 12 unit tests, offline run of stages 05 to 07 | Run automatically on GitHub's Linux and Windows runners (badge above). The project is tested on Windows and Linux only. |
| Stages 02, 03, 04 with real keys | **Not tested end to end** in this public repository (paid APIs). Without keys they stop with a message naming the missing variable. |
| Stage 01 with Google Sheets | **Not tested** (the default, a local themes file, is). |
| Stage 07 | Writes `package.json` only. It does **not** upload to YouTube. |

## License

MIT, see [LICENSE](LICENSE). See [CONTRIBUTING.md](CONTRIBUTING.md); issues and pull requests are welcome. Keep API keys, personal data and third-party media out of commits.
