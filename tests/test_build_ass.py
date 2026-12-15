"""Self-check pro gerador de .ass — sem rede, sem ffmpeg. Cobre os 2 modos
(word_by_word e line) usando os 2 configs de exemplo.
Roda: python test_build_ass.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "engine" / "stages" / "06_captions"))
from caption_stage import build_ass  # noqa: E402

ALIGNMENT = {
    "characters": list("The wolf howled at the moon tonight"),
    "character_start_times_seconds": [round(i * 0.08, 2) for i in range(36)],
    "character_end_times_seconds": [round((i + 1) * 0.08, 2) for i in range(36)],
}


def demo():
    for project_id in ("example-wordbyword", "example-channel"):
        config = json.loads((ROOT / "config" / f"{project_id}.json").read_text(encoding="utf-8"))
        ass = build_ass(ALIGNMENT, config)
        assert ass.startswith("[Script Info]")
        assert "[Events]" in ass
        n_dialogue = ass.count("Dialogue: 0,")
        assert n_dialogue > 0, f"{project_id}: nenhum evento gerado"
        print(f"OK — {project_id}: modo={config['captions']['mode']}, {n_dialogue} eventos")

    print("OK — build_ass passou nos 2 configs de exemplo")


if __name__ == "__main__":
    demo()
