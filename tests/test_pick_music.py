"""Self-check pra escolha de música por clima — usa faixas falsas num diretório temporário.
Sem rede, sem ffmpeg. Roda: python test_pick_music.py
"""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "engine" / "stages" / "05_assemble_ffmpeg"))
import assemble_stage  # noqa: E402
from assemble_stage import pick_music  # noqa: E402


def demo():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        music = tmp / "assets" / "chan" / "music"
        music.mkdir(parents=True)
        for name in ("a_sad.mp3", "b_sad.mp3", "c_calm.mp3"):
            (music / name).write_bytes(b"")
        manifest = tmp / "assets" / "music_manifest.json"
        manifest.write_text(json.dumps({
            "a_sad.mp3": {"mood": ["melancholic"]},
            "b_sad.mp3": {"mood": ["melancholic"]},
            "c_calm.mp3": {"mood": ["hopeful"], "universal": True},
        }), encoding="utf-8")
        with patch.object(assemble_stage, "ROOT", tmp), patch.object(assemble_stage, "MUSIC_MANIFEST_PATH", manifest):
            pick = pick_music("chan", "melancholic")
            assert pick is not None and pick.name in ("a_sad.mp3", "b_sad.mp3")

            # mood sem faixa marcada -> cai pra faixa universal
            assert pick_music("chan", "nonexistent_mood_xyz").name == "c_calm.mp3"

            # projeto sem pasta de música -> None, não quebra
            assert pick_music("no_such_project", "melancholic") is None

            # revezamento: duas faixas do mesmo mood, não repete a última
            picks = {pick_music("chan", "melancholic").name for _ in range(20)}
            assert picks == {"a_sad.mp3", "b_sad.mp3"}, picks

    print("OK — pick_music passou (match por mood, fallback universal, revezamento)")


if __name__ == "__main__":
    demo()
