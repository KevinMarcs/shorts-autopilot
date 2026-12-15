"""Self-check pro split corpo/CTA — sem rede, sem credencial (generate_voice
é mockado, NENHUMA chamada real ao ElevenLabs acontece rodando isso).
Roda: python test_no_split_v3.py
"""
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "engine" / "stages" / "03_voice"))
import voice_stage  # noqa: E402

SCRIPT = {
    "full_narration": "Corpo dramático da história inteira.\n\n[firmly] This is the closing line, see you next time.",
    "closing_reveal": "[firmly] This is the closing line, see you next time.",
}


def _fake_config(tmp_dir: Path, model_id: str):
    cfg_dir = tmp_dir / "config"
    cfg_dir.mkdir(exist_ok=True)
    (cfg_dir / "chan.json").write_text(json.dumps({"voice": {"model_id": model_id, "voice_id": "x"}}), encoding="utf-8")


def demo():
    calls = []

    def fake_generate_voice(project_id, script, overrides=None, previous_text=None, next_text=None):
        calls.append({"text": script.get("full_narration"), "overrides": overrides})
        return b"audio", {"characters": [], "character_start_times_seconds": [], "character_end_times_seconds": []}

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        with patch.object(voice_stage, "ROOT", tmp_path), \
             patch.object(voice_stage, "generate_voice", side_effect=fake_generate_voice):

            # eleven_v3: 1 chamada só, texto INTEIRO sem split
            _fake_config(tmp_path, "eleven_v3")
            calls.clear()
            voice_stage.generate_voice_with_cta("chan", SCRIPT)
            assert len(calls) == 1, f"esperava 1 chamada, veio {len(calls)}"
            assert calls[0]["text"] == SCRIPT["full_narration"]

            # eleven_multilingual_v2: continua no comportamento antigo, 2 chamadas (split).
            # ffprobe quebra depois (b"audio" fake não é mp3 de verdade) — não importa
            # aqui, só queremos confirmar que o split disparou as 2 chamadas antes disso.
            _fake_config(tmp_path, "eleven_multilingual_v2")
            calls.clear()
            try:
                voice_stage.generate_voice_with_cta("chan", SCRIPT)
            except Exception:
                pass
            assert len(calls) == 2, f"esperava 2 chamadas (split), veio {len(calls)}"

            # v2 com cta_split=false: 1 chamada, texto inteiro
            (tmp_path / "config" / "chan.json").write_text(json.dumps({"voice": {"model_id": "eleven_multilingual_v2", "voice_id": "x", "cta_split": False}}), encoding="utf-8")
            calls.clear()
            voice_stage.generate_voice_with_cta("chan", SCRIPT)
            assert len(calls) == 1 and calls[0]["text"] == SCRIPT["full_narration"]

    print("OK — eleven_v3 nao separa corpo/CTA, outros modelos continuam separando")


if __name__ == "__main__":
    demo()
