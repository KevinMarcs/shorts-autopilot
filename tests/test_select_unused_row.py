"""Self-check pro seletor de linha — sem rede, sem credencial.
Roda: python test_select_unused_row.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "engine" / "stages" / "01_pick_theme"))
from pick_theme import select_unused_row  # noqa: E402


def demo():
    rows = [
        {"titulo": "A", "status": "usado"},
        {"titulo": "B", "status": ""},
        {"titulo": "C", "status": "usado"},
    ]
    assert select_unused_row(rows, "example") == 1, "deve pular linhas usadas e pegar a primeira livre"

    all_used = [{"titulo": "A", "status": "usado"}]
    assert select_unused_row(all_used, "example") is None, "sem linha livre deve retornar None"

    empty_status = [{"titulo": "A"}]  # sem coluna status preenchida
    assert select_unused_row(empty_status, "example") == 0, "status ausente conta como não-usado"

    print("OK — select_unused_row passou nos 3 casos")


if __name__ == "__main__":
    demo()
