"""Self-check pro agrupamento de palavras e busca de timestamp — sem rede.
Roda: python test_timing.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "engine" / "lib"))
from timing import words_from_alignment, find_text_start_time  # noqa: E402


def demo():
    # "Hi there" com timestamps por caractere
    alignment = {
        "characters": list("Hi there"),
        "character_start_times_seconds": [0.0, 0.1, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8],
        "character_end_times_seconds": [0.1, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9],
    }
    words = words_from_alignment(alignment)
    assert len(words) == 2
    assert words[0].text == "Hi" and words[0].start == 0.0 and words[0].end == 0.2
    assert words[1].text == "there" and words[1].start == 0.4 and words[1].end == 0.9

    full = "Hi there, how are you?"
    assert find_text_start_time(full, alignment, "there") == 0.4
    assert find_text_start_time(full, alignment, "nada aqui") is None

    # audio tag do eleven_v3 ([sighs] etc.) some da legenda — não é falada,
    # mas vem no alignment com timestamp próprio, tem que ser descartada.
    tagged = "[sighs] Hi there"
    tagged_alignment = {
        "characters": list(tagged),
        "character_start_times_seconds": [0.0] * len(tagged),
        "character_end_times_seconds": [0.1] * len(tagged),
    }
    tagged_words = words_from_alignment(tagged_alignment)
    assert [w.text for w in tagged_words] == ["Hi", "there"]

    print("OK — words_from_alignment e find_text_start_time passaram")


if __name__ == "__main__":
    demo()
