# Step-by-step guide (English)

[Português](guide.pt-BR.md) · [Español](guide.es.md) · [Back to the README](../README.md)

This guide takes you from zero (no programming experience) to your first finished short, on **Windows**. Follow the numbered steps in order. The project is also tested on Linux, and a few Linux commands are given where they differ.

## What is verified and what is not

| Item | How it was checked |
|---|---|
| Install of Python dependencies, import of every module, 12 unit tests, offline run of stages 05 to 07 | Automatically on GitHub's `ubuntu` and `windows` runners (see the "tests" badge and the Actions tab). No computer of the author was used for this; the runners are the only check. |
| ffmpeg install with `apt` (Linux) and `choco` (Windows) | Done in the same runners. `winget` and the manual downloads below were **not** run by the author. |
| Stages 02, 03, 04 with real keys | **Not tested end to end** in this public repository (they need paid accounts). Without keys they were verified to stop with a clear message. |
| Stage 01 with Google Sheets | **Not tested.** The default (a local file) is tested. |
| Account pages of Anthropic, ElevenLabs, OpenAI | Their buttons and menus change. The steps below follow the official documentation as found on 2026-12-15; if a screen differs, follow the provider's own page. |

Important: this project does **not upload to YouTube**. Stage 07 only writes a `package.json` file with title, description, tags and a suggested publish time. So you do **not** need a YouTube API key or OAuth login to use it. You upload the finished video yourself (YouTube Studio) or with your own tool.

## Part 1. Install the tools

### 1. Python (3.10 or newer; 3.12 is what the automatic tests use)

- **Windows:** download the installer from https://www.python.org/downloads/ , run it, and **tick "Add python.exe to PATH"** on the first screen before clicking Install. Then open the Start menu, type `PowerShell`, open it, and check: `python --version`. It must print a version number.
- **Linux (Debian/Ubuntu):** open a terminal and run `sudo apt install python3 python3-venv python3-pip` (not run by the author; the automatic tests use Python 3.12 from GitHub's setup action). Check `python3 --version`. On Linux use `python3` where this guide says `python` outside the virtual environment (inside it, `python` works).

### 2. ffmpeg

- **Windows:** in PowerShell run `winget install Gyan.FFmpeg` (not run by the author), or download a "full" build from https://ffmpeg.org/download.html and add its `bin` folder to PATH. Close and reopen PowerShell, then check `ffmpeg -version`.
- **Linux (Debian/Ubuntu):** `sudo apt install ffmpeg` (this is what the Ubuntu test runner uses, and it passed). Check `ffmpeg -version`.

The build must include **libass** (the subtitle renderer). Check with `ffmpeg -filters` and look for a line containing `ass`. The "full" Windows builds and the Ubuntu package include it.

### 3. Get the project

Option A, with Git (https://git-scm.com/downloads on Windows; on Linux `sudo apt install git`):

```
git clone https://github.com/KevinMarcs/shorts-autopilot.git
cd shorts-autopilot
```

Option B, without Git: open https://github.com/KevinMarcs/shorts-autopilot, click the green **Code** button, **Download ZIP**, unzip it, and in the terminal go into the unzipped folder with `cd` (for example `cd Downloads/shorts-autopilot-main`).

### 4. Create the virtual environment and install the dependencies

A virtual environment is a private folder for this project's Python packages, so nothing touches the rest of your computer.

Windows (PowerShell):

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell says `running scripts is disabled on this system`, skip the activation line and put `.venv\Scripts\` in front of the commands instead (for example `.venv\Scripts\python.exe tests\run_all.py`, `.venv\Scripts\pip.exe install -r requirements.txt`).

Linux (terminal):

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

When the environment is active, the line starts with `(.venv)`. Every time you open a new terminal, go back to the project folder and activate it again.

### 5. Check that everything works (no keys needed)

```
python tests/run_all.py
```

Expected last line: `12 passed, 0 failed`. Then:

```
python tests/smoke_offline.py
```

Expected: `OK — stages 01 (dry-run) and the missing-key errors of 02/03/04`, then two more `OK` lines. If you see `SKIP — ffmpeg/ffprobe not found`, go back to step 2.

## Part 2. Create the accounts and keys

You need three paid services. Each charges for what you use, so set a spending limit first. **Prices change: open the official pricing page, do not trust numbers copied elsewhere.** No price is quoted in this guide on purpose, and the pricing pages below were not opened by the author, only linked.

| Service | Used for | Official pricing |
|---|---|---|
| Anthropic (Claude) | writes the script (stage 02) | https://www.anthropic.com/pricing and the API pricing page in https://platform.claude.com/docs |
| ElevenLabs | narration (stage 03) | https://elevenlabs.io/pricing/api |
| OpenAI | images (stage 04) | https://platform.openai.com/docs/pricing |

### 6. Anthropic key (`ANTHROPIC_API_KEY`)

1. Create an account at https://platform.claude.com (the Claude Console) and add a payment method or credits under Billing.
2. Open **API keys**, click **Create key**, give it a name, and copy the key right away. It is shown once.
3. Spending limit: per the official docs (https://platform.claude.com/docs/en/manage-claude/workspaces), in the Console under **Workspaces**, choose the workspace, open **Workspace limits**, and click **Set limit** next to **Monthly spend limit**. Overall organization limits are described at https://platform.claude.com/docs/en/api/rate-limits.

### 7. ElevenLabs key (`ELEVENLABS_API_KEY`) and a voice ID

1. Create an account at https://elevenlabs.io and pick a plan (there is a free tier with a small quota; check the pricing page). The API is separate from the website minutes, so read the pricing page for what applies to you.
2. Create an API key in the account's developer/API keys settings. Per the official docs (https://elevenlabs.io/docs/overview/administration/workspaces/api-keys) a key can be restricted to some endpoints and given a **credit quota**: set a quota so a mistake cannot spend everything. Stage 03 needs permission for text to speech.
3. Choose a voice in the **Voices** section and copy its **voice ID** (the long code of letters and digits shown in the voice's details). You will paste it into the channel config later. If the button moved, see the ElevenLabs docs for "voice ID".

### 7b. Image key (`OPENAI_API_KEY`)

1. Create an account at https://platform.openai.com and add credits (prepaid billing is described at https://help.openai.com/en/articles/8264644-setting-up-and-managing-prepaid-api-billing).
2. Create an API key in the API keys page. Per https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform you can set a **monthly hard limit on the key** while creating it (if the option is available in your project), and a limit for the whole project under the project's **Limits**.
3. The image model must be available to your account (OpenAI may require identity verification for some image models). If stage 04 reports a model error, see "Common problems" below.

### 8. YouTube

Nothing to set up in this repository (see the note at the top). Uploading is your step, after the video is finished.

## Part 3. Put the keys in your terminal, field by field

The program reads **real environment variables**. It does **not** read a `.env` file, so creating one does nothing by itself. `.env.example` is only a checklist of the names.

| Variable | Needed by | Required? | What to put |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | stage 02 | yes | the Anthropic key |
| `ELEVENLABS_API_KEY` | stage 03 | yes | the ElevenLabs key |
| `OPENAI_API_KEY` | stage 04 | yes | the OpenAI key |
| `SHORTS_CLAUDE_MODEL` | stage 02 | no | a Claude model name; empty means `claude-sonnet-5-5` |
| `SHORTS_IMAGE_MODEL` | stage 04 | no | an image model name; empty means `gpt-image-2` |
| `GOOGLE_OAUTH_CLIENT_JSON` / `GOOGLE_SERVICE_ACCOUNT_JSON` | stage 01 | only if you use Google Sheets | path to the Google JSON file |
| `SHORTS_STATE_DIR` / `SHORTS_LOGS_DIR` | stage 07 | no | folders for schedule state and error log (default `state/`, `logs/`) |

Windows PowerShell (valid only in this window; paste again in each new window):

```
$env:ANTHROPIC_API_KEY = "paste-your-key-here"
$env:ELEVENLABS_API_KEY = "paste-your-key-here"
$env:OPENAI_API_KEY = "paste-your-key-here"
```

Linux terminal (valid only in this window):

```
export ANTHROPIC_API_KEY="paste-your-key-here"
export ELEVENLABS_API_KEY="paste-your-key-here"
export OPENAI_API_KEY="paste-your-key-here"
```

Never save keys inside the project folder or paste them in chats or screenshots. If a key leaks, delete it on the provider's site and create another.

## Part 4. Configure your channel

### 9. Copy and edit the config

Make a copy of `config/example-channel.json` named `config/my-channel.json` (any name without spaces). Open it in a text editor (Notepad or VS Code) and change:

| Field | Meaning |
|---|---|
| `project_id`, `project_name` | the same name as the file, and a display name |
| `language` | language of the narration, for example `en`, `pt`, `es`. The script is written directly in it. |
| `duration_sec` | target length range in seconds, for example `[45, 60]` |
| `images_per_video` | how many images; each costs money. 5 is the example. |
| `themes_file` | path of your themes list (step 11) |
| `voice.voice_id` | the voice ID from step 7. This is the one field you **must** change. |
| `voice.model_id` | ElevenLabs model, for example `eleven_multilingual_v2` |
| `captions.mode` | `line` (2 to 3 words at a time) or `word_by_word` |
| `captions.font` | font family name; see step 12 |
| `art_style`, `art_style_avoid` | what the images look like, in English, and what to avoid |
| `loop` | `{"enabled": false}`, or fixed `opening_line` / `closing_line` (see `config/example-wordbyword.json`) |
| `youtube` | category, tags, time zone and `daily_slots` used by stage 07 |

Keep the file valid JSON: straight quotes, commas between items, none after the last.

### 10. Write the channel rules

Copy `knowledge/example-channel/roteirista.md` to `knowledge/my-channel/roteirista.md` (create the folder) and rewrite it with your channel's voice and rules. Stage 02 reads it. If it is missing, stage 02 warns: `warning: knowledge/my-channel/roteirista.md not found`.

### 11. Add themes

Copy `themes/example-channel.json` to `themes/my-channel.json`. Each entry has `titulo` (title), `resumo` (summary) and `status` (leave empty). Stage 01 picks the first entry whose status is not `usado` and marks it `usado` in the file.

### 12. Fonts and music (optional)

Fonts and music are not included. Put font files (`.ttf`/`.otf`, for example free ones from https://fonts.google.com) in `assets/fonts/`; the family name must match `captions.font`, otherwise a system font is used. Royalty-free tracks go in `assets/my-channel/music/`; without them the video has narration only (or pass `--no-music`). Check each track's license.

## Part 5. Run it

### 13. See the plan first (free)

```
python engine/runner/run_pipeline.py my-channel --dry-run
```

It prints the seven commands and `dry run only`. Nothing is spent.

### 14. Run everything

```
python engine/runner/run_pipeline.py my-channel
```

Stages 02, 03 and 04 spend money. The runner prints the run folder (`run/my-channel/<date-time>`) and, for each stage, `[01 pick_theme] running`, and so on. If it fails, fix the cause and run the same command with `--run-dir <that folder>`: finished stages are skipped.

### 15. Or run each stage by hand, and what you should see

Replace `run/x` with your folder. On Linux the `*` in the images argument is expanded by the shell; in PowerShell write `(Get-ChildItem run/x/images/img_*.png).FullName` instead.

| Stage | Command | Expected output | Files |
|---|---|---|---|
| 01 | `python engine/stages/01_pick_theme/pick_theme.py my-channel --out run/x/theme.json` | `theme.json escrito em run/x/theme.json` | `theme.json` |
| 02 | `python engine/stages/02_script/script_stage.py my-channel --theme run/x/theme.json --out run/x/script.json` | `script.json escrito em ...` | `script.json` |
| 03 | `python engine/stages/03_voice/voice_stage.py my-channel --script run/x/script.json --out-audio run/x/audio.mp3 --out-timestamps run/x/timestamps.json` | `audio.mp3 escrito em ... (N bytes)` and `timestamps escritos em ...` | `audio.mp3`, `timestamps.json` |
| 04 | `python engine/stages/04_images/image_stage.py my-channel --script run/x/script.json --out-dir run/x/images` | `N imagens escritas em run/x/images` | `img_000.png` ... |
| 05 | `python engine/stages/05_assemble_ffmpeg/assemble_stage.py my-channel --images run/x/images/img_*.png --audio run/x/audio.mp3 --script run/x/script.json --timestamps run/x/timestamps.json --out run/x/video_no_captions.mp4` | `video_no_captions.mp4 escrito em ...` | `video_no_captions.mp4` |
| 06 | `python engine/stages/06_captions/caption_stage.py my-channel --timestamps run/x/timestamps.json --video run/x/video_no_captions.mp4 --out run/x/video_final.mp4` | `.ass escrito em ...` then `video_final.mp4 escrito em ...` | `video_final.mp4`, `video_final.ass` |
| 07 | `python engine/stages/07_publish_package/package_stage.py my-channel --script run/x/script.json --video run/x/video_final.mp4 --out run/x/package.json` | `pacote escrito em ... — publishAt ...` | `package.json` |

Only the end result of stages 05, 06 and 07 and the messages of 01 were verified automatically; the expected outputs of 02, 03 and 04 are read from the code, not from a real run.

Stage 01 changes your themes file (marks the theme `usado`); `--dry-run` only looks.

### 16. Publish

Open `run/.../video_final.mp4` and check it. Upload it yourself in YouTube Studio, using `package.json` as the source for the title, description, tags and the suggested time (`publishAt`). Mark the video as altered or synthetic content if the platform asks, and follow each platform's policy on AI content.

## Part 6. Common problems

| You see | Why | Fix |
|---|---|---|
| `python` is not recognized / `command not found: python` | Python not installed, or PATH not set | Reinstall Python ticking "Add python.exe to PATH" (Windows); on Linux use `python3` outside the virtual environment |
| `running scripts is disabled on this system` | PowerShell blocks the activation script | Use `.venv\Scripts\python.exe` and `.venv\Scripts\pip.exe` directly |
| `ModuleNotFoundError: No module named 'anthropic'` (or `requests`) | Environment not active, or dependencies not installed | Activate `.venv` and run `pip install -r requirements.txt` |
| `missing environment variable ANTHROPIC_API_KEY (needed by stage 02, script)` (same for `ELEVENLABS_API_KEY`, `OPENAI_API_KEY`) | Variable not set in this terminal window | Part 3, in the same window that runs the command |
| `config/my-channel.json not found (copy config/example-channel.json)` | Wrong channel name or file missing | Use the file name without `.json` |
| `config/my-channel.json has no voice.voice_id (get it from your ElevenLabs voice library)` | `voice_id` empty | Step 7 |
| `no themes left for my-channel — no row unused (all marked used).` | Every theme has `status` `usado` | Add themes, or clear the `status` fields |
| `FileNotFoundError` mentioning `ffmpeg` / `ffprobe` | ffmpeg not on PATH | Step 2, then open a new terminal |
| Captions in the wrong font | Font file missing | Step 12 |
| `imagem N: layer 2 esgotada e sem asset de fallback` | The image API blocked the prompt 3 times | Soften `art_style` or the theme, or put a generic image in `assets/my-channel/` |
| HTTP 401 or 403 | Wrong, expired or unauthorized key | Create a new key; check the credit or permission |
| HTTP 404 or 400 about a model | The model name is not available to your account | Set `SHORTS_CLAUDE_MODEL` or `SHORTS_IMAGE_MODEL` |
| HTTP 429 | Rate limit or spending limit reached | Wait, or raise the limit you set in Part 2 |
| `Claude's answer was cut off at max_tokens; the script is incomplete, not using it.` | The answer hit the size limit | Run stage 02 again; shorten `duration_sec` |
| `ZoneInfoNotFoundError` | No time zone database (Windows) | `pip install tzdata` |
| `aviso: closing_reveal não bateu com full_narration` | The closing line is not inside the narration word for word | Harmless; the suspense effects that need it are skipped. Run stage 02 again if you want them |

If something else fails, open an issue on https://github.com/KevinMarcs/shorts-autopilot/issues with the stage, the exact command and the error text **with any key removed**.
