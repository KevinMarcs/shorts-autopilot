"""Stage 06 — captions.

Reads timestamps.json (stage 03 alignment) + video_no_captions.mp4 (stage 05)
+ config/<project_id>.json -> captions, builds an .ass subtitle file per the
project's style (word_by_word or line mode), and burns it into the final
video via ffmpeg. 100% local, no external API — safe to run/test freely.

Usage:
    python caption_stage.py <project_id> --timestamps PATH --video PATH --out PATH [--ass-only]
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "lib"))
from timing import words_from_alignment, Word  # noqa: E402

STAGE_DIR = Path(__file__).parent
ROOT = STAGE_DIR.parent.parent.parent
FONTS_DIR = ROOT / "assets" / "fonts"


def hex_to_ass_color(hex_color: str) -> str:
    """#RRGGBB -> ASS &H00BBGGRR (opaque)."""
    h = hex_color.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H00{b}{g}{r}".upper()


def alpha_ass_color(hex_color: str, opacity: float) -> str:
    """#RRGGBB + opacity (0-1, 1=opaque) -> ASS &HAABBGGRR.
    ASS alpha is inverted (00=opaque, FF=invisible)."""
    h = hex_color.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    a = round((1 - opacity) * 255)
    return f"&H{a:02X}{b}{g}{r}".upper()


def _fmt_time(t: float) -> str:
    cs = round(max(t, 0) * 100)
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _resolve_position(c: dict) -> tuple[int, int]:
    pos = c.get("position_px") or c.get("position")
    if isinstance(pos, dict) and "x" in pos:
        return pos["x"], pos["y"]
    return 540, 1250  # default: um pouco abaixo do centro, canvas 1080x1920


def resolve_style(config: dict) -> dict:
    c = config["captions"]
    pos_x, pos_y = _resolve_position(c)

    if c.get("background"):
        bg = c["background"]
        lo, hi = bg.get("opacity_range", [0.35, 0.35])
        back_ass = alpha_ass_color("#000000", (lo + hi) / 2)
        border_style = 3
        outline_width = 20  # BorderStyle 3: Outline vira padding da caixa, não contorno de texto
        outline_ass = "&H00000000"
    else:
        border_style = 1
        outline_ass = (c.get("outline") or {}).get("color_ass", "&H00000000")
        outline_width = (c.get("outline") or {}).get("width", 2)
        back_ass = (c.get("shadow") or {}).get("color_ass", "&H60000000")

    return {
        "font": c.get("font", "Arial"),
        "fontsize_px": c.get("fontsize_px", 80),
        "primary_ass": c.get("color_ass") or hex_to_ass_color(c.get("color", "#FFFFFF")),
        "outline_ass": outline_ass,
        "outline_width": outline_width,
        "back_ass": back_ass,
        "shadow_distance": (c.get("shadow") or {}).get("distance", 2),
        "bold": "1" if c.get("bold") else "0",
        "border_style": border_style,
        "margin_l": (c.get("margin") or {}).get("left", 100),
        "margin_r": (c.get("margin") or {}).get("right", 100),
        "margin_v": (c.get("margin") or {}).get("vertical", 0),
        "pos_x": pos_x,
        "pos_y": pos_y,
        "uppercase": c.get("uppercase", False),
    }


def ass_header(style: dict, canvas: tuple = (1080, 1920)) -> str:
    return (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {canvas[0]}\n"
        f"PlayResY: {canvas[1]}\n"
        "WrapStyle: 0\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{style['font']},{style['fontsize_px']},{style['primary_ass']},&H000000FF,"
        f"{style['outline_ass']},{style['back_ass']},{style['bold']},0,0,0,100,100,0,0,"
        f"{style['border_style']},{style['outline_width']},{style['shadow_distance']},2,"
        f"{style['margin_l']},{style['margin_r']},{style['margin_v']},0\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )


def _dialogue(start: float, end: float, text: str, pos: tuple[int, int], extra_tags: str = "") -> str:
    tags = f"{{\\pos({pos[0]},{pos[1]})}}" + extra_tags
    return f"Dialogue: 0,{_fmt_time(start)},{_fmt_time(end)},Default,,0,0,0,,{tags}{text}\n"


def build_word_by_word(words: list[Word], style: dict, pop_effect: bool) -> str:
    lines = []
    pos = (style["pos_x"], style["pos_y"])
    for w in words:
        text = w.text.upper() if style["uppercase"] else w.text
        tags = ""
        if pop_effect:
            dur_ms = max(int((w.end - w.start) * 1000), 80)
            pop_ms = min(120, dur_ms)
            tags = f"{{\\fscx60\\fscy60\\t(0,{pop_ms},\\fscx100\\fscy100)}}"
        lines.append(_dialogue(w.start, w.end, text, pos, tags))
    return "".join(lines)


def build_line_mode(
    words: list[Word], style: dict, words_per_line: int, delay_sec: float, fade_ms: int, typewriter: bool
) -> str:
    lines = []
    pos = (style["pos_x"], style["pos_y"])
    box_tag = "{\\bord0}" if style["border_style"] == 3 else ""
    for i in range(0, len(words), words_per_line):
        chunk = words[i : i + words_per_line]
        start = chunk[0].start + delay_sec
        end = chunk[-1].end + delay_sec
        if typewriter:
            # cada palavra entra no timestamp real em que é falada (alignment
            # do ElevenLabs), acumulando na linha — não em fatias iguais.
            for j in range(len(chunk)):
                sub_start = chunk[j].start + delay_sec
                sub_end = end if j == len(chunk) - 1 else chunk[j + 1].start + delay_sec
                if sub_end <= sub_start:
                    continue
                sub_text = " ".join(w.text for w in chunk[: j + 1])
                lines.append(_dialogue(sub_start, sub_end, sub_text, pos, box_tag))
        else:
            text = " ".join(w.text for w in chunk)
            fade_tag = (f"{{\\fad({fade_ms},0)}}" if fade_ms else "") + box_tag
            lines.append(_dialogue(start, end, text, pos, fade_tag))
    return "".join(lines)


# Travessão/meia-risca são pausa dramática pra voz, não texto de legenda:
# nunca aparecem na legenda.
TRACOS = ("—", "–")


def sem_tracos(words: list[Word]) -> list[Word]:
    out = []
    for w in words:
        t = w.text
        for tr in TRACOS:
            t = t.replace(tr, "")
        if t:
            out.append(Word(t, w.start, w.end))
    return out


def build_ass(alignment: dict, config: dict) -> str:
    words = sem_tracos(words_from_alignment(alignment))
    if not words:
        raise RuntimeError("alignment sem palavras — timestamps.json vazio ou inválido.")
    style = resolve_style(config)
    c = config["captions"]
    header = ass_header(style, tuple(config.get("canvas") or (1080, 1920)))

    mode = c.get("mode")
    if mode == "word_by_word":
        effect = c.get("effect", "")
        pop = "pop" in effect or "scale" in effect
        body = build_word_by_word(words, style, pop_effect=pop)
    elif mode == "line":
        words_per_line = (c.get("words_per_line") or c.get("lines_per_block") or [2, 3])[-1]
        delay_sec = c.get("delay_ms", 0) / 1000
        fade_ms = 200 if "fade" in c.get("animation", "") else 0
        typewriter = "typewriter" in c.get("effect", "")
        body = build_line_mode(words, style, words_per_line, delay_sec, fade_ms, typewriter)
    else:
        raise RuntimeError(f"config.captions.mode desconhecido: {mode!r}")

    return header + body


def burn(video_path: Path, ass_path: Path, out_path: Path):
    """ffmpeg's filtergraph parser treats `'` and `:` as syntax, so absolute
    paths (drive letters, apostrophes in folder names) break `ass=`/`fontsdir=`.
    Fix: copy the .ass and the fonts folder into a scratch directory, run ffmpeg
    there and refer to them by plain relative names. Works for any output path.
    """
    video, out = Path(video_path).resolve(), Path(out_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(ass_path, Path(tmp) / "subs.ass")
        fonts = Path(tmp) / "fonts"
        if FONTS_DIR.exists():
            shutil.copytree(FONTS_DIR, fonts)
        else:
            fonts.mkdir()
        r = subprocess.run(
            ["ffmpeg", "-y", "-i", str(video), "-vf", "ass=subs.ass:fontsdir=fonts",
             "-c:a", "copy", str(out)],
            capture_output=True, text=True, cwd=tmp,
        )
        if r.returncode != 0:
            tail = "\n".join(r.stderr.strip().splitlines()[-8:])
            hint = ""
            if "No such filter" in r.stderr or "Filter not found" in r.stderr:
                hint = "\nYour ffmpeg build has no `ass` filter (libass). Install a build that includes libass."
            raise RuntimeError(f"ffmpeg failed to burn the captions (exit {r.returncode}):\n{tail}{hint}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_id")
    ap.add_argument("--timestamps", required=True)
    ap.add_argument("--video", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ass-only", action="store_true", help="só gera o .ass, não queima no vídeo")
    args = ap.parse_args()

    alignment = json.loads(Path(args.timestamps).read_text(encoding="utf-8"))
    config = json.loads((ROOT / "config" / f"{args.project_id}.json").read_text(encoding="utf-8"))
    ass_text = build_ass(alignment, config)

    ass_path = Path(args.out).with_suffix(".ass")
    ass_path.parent.mkdir(parents=True, exist_ok=True)
    ass_path.write_text(ass_text, encoding="utf-8")
    print(f".ass escrito em {ass_path}")

    if not args.ass_only:
        burn(Path(args.video), ass_path, Path(args.out))
        print(f"video_final.mp4 escrito em {args.out}")


if __name__ == "__main__":
    main()
