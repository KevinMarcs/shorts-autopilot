"""Self-check pro slicing/lag do estágio 05 — sem ffmpeg, sem rede.
Roda: python test_slices.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "engine" / "stages" / "05_assemble_ffmpeg"))
from assemble_stage import compute_slices, apply_image_lag  # noqa: E402


def demo():
    slices = compute_slices(10.0, 5)
    assert len(slices) == 5
    assert slices[0] == (0.0, 2.0)
    assert slices[-1] == (8.0, 10.0)

    # reveal cai bem no meio da fatia 2 (4-6s) — corte mais próximo (em 4.0 ou
    # 6.0) deve atrasar ~0.4s, puxando a fatia seguinte junto.
    lagged = apply_image_lag(slices, reveal_time=5.9, lag_sec=0.4)
    assert lagged[2][1] == 6.4, lagged  # fatia 2 (4-6) empurrada pra 6.4
    assert lagged[3][0] == 6.4, lagged  # fatia 3 (6-8) começa onde a 2 parou

    # reveal_time None (find_text_start_time não achou) -> não mexe em nada
    assert apply_image_lag(slices, None) == slices

    print("OK — compute_slices e apply_image_lag passaram")


if __name__ == "__main__":
    demo()
