"""Run the stages of one channel in order, writing everything to one run folder.

    python engine/runner/run_pipeline.py <project_id> [--run-dir DIR] [--from N] [--to N]
                                         [--no-music] [--dry-run]

Default run folder: run/<project_id>/<UTC timestamp>. Pass the same --run-dir again to
resume: a stage whose outputs already exist and are newer than its inputs is skipped
(so a failure at stage 04 does not pay for stages 01-03 again).

Stages 02, 03 and 04 call paid APIs (Anthropic, ElevenLabs, OpenAI); use --dry-run to
print the commands without running anything. Stage 07 only writes the metadata package;
it never uploads.
"""
import argparse
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
STAGES = ROOT / "engine" / "stages"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from step import fresh  # noqa: E402


def plan(project: str, run: Path, no_music: bool) -> list[dict]:
    py = sys.executable
    theme, script = run / "theme.json", run / "script.json"
    audio, stamps = run / "audio.mp3", run / "timestamps.json"
    images = run / "images"
    silent, final, package = run / "video_no_captions.mp4", run / "video_final.mp4", run / "package.json"
    image_files = sorted(images.glob("img_*.png"))  # only known after stage 04 has run
    assemble = [py, STAGES / "05_assemble_ffmpeg" / "assemble_stage.py", project,
                "--images", *(image_files or [images / "img_*.png"]), "--audio", audio,
                "--script", script, "--timestamps", stamps, "--out", silent]
    if no_music:
        assemble.append("--no-music")
    return [
        {"n": 1, "name": "pick_theme", "ins": [], "outs": [theme],
         "cmd": [py, STAGES / "01_pick_theme" / "pick_theme.py", project, "--out", theme]},
        {"n": 2, "name": "script", "ins": [theme], "outs": [script],
         "cmd": [py, STAGES / "02_script" / "script_stage.py", project, "--theme", theme, "--out", script]},
        {"n": 3, "name": "voice", "ins": [script], "outs": [audio, stamps],
         "cmd": [py, STAGES / "03_voice" / "voice_stage.py", project, "--script", script,
                 "--out-audio", audio, "--out-timestamps", stamps]},
        {"n": 4, "name": "images", "ins": [script], "outs": [images / "img_000.png"],
         "cmd": [py, STAGES / "04_images" / "image_stage.py", project, "--script", script, "--out-dir", images]},
        {"n": 5, "name": "assemble", "ins": [audio, stamps, images / "img_000.png"], "outs": [silent], "cmd": assemble},
        {"n": 6, "name": "captions", "ins": [silent, stamps], "outs": [final],
         "cmd": [py, STAGES / "06_captions" / "caption_stage.py", project, "--timestamps", stamps,
                 "--video", silent, "--out", final]},
        {"n": 7, "name": "publish_package", "ins": [script, final], "outs": [package],
         "cmd": [py, STAGES / "07_publish_package" / "package_stage.py", project, "--script", script,
                 "--video", final, "--out", package]},
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project_id")
    ap.add_argument("--run-dir")
    ap.add_argument("--from", dest="first", type=int, default=1)
    ap.add_argument("--to", dest="last", type=int, default=7)
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print the commands, run nothing")
    args = ap.parse_args()

    run = Path(args.run_dir) if args.run_dir else ROOT / "run" / args.project_id / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    run.mkdir(parents=True, exist_ok=True) if not args.dry_run else None
    print(f"run folder: {run}")
    for st in plan(args.project_id, run, args.no_music):
        if not args.first <= st["n"] <= args.last:
            continue
        cmd = [str(c) for c in st["cmd"]]
        if args.dry_run:
            print(f"[{st['n']:02d} {st['name']}] " + " ".join(cmd))
            continue
        if st["n"] == 5:  # re-plan so the image list reflects what stage 04 actually wrote
            cmd = [str(c) for c in plan(args.project_id, run, args.no_music)[4]["cmd"]]
        if fresh(st["ins"], st["outs"]) and st["ins"]:
            print(f"[{st['n']:02d} {st['name']}] skipped (outputs are newer than inputs)")
            continue
        print(f"[{st['n']:02d} {st['name']}] running")
        rc = subprocess.call(cmd, cwd=ROOT)
        if rc:
            print(f"stage {st['n']:02d} {st['name']} failed (exit {rc}); fix it and re-run with --run-dir {run}", file=sys.stderr)
            return rc
    print("done" if not args.dry_run else "dry run only")
    return 0


if __name__ == "__main__":
    sys.exit(main())
