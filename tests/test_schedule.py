"""Self-check pro package_stage — sem rede, sem credencial, sem YouTube.
Roda: python test_schedule.py
"""
import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "engine" / "stages" / "07_publish_package"))
from package_stage import build_description, build_title, next_publish_slot, strip_audio_tags  # noqa: E402

TZ = ZoneInfo("UTC")
SLOTS = ["09:00", "18:00"]


def demo():
    with tempfile.TemporaryDirectory() as tmp:
        state_path = Path(tmp) / "sched.json"

        # antes das 09:00: primeiro slot livre é hoje 09:00
        now = datetime(2026, 9, 10, 7, 0, tzinfo=TZ)
        # 08:40 (20 min antes) cai fora do lead de 30 min: pula pro 18:00
        slot_lead = next_publish_slot(state_path, "UTC", SLOTS, 6, now=datetime(2026, 9, 10, 8, 40, tzinfo=TZ))
        assert slot_lead == datetime(2026, 9, 10, 18, 0, tzinfo=TZ), slot_lead
        slot = next_publish_slot(state_path, "UTC", SLOTS, 6, now=now)
        assert slot == datetime(2026, 9, 10, 9, 0, tzinfo=TZ), slot

        # ocupa esse slot, roda de novo com o mesmo "now": pula pro 18:00 do mesmo dia
        state_path.write_text(json.dumps([slot.isoformat()]), encoding="utf-8")
        slot2 = next_publish_slot(state_path, "UTC", SLOTS, 6, now=now)
        assert slot2 == datetime(2026, 9, 10, 18, 0, tzinfo=TZ), slot2

        # ocupa os 2 slots do dia, teto max_per_day baixo (2): próximo é amanhã 09:00
        state_path.write_text(json.dumps([slot.isoformat(), slot2.isoformat()]), encoding="utf-8")
        slot3 = next_publish_slot(state_path, "UTC", SLOTS, 2, now=now)
        assert slot3 == datetime(2026, 9, 11, 9, 0, tzinfo=TZ), slot3

        # depois das 18:00: os 2 slots de hoje já passaram, cai pro amanhã mesmo com teto alto
        now_late = datetime(2026, 9, 10, 20, 0, tzinfo=TZ)
        slot4 = next_publish_slot(state_path, "UTC", SLOTS, 6, now=now_late)
        assert slot4 == datetime(2026, 9, 11, 9, 0, tzinfo=TZ), slot4

    # título: curto passa direto, longo corta em palavra + reticências, sem estourar o limite
    short_script = {"hook": "A small hook."}
    assert build_title(short_script) == "A small hook."

    long_hook = "A" + " word" * 30  # bem acima de 100 caracteres
    long_script = {"hook": long_hook}
    title = build_title(long_script)
    assert len(title) <= 100
    assert title.endswith("…")

    # descrição: leva o closing_reveal, o link de afiliado e o disclosure exigido
    script = {"closing_reveal": "Watch the next one to see how it ends."}
    config = {
        "affiliate": {
            "target": "Partner offer",
            "link": "https://example.com/offer",
            "disclosure_text": "This link is an affiliate link.",
        }
    }
    desc = build_description(script, config)
    assert "https://example.com/offer" in desc
    assert "This link is an affiliate link" in desc
    assert script["closing_reveal"] in desc

    # audio tags nunca vazam pro título/descrição
    tagged = {"hook": "[sorrowful] He turned.", "closing_reveal": "This is the myth — [firmly] a story about trust."}
    assert build_title(tagged) == "He turned."
    assert build_title({"hook": "Line one..." + chr(10) + chr(10) + "And two."}) == "Line one... And two."
    assert "[" not in build_description(tagged, config)
    assert strip_audio_tags(tagged["closing_reveal"]) == "This is the myth — a story about trust."

    print("OK — next_publish_slot, build_title e build_description passaram")


if __name__ == "__main__":
    demo()
