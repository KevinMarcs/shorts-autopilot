"""Offline end-to-end smoke test: stages 01, 05, 06 and 07 on synthetic inputs.
No API keys, no network. Needs ffmpeg + ffprobe on PATH (skips otherwise).
Also checks that stages 02, 03 and 04 fail fast naming the missing variable.

Usage: python tests/smoke_offline.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGES = ROOT / "engine" / "stages"
PROJECT = "example-channel"


def run(cmd, env=None, ok=True):
    r = subprocess.run([sys.executable, *map(str, cmd)], capture_output=True, text=True, cwd=ROOT,
                       env={**os.environ, **(env or {})}, encoding="utf-8")
    if ok and r.returncode != 0:
        raise SystemExit(f"FAILED: {cmd}\n{r.stdout}\n{r.stderr}")
    return r


def main():
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        print("SKIP — ffmpeg/ffprobe not found")
        return
    script = json.loads((ROOT / "tests" / "fixtures" / "example_script.json").read_text(encoding="utf-8"))
    no_keys = {k: "" for k in ("ANTHROPIC_API_KEY", "ELEVENLABS_API_KEY", "OPENAI_API_KEY")}

    # stages 02/03/04 must fail clearly without keys
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        theme = tmp / "theme.json"
        r = run([STAGES / "01_pick_theme" / "pick_theme.py", PROJECT, "--dry-run", "--out", theme])
        assert theme.exists(), r.stdout
        (tmp / "script.json").write_text(json.dumps(script), encoding="utf-8")
        r = run([STAGES / "02_script" / "script_stage.py", PROJECT, "--theme", theme], env=no_keys, ok=False)
        assert r.returncode != 0 and "ANTHROPIC_API_KEY" in r.stderr, r.stderr[-400:]
        r = run([STAGES / "03_voice" / "voice_stage.py", PROJECT, "--script", tmp / "script.json",
                 "--out-audio", tmp / "a.mp3", "--out-timestamps", tmp / "t.json"], env=no_keys, ok=False)
        assert r.returncode != 0 and "ELEVENLABS_API_KEY" in r.stderr, r.stderr[-400:]
        r = run([STAGES / "04_images" / "image_stage.py", PROJECT, "--script", tmp / "script.json",
                 "--out-dir", tmp / "img"], env=no_keys, ok=False)
        assert r.returncode != 0 and "OPENAI_API_KEY" in r.stderr, r.stderr[-400:]
        print("OK — stages 01 (dry-run) and the missing-key errors of 02/03/04")

        # synthetic inputs for 05-07
        images = []
        for i, color in enumerate(("0x1b3a5c", "0x2d5a7b", "0x3f7a94", "0x6b8f71", "0xc9a24b")):
            img = tmp / f"img_{i}.png"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s=720x1280:d=1",
                            "-frames:v", "1", str(img)], check=True)
            images.append(img)
        audio = tmp / "audio.mp3"
        dur = 12
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=frequency=220:duration={dur}",
                        str(audio)], check=True)
        text = script["full_narration"]
        n = len(text)
        step = dur / n
        alignment = {"characters": list(text),
                     "character_start_times_seconds": [round(i * step, 3) for i in range(n)],
                     "character_end_times_seconds": [round((i + 1) * step, 3) for i in range(n)]}
        (tmp / "timestamps.json").write_text(json.dumps(alignment), encoding="utf-8")

        run([STAGES / "05_assemble_ffmpeg" / "assemble_stage.py", PROJECT, "--images", *images, "--audio", audio,
             "--script", tmp / "script.json", "--timestamps", tmp / "timestamps.json",
             "--out", tmp / "video_no_captions.mp4", "--no-music"])
        run([STAGES / "06_captions" / "caption_stage.py", PROJECT, "--timestamps", tmp / "timestamps.json",
             "--video", tmp / "video_no_captions.mp4", "--out", tmp / "out dir" / "video_final.mp4"])
        final = tmp / "out dir" / "video_final.mp4"
        if True:
            probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height",
                                    "-of", "csv=p=0", str(final)], capture_output=True, text=True, check=True)
            assert "1080,1920" in probe.stdout, probe.stdout
            env = {"SHORTS_STATE_DIR": str(tmp / "state"), "SHORTS_LOGS_DIR": str(tmp / "logs")}
            run([STAGES / "07_publish_package" / "package_stage.py", PROJECT, "--script", tmp / "script.json",
                 "--video", final, "--out", tmp / "package.json"], env=env)
            pkg = json.loads((tmp / "package.json").read_text(encoding="utf-8"))
            assert pkg["snippet"]["title"] and pkg["status"]["publishAt"].endswith("Z")

        # same thing through the runner (stages 5-7), plus resume: the second call must skip everything
        runp = tmp / "run"
        (runp / "images").mkdir(parents=True)
        for i, img in enumerate(images):
            shutil.copy(img, runp / "images" / f"img_{i:03d}.png")
        for name in ("audio.mp3", "timestamps.json", "script.json"):
            shutil.copy(tmp / name, runp / name)
        env = {"SHORTS_STATE_DIR": str(tmp / "state2"), "SHORTS_LOGS_DIR": str(tmp / "logs2")}
        runner = ROOT / "engine" / "runner" / "run_pipeline.py"
        run([runner, PROJECT, "--run-dir", runp, "--from", "5", "--to", "7", "--no-music"], env=env)
        assert (runp / "video_final.mp4").exists() and (runp / "package.json").exists()
        again = run([runner, PROJECT, "--run-dir", runp, "--from", "5", "--to", "7", "--no-music"], env=env)
        assert again.stdout.count("skipped") == 3, again.stdout
        print("OK — run_pipeline.py ran stages 5-7 and skipped them on resume")
    print("OK — stages 05, 06, 07 produced a 1080x1920 video and a publish package offline")


if __name__ == "__main__":
    main()
