"""Self-check pro parser de resposta do Claude — sem rede, sem credencial.
Roda: python test_extract_json.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "engine" / "stages" / "02_script"))
from script_stage import _extract_json  # noqa: E402


def demo():
    assert _extract_json('{"a": 1}') == {"a": 1}
    assert _extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert _extract_json('```\n{"a": 1}\n```') == {"a": 1}
    assert _extract_json('  {"a": 1}  ') == {"a": 1}
    print("OK — _extract_json passou nos 4 casos")


if __name__ == "__main__":
    demo()
