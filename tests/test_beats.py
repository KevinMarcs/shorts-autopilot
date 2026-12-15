"""Self-check pro image_stage — sem rede, sem credencial.
Roda: python test_beats.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "engine" / "stages" / "04_images"))
from image_stage import beats_from_script, build_prompt, _strip_trigger  # noqa: E402

SCRIPT = json.loads((ROOT / "tests" / "fixtures" / "example_script.json").read_text(encoding="utf-8"))


def demo():
    # n <= 5: usa só os n primeiros beats fixos, cada um com {text, scene}
    beats3 = beats_from_script(SCRIPT, 3)
    assert [b["text"] for b in beats3] == [SCRIPT["hook"], SCRIPT["development"], SCRIPT["climax_line"]]
    assert all("scene" in b for b in beats3)

    # n > 5: quebra "development" em frases pra completar
    beats10 = beats_from_script(SCRIPT, 10)
    assert len(beats10) <= 10
    texts10 = [b["text"] for b in beats10]
    assert SCRIPT["hook"] in texts10
    assert SCRIPT["closing_reveal"] in texts10

    # prompt carrega art_style e a regra de segurança (example-wordbyword tem image_safety)
    wbw_config = json.loads((ROOT / "config" / "example-wordbyword.json").read_text(encoding="utf-8"))
    prompt = build_prompt("A man walks alone at dusk", wbw_config)
    assert wbw_config["art_style"] in prompt
    assert "IMPORTANT composition rule" in prompt

    # config sem image_safety (example-channel) não injeta a cláusula
    line_config = json.loads((ROOT / "config" / "example-channel.json").read_text(encoding="utf-8"))
    prompt_line = build_prompt("A warrior at the shore", line_config)
    assert "IMPORTANT composition rule" not in prompt_line

    # retry strip sempre encolhe ou mantém o prompt, nunca cresce sem limite
    stripped = _strip_trigger("a scene, with a dangerous trigger word, extra clause")
    assert len(stripped) < len("a scene, with a dangerous trigger word, extra clause") + 60

    # continuity (imagem 2+): menciona "reference image", reforça mesma
    # identidade sem clonar composição, carrega o avoid-list
    prompt_cont = build_prompt("A warrior at the shore", line_config, continuity=True)
    assert "reference image" in prompt_cont
    assert "same person/identity" in prompt_cont
    assert "do NOT repeat the same pose" in prompt_cont
    assert line_config["art_style_avoid"] in prompt_cont

    print("OK — beats_from_script, build_prompt e _strip_trigger passaram")


if __name__ == "__main__":
    demo()
