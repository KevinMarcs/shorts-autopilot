"""Self-check pros guards de config/script do estágio 03 — sem rede.
Roda: python test_guards.py
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "engine" / "stages" / "03_voice"))
from voice_stage import generate_voice  # noqa: E402


def demo():
    # example-channel.json já tem voice.voice_id (placeholder) — falta full_narration no script,
    # guard tem que disparar ANTES de qualquer chamada de rede.
    try:
        generate_voice("example-channel", {})
        raise AssertionError("devia ter levantado RuntimeError por falta de full_narration")
    except RuntimeError as e:
        assert "full_narration" in str(e)

    print("OK — guard de full_narration ausente disparou sem tocar rede")

    # sem ELEVENLABS_API_KEY a mensagem tem que nomear a variável
    os.environ.pop("ELEVENLABS_API_KEY", None)
    try:
        generate_voice("example-channel", {"full_narration": "hello"})
        raise AssertionError("devia ter levantado RuntimeError por falta de chave")
    except RuntimeError as e:
        assert "ELEVENLABS_API_KEY" in str(e)
    print("OK — chave ausente nomeia ELEVENLABS_API_KEY")


if __name__ == "__main__":
    demo()
