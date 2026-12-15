"""Stage 05 — assemble_ffmpeg.

Reads a list of images (stage 04) + audio.mp3 + timestamps (stage 03),
assembles video_no_captions.mp4 locally via FFmpeg: Ken Burns zoom per image,
image cuts synced to narration length. 100% local, no external API — safe
to run/test freely.

Optional suspense techniques (config.suspense_techniques):
- image_lag_behind_reveal: the image cut that illustrates the reveal shifts
  a bit LATER than an even split, anchored to the reveal line's real
  timestamp (never shows visually before the narration says it).
- silence_before_climax: audio duck right before the climax line. Needs a
  separate music bed — narration alone can't be ducked without cutting
  words. Skipped (with a clear message) until a music track exists; pass
  --music to enable it.

Usage:
    python assemble_stage.py <project_id> --images IMG1 IMG2 ... --audio PATH
        --script PATH --timestamps PATH --out PATH [--music PATH] [--fps 30]
"""
import argparse
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "lib"))
from timing import find_text_start_time  # noqa: E402

STAGE_DIR = Path(__file__).parent
ROOT = STAGE_DIR.parent.parent.parent
CANVAS = (1080, 1920)
DEFAULT_IMAGES_PER_VIDEO = 10


def _images_per_video(config: dict) -> int:
    v = config.get("images_per_video", DEFAULT_IMAGES_PER_VIDEO)
    if isinstance(v, list):
        return round(sum(v) / len(v))
    return int(v)


def compute_slices(duration: float, n_images: int) -> list[tuple[float, float]]:
    """Divide a duração total em n_images fatias iguais."""
    if n_images < 1:
        raise ValueError("n_images precisa ser >= 1")
    step = duration / n_images
    return [(round(i * step, 3), round((i + 1) * step, 3)) for i in range(n_images)]


def apply_image_lag(
    slices: list[tuple[float, float]], reveal_time: float | None, lag_sec: float = 0.4
) -> list[tuple[float, float]]:
    """Atrasa o corte mais próximo do timestamp de revelação em lag_sec,
    puxando o início da fatia seguinte junto (nunca corta visualmente antes
    da narração dizer a palavra-chave). Não mexe se reveal_time for None
    (script.json e full_narration não bateram — ver find_text_start_time)."""
    if reveal_time is None or len(slices) < 2:
        return slices
    boundaries = [s[1] for s in slices[:-1]]
    closest_idx = min(range(len(boundaries)), key=lambda i: abs(boundaries[i] - reveal_time))
    new_slices = [list(s) for s in slices]
    max_shift = new_slices[closest_idx + 1][1] - new_slices[closest_idx][0] - 0.2
    shift = min(lag_sec, max(max_shift, 0))
    new_slices[closest_idx][1] += shift
    new_slices[closest_idx + 1][0] += shift
    return [tuple(s) for s in new_slices]


XFADE_TRANSITIONS = (
    "fade", "dissolve", "fadeblack", "fadewhite", "smoothleft", "smoothright",
    "wipeleft", "wiperight", "wipeup", "wipedown", "circleopen", "circleclose",
)


def _pad_tail(clip_path: Path, pad_dur: float, out_path: Path):
    """Congela o último frame do clipe por `pad_dur` a mais — a "sobra" que o
    xfade seguinte consome na transição, sem isso a duração total do vídeo
    encolhe (n-1)*duração_transição a menos que a narração."""
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(clip_path.resolve()),
            "-vf", f"tpad=stop_mode=clone:stop_duration={pad_dur}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out_path.resolve()),
        ],
        check=True, capture_output=True, text=True,
    )


def _concat_with_xfade(
    clip_paths: list[Path], slice_durations: list[float], out_path: Path,
    transition: str, transition_dur: float, tmp: Path,
):
    """Encadeia os clipes com crossfade (ou outra transição do xfade) em vez
    de corte seco. Cada clipe (exceto o último) ganha `transition_dur` extra
    congelado no final (`_pad_tail`) — é essa sobra que a transição consome,
    então a duração total continua batendo com a narração, só o corte fica
    suave em vez de abrupto."""
    n = len(clip_paths)
    rendered = []
    rendered_durations = []
    for i, (clip, dur) in enumerate(zip(clip_paths, slice_durations)):
        if i == n - 1:
            rendered.append(clip)
            rendered_durations.append(dur)
            continue
        pad = min(transition_dur, max(dur - 0.05, 0.05))
        padded = tmp / f"padded_{i:03d}.mp4"
        _pad_tail(clip, pad, padded)
        rendered.append(padded)
        rendered_durations.append(dur + pad)

    filter_parts = []
    last_label = "0:v"
    running = rendered_durations[0]
    for i in range(1, n):
        pad = min(transition_dur, max(slice_durations[i - 1] - 0.05, 0.05))
        offset = max(running - pad, 0)
        out_label = f"v{i}"
        filter_parts.append(
            f"[{last_label}][{i}:v]xfade=transition={transition}:duration={pad}:offset={offset}[{out_label}]"
        )
        last_label = out_label
        running = running - pad + rendered_durations[i]

    cmd = ["ffmpeg", "-y"]
    for p in rendered:
        cmd += ["-i", str(p.resolve())]
    cmd += [
        "-filter_complex", ";".join(filter_parts),
        "-map", f"[{last_label}]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out_path.resolve()),
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def _build_kenburns_clip(image_path: Path, duration: float, out_path: Path, fps: int, zoom_out: bool = False, canvas: tuple = CANVAS):
    w, h = canvas
    frames = max(int(duration * fps), 1)
    zoom_start, zoom_end = (1.35, 1.0) if zoom_out else (1.0, 1.35)
    # Nota: taxa calculada a partir da duração REAL desta imagem — o bug
    # antigo (incremento fixo por frame) batia no teto de zoom bem antes da
    # imagem acabar e ficava travada, parada, pelo resto do tempo em tela.
    # Agora o movimento sempre completa do primeiro ao último frame, seja a
    # imagem de 3s ou de 20s. Alterna aproximar/afastar por imagem (chamador
    # decide via `zoom_out`) pra não ficar repetitivo.
    rate = (zoom_end - zoom_start) / frames
    bound_fn = "max" if zoom_out else "min"
    z_expr = f"if(lte(on,1),{zoom_start},{bound_fn}({zoom_end},zoom+({rate})))"
    # x/y sem isso default pra 0,0 (canto superior esquerdo) — o zoom inteiro
    # deriva pro canto em vez de mirar o centro da imagem, sempre na mesma
    # direção não importa a imagem. Fórmula padrão de zoompan centrado: o
    # crop window fica sempre centralizado enquanto o zoom muda.
    x_expr = "iw/2-(iw/zoom/2)"
    y_expr = "ih/2-(ih/zoom/2)"
    zoompan = f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={w}x{h}:fps={fps}"
    # Nota: jitter clássico do zoompan — cada frame arredonda o crop pro
    # pixel inteiro, e se a imagem de entrada só tem "fôlego" de 2x o canvas,
    # esse arredondamento pula visivelmente (tremor). Escalando bem mais alto
    # antes (8x) o erro de arredondamento vira fração de pixel imperceptível.
    upscale = 8
    vf = (
        f"scale={w*upscale}:{h*upscale}:force_original_aspect_ratio=increase,"
        f"crop={w*upscale}:{h*upscale},{zoompan}"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-loop", "1", "-i", str(image_path.resolve()),
            "-t", str(duration), "-vf", vf, "-r", str(fps),
            "-pix_fmt", "yuv420p", str(out_path.resolve()),
        ],
        check=True, capture_output=True, text=True,
    )


# Música baixada de banco livre vem com loudness interno imprevisível — cada
# faixa é mixada diferente na origem. Por isso a música é normalizada pra um
# piso conhecido (MUSIC_REFERENCE_LUFS) ANTES de aplicar o ajuste relativo
# abaixo — sem isso, o mesmo número de dB soa completamente diferente
# dependendo de qual arquivo foi escolhido ("muito baixo" pode ser o dB certo em
# cima de uma faixa mixada baixa na origem).
# `rest`/`active` agora são OFFSET relativo a essa normalização, não valor
# absoluto: com `rest` > `active` (ex. -4 / -20) a trilha abaixa de verdade
# quando a narração fala; com valores iguais, presença constante, sem dinâmica.
# Nota: valores de partida por ouvido/convenção de mixagem (música-sob-
# narração costuma ficar 8-12dB abaixo do "cheio"), não medição.
# Ajustar depois de ouvir o teste real.
MUSIC_REFERENCE_LUFS = -16
DEFAULT_MUSIC_LEVELS_DB = {"rest": -6, "active": -6}  # override em config.music.levels_db


MUSIC_MANIFEST_PATH = ROOT / "assets" / "music_manifest.json"


def _load_music_manifest() -> dict:
    if MUSIC_MANIFEST_PATH.exists():
        return json.loads(MUSIC_MANIFEST_PATH.read_text(encoding="utf-8"))
    return {}


def _intro_filter(music_path: Path) -> str:
    """Decide o que fazer com o começo da faixa — decisão de ouvido, não
    regra fixa. Consulta assets/music_manifest.json (chave = nome do
    arquivo): `trim_intro: false` mantém o silêncio/introdução como está
    (às vezes o roteiro PEDE aquela demora); `intro_offset_sec: X` corta
    exatamente nesse ponto (decisão manual precisa, ouvida uma vez). Sem
    entrada nenhuma: cai no automático (detecta e corta silêncio de ponta).
    Uma vez decidido por faixa, fica salvo — nunca mais pergunta de novo.
    """
    entry = _load_music_manifest().get(music_path.name, {})
    if "intro_offset_sec" in entry:
        return f"atrim=start={entry['intro_offset_sec']},"
    if entry.get("trim_intro") is False:
        return ""
    # Só o silêncio de INÍCIO. Bug real: com
    # `stop_periods=1:stop_duration=0` o ffmpeg corta a faixa no PRIMEIRO
    # silêncio que encontra — uma faixa que respira cedo, sobrou um fragmento
    # de milissegundos (um tom de 941 Hz) que o aloop repetiu o vídeo inteiro:
    # "bip infinito". Silêncio de fim não importa: o atrim corta antes do loop
    # dar a volta em qualquer faixa mais longa que o vídeo.
    trim = "silenceremove=start_periods=1:start_duration=0.2:start_threshold=-45dB:detection=peak,"
    if _music_seconds_after(music_path, trim) < 10:
        print(f"aviso: corte de silêncio engoliria {music_path.name} — usando a faixa sem corte.")
        return ""
    return trim


def _music_seconds_after(music_path: Path, filters: str, probe_sec: float = 12.0) -> float:
    """Quantos segundos a faixa tem depois de `filters` (até probe_sec). Guarda
    contra corte que engole a música: mede antes de mixar, custa <1 s."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "probe.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(music_path.resolve()),
             "-af", filters.rstrip(","), "-t", str(probe_sec), "-ac", "1", "-ar", "8000", str(out)],
            check=True, capture_output=True, text=True,
        )
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(out)],
            check=True, capture_output=True, text=True,
        )
        return float(probe.stdout.strip() or 0)


AUDIO_EXTS = (".mp3", ".wav", ".m4a", ".ogg", ".flac")


def pick_music(project_id: str, mood: str | None) -> Path | None:
    """Escolhe uma faixa de assets/<project_id>/music/ casando com `mood`
    (tag que o estágio 02 já devolve no script.json). Prioridade:
    1. Faixa marcada com esse mood no manifest.
    2. Faixa marcada `"universal": true` (serve pra quase tudo).
    3. Qualquer faixa da pasta (ainda não tageada — melhor que nada).
    Nunca repete a última escolhida pro mesmo projeto se houver outra opção
    — sem isso o "revezamento" não existe de verdade, sempre cairia na
    primeira faixa da lista.
    """
    music_dir = ROOT / "assets" / project_id / "music"
    if not music_dir.exists():
        return None
    files = [p for p in music_dir.iterdir() if p.suffix.lower() in AUDIO_EXTS]
    if not files:
        return None

    manifest = _load_music_manifest()
    by_mood = [p for p in files if mood in manifest.get(p.name, {}).get("mood", [])]
    universal = [p for p in files if manifest.get(p.name, {}).get("universal")]
    candidates = by_mood or universal or files

    state_path = music_dir / ".last_used.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
    last = state.get("last")
    pool = [p for p in candidates if p.name != last] or candidates

    chosen = random.choice(pool)
    state_path.write_text(json.dumps({"last": chosen.name}), encoding="utf-8")
    return chosen


def mix_audio(
    narration_path: Path,
    music_path: Path,
    duration: float,
    out_path: Path,
    climax_time: tuple[float, float] | None = None,
    rest_db: float = -27,
    active_db: float = -27,
):
    """Mixa narração (prioridade total) com trilha de fundo, ducada.
    - Corta silêncio de ponta da música (início/fim), preserva pausa no meio.
    - Música em loop/corte pra bater com a duração exata do vídeo.
    - Normaliza a música pra um piso conhecido antes de aplicar o offset —
      senão o mesmo dB soa diferente dependendo de como a faixa foi mixada
      na origem.
    - `rest_db`: nível da música quando a narração está em silêncio.
    - `active_db`: nível da música durante a fala — se igual a `rest_db`,
      fica uma trilha plana, sem duck dinâmico (padrão quando não se pede dinâmica). Se menor, aplica `sidechaincompress` pra puxar
      a música pra baixo automaticamente sempre que a narração fala.
    - `climax_time` = (início, fim) da linha de clímax (silence_before_climax): rampa suave descendo ~0.5s antes do início, segura quase
      silêncio durante a frase INTEIRA (não só um instante antes dela), sobe
      de novo depois — cobre a frase toda, não corta na primeira palavra.
    """
    music_filters = (
        f"{_intro_filter(music_path)}"
        f"aloop=loop=-1:size=2e9,atrim=0:{duration},"
        f"afade=t=in:st=0:d=1,afade=t=out:st={max(duration - 1, 0)}:d=1,"
        f"loudnorm=I={MUSIC_REFERENCE_LUFS}:TP=-1.5:LRA=11,"
        f"volume={rest_db}dB"
    )
    if climax_time is not None:
        dip_start, dip_end = climax_time
        fade = 0.6
        dip_floor = 0.55  # ~-5dB — abaixa só um pouco, não silencia
        ramp_up_start = max(dip_start - fade, 0)
        ramp_down_end = dip_end + fade
        music_filters += (
            f",volume=eval=frame:enable='between(t,{ramp_up_start},{ramp_down_end})':"
            f"volume='if(lt(t,{dip_start}),1-(t-{ramp_up_start})/{fade}*{1 - dip_floor},"
            f"if(lt(t,{dip_end}),{dip_floor},"
            f"1-(1-(t-{dip_end})/{fade})*{1 - dip_floor}))'"
        )

    if active_db < rest_db:
        # ratio calibrado pra aproximar (rest_db - active_db) de redução —
        # ver nota sobre MUSIC_REFERENCE_LUFS acima.
        reduction = rest_db - active_db
        ratio = max(1.2, 1 + reduction / 15)
        duck = f"[music][0:a]sidechaincompress=threshold=0.02:ratio={ratio:.2f}:attack=5:release=400[ducked];"
        mix_input = "[ducked]"
    else:
        duck = ""
        mix_input = "[music]"

    filter_complex = (
        f"[1:a]{music_filters}[music];"
        f"{duck}"
        f"[0:a]{mix_input}amix=inputs=2:duration=first:dropout_transition=0[out]"
    )
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(narration_path.resolve()),
            "-i", str(music_path.resolve()),
            "-filter_complex", filter_complex,
            "-map", "[out]", "-t", str(duration),
            str(out_path.resolve()),
        ],
        check=True, capture_output=True, text=True,
    )


def assemble(
    project_id: str,
    images: list[Path],
    audio_path: Path,
    script: dict,
    alignment: dict,
    out_path: Path,
    music_path: Path | None = None,
    fps: int = 30,
    transition: str = "none",
    transition_dur: float = 0.5,
):
    config = json.loads((ROOT / "config" / f"{project_id}.json").read_text(encoding="utf-8"))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas = tuple(config.get("canvas") or CANVAS)  # [1080,1920] vertical; [1920,1080] horizontal

    if music_path is None:  # None = não especificado -> auto-escolhe. False = --no-music explícito.
        music_path = pick_music(project_id, script.get("mood"))
        if music_path:
            print(f"música auto-escolhida (mood={script.get('mood')!r}): {music_path.name}")
    music_path = music_path or None

    n = _images_per_video(config)
    if len(images) < n:
        print(f"aviso: {len(images)} imagens fornecidas, config pede {n} — usando as {len(images)} que tem.")
        n = len(images)
    images = images[:n]

    duration_probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path.resolve())],
        check=True, capture_output=True, text=True,
    )
    duration = float(duration_probe.stdout.strip())

    slices = compute_slices(duration, len(images))

    suspense = config.get("suspense_techniques", {})
    if "image_lag_behind_reveal" in suspense and script.get("closing_reveal"):
        reveal_time = find_text_start_time(script["full_narration"], alignment, script["closing_reveal"][:30])
        slices = apply_image_lag(slices, reveal_time)
        if reveal_time is None:
            print("aviso: closing_reveal não bateu com full_narration — image_lag pulado.")

    climax_time = None
    if "silence_before_climax" in suspense:
        if music_path and script.get("climax_line"):
            climax_line = script["climax_line"]
            climax_start = find_text_start_time(script["full_narration"], alignment, climax_line[:30])
            if climax_start is None:
                print("aviso: climax_line não bateu com full_narration — dip de silêncio pulado.")
            else:
                # fim do clímax = início do próximo campo do roteiro, se der
                # pra achar; senão estima por contagem de palavra (~2.5
                # palavras/seg, ritmo médio de narração).
                climax_end = None
                if script.get("reflection_or_consequence"):
                    climax_end = find_text_start_time(
                        script["full_narration"], alignment, script["reflection_or_consequence"][:30]
                    )
                if climax_end is None:
                    climax_end = climax_start + len(climax_line.split()) / 2.5
                climax_time = (climax_start, climax_end)
        elif not music_path:
            print("aviso: silence_before_climax pedido mas sem --music (trilha ainda não existe) — pulado.")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        clip_paths = []
        for i, (img, (start, end)) in enumerate(zip(images, slices)):
            clip = tmp / f"clip_{i:03d}.mp4"
            _build_kenburns_clip(Path(img), max(end - start, 0.1), clip, fps, zoom_out=(i % 2 == 1), canvas=canvas)
            clip_paths.append(clip)

        silent = tmp / "silent.mp4"
        if transition != "none" and len(clip_paths) > 1:
            slice_durations = [max(end - start, 0.1) for start, end in slices]
            _concat_with_xfade(clip_paths, slice_durations, silent, transition, transition_dur, tmp)
        else:
            concat_list = tmp / "concat.txt"
            concat_list.write_text(
                "\n".join(f"file '{c.as_posix()}'" for c in clip_paths), encoding="utf-8"
            )
            subprocess.run(
                ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", str(silent)],
                check=True, capture_output=True, text=True,
            )

        if music_path:
            mixed_audio = tmp / "mixed.m4a"
            levels = {**DEFAULT_MUSIC_LEVELS_DB, **((config.get("music") or {}).get("levels_db") or {})}
            mix_audio(
                audio_path, music_path, duration, mixed_audio,
                climax_time=climax_time, rest_db=levels["rest"], active_db=levels["active"],
            )
            final_audio = mixed_audio
        else:
            final_audio = audio_path

        subprocess.run(
            ["ffmpeg", "-y", "-i", str(silent), "-i", str(final_audio.resolve()),
             "-c:v", "copy", "-c:a", "aac", "-ac", "2", "-b:a", "192k", "-ar", "44100",
             "-shortest", str(out_path.resolve())],
            check=True, capture_output=True, text=True,
        )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_id")
    ap.add_argument("--images", nargs="+", required=True)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--script", required=True)
    ap.add_argument("--timestamps", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--music", help="força uma faixa específica; sem isso, auto-escolhe por mood")
    ap.add_argument("--no-music", action="store_true", help="não usa música nenhuma, nem auto-escolhe")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument(
        "--transition", default="none", choices=("none",) + XFADE_TRANSITIONS,
        help="corte seco (default) ou crossfade/wipe entre imagens (ffmpeg xfade)",
    )
    ap.add_argument("--transition-dur", type=float, default=0.5, help="duração da transição em segundos")
    args = ap.parse_args()

    script = json.loads(Path(args.script).read_text(encoding="utf-8"))
    alignment = json.loads(Path(args.timestamps).read_text(encoding="utf-8"))
    if args.no_music:
        music_path = False  # sentinela: nem tenta auto-escolher
    else:
        music_path = Path(args.music) if args.music else None
    assemble(
        args.project_id,
        [Path(p) for p in args.images],
        Path(args.audio),
        script,
        alignment,
        Path(args.out),
        music_path=music_path,
        fps=args.fps,
        transition=args.transition,
        transition_dur=args.transition_dur,
    )
    print(f"video_no_captions.mp4 escrito em {args.out}")


if __name__ == "__main__":
    main()
