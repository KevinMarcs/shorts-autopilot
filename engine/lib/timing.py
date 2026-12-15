"""Helpers pra alinhamento por caractere (ElevenLabs /with-timestamps).
Usado pelos estágios 05 (assemble) e 06 (captions) — evita duplicar a lógica
de agrupar caracteres em palavras em dois lugares.
"""
from dataclasses import dataclass


@dataclass
class Word:
    text: str
    start: float
    end: float


def words_from_alignment(alignment: dict) -> list[Word]:
    """Agrupa characters/character_start_times_seconds/character_end_times_seconds
    (schema do ElevenLabs) em palavras, quebrando em espaço em branco.

    Audio tags do eleven_v3 ([sighs], [pause], [firmly]...) vêm de volta no
    alignment com timestamp próprio (não são faladas, mas o texto foi
    enviado e o alignment é por caractere) — sem filtrar, a tag aparece
    escrita na legenda. `depth` ignora tudo entre `[` e `]`, tag incluída,
    então a legenda nunca mostra a direção de cena, só o que foi narrado."""
    chars = alignment["characters"]
    starts = alignment["character_start_times_seconds"]
    ends = alignment["character_end_times_seconds"]

    words: list[Word] = []
    buf = ""
    buf_start = None
    prev_end = 0.0
    depth = 0
    for ch, s, e in zip(chars, starts, ends):
        if ch == "[":
            if buf:
                words.append(Word(buf, buf_start, prev_end))
                buf = ""
                buf_start = None
            depth += 1
            continue
        if ch == "]":
            depth = max(depth - 1, 0)
            continue
        if depth > 0:
            continue
        if ch.isspace():
            if buf:
                words.append(Word(buf, buf_start, prev_end))
                buf = ""
                buf_start = None
            continue
        if buf_start is None:
            buf_start = s
        buf += ch
        prev_end = e
    if buf:
        words.append(Word(buf, buf_start, prev_end))
    return words


def find_text_start_time(full_narration: str, alignment: dict, needle: str) -> float | None:
    """Acha o timestamp de início de `needle` dentro do texto completo narrado.
    Nota: exige match exato de substring — se o campo do roteiro não bater
    caractere-a-caractere com full_narration, retorna None em vez de adivinhar.
    Upgrade: fuzzy match se algum campo divergir na prática.
    """
    idx = full_narration.find(needle)
    if idx == -1:
        return None
    starts = alignment["character_start_times_seconds"]
    if idx >= len(starts):
        return None
    return starts[idx]
