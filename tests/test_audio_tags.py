"""Self-check pro bloco de audio tags — sem rede, sem credencial.
Roda: python test_audio_tags.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "engine" / "stages" / "02_script"))
from script_stage import _audio_tags_block  # noqa: E402


def demo():
    # eleven_v3: injeta o bloco de instrução de tags
    v3_config = {"voice": {"model_id": "eleven_v3"}}
    block_v3 = _audio_tags_block(v3_config)
    assert "[sighs]" in block_v3
    assert "AUDIO TAGS" in block_v3

    # qualquer outro model_id (ou sem voice no config): NÃO injeta — v2/flash
    # leem colchete como texto literal, ia virar bug de narração
    v2_config = {"voice": {"model_id": "eleven_multilingual_v2"}}
    assert _audio_tags_block(v2_config) == ""
    assert _audio_tags_block({}) == ""

    print("OK — _audio_tags_block só injeta tags quando model_id é eleven_v3")


if __name__ == "__main__":
    demo()
