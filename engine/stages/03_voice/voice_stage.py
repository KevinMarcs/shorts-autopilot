"""Stage 03 — voice.

Reads script.json (stage 02) + config/<project_id>.json -> voice, calls
ElevenLabs /with-timestamps, writes audio.mp3 + timestamps.json
(per-character timing, used by stage 06 to sync captions).

Usage:
    python voice_stage.py <project_id> --script PATH --out-audio PATH --out-timestamps PATH

Auth: ELEVENLABS_API_KEY env var.
"""
import argparse
import base64
import json
import os
import subprocess
import tempfile
from pathlib import Path

import requests

STAGE_DIR = Path(__file__).parent
ROOT = STAGE_DIR.parent.parent.parent
API_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps"


def post_process(audio_bytes: bytes, post_filter: str = "", target_lufs: float | None = -16.0) -> bytes:
    """Uma passada de ffmpeg: `post_filter` (EQ/compressão que dá corpo à voz,
    ver config.voice.post_filter) e depois loudnorm em `target_lufs` (None =
    sem normalizar). Nota: loudnorm single-pass — bom o bastante."""
    filters = [f for f in (post_filter, f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11" if target_lufs is not None else "") if f]
    if not filters:
        return audio_bytes
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "in.mp3"
        dst = Path(tmp) / "out.mp3"
        src.write_bytes(audio_bytes)
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(src), "-af", ",".join(filters), "-ar", "44100", "-b:a", "192k", str(dst)],
            check=True, capture_output=True,
        )
        return dst.read_bytes()


def normalize_loudness(audio_bytes: bytes, target_lufs: float = -22.0) -> bytes:
    """Compatibilidade (voice_experiment.py): só loudnorm."""
    return post_process(audio_bytes, "", target_lufs)


def _api_key() -> str:
    key = os.environ.get("ELEVENLABS_API_KEY")
    if key:
        return key
    raise RuntimeError("missing environment variable ELEVENLABS_API_KEY (needed by stage 03, voice)")


def generate_voice(
    project_id: str,
    script: dict,
    overrides: dict | None = None,
    previous_text: str | None = None,
    next_text: str | None = None,
) -> tuple[bytes, dict]:
    config = json.loads((ROOT / "config" / f"{project_id}.json").read_text(encoding="utf-8"))
    voice = {**(config.get("voice") or {}), **(overrides or {})}
    voice_id = voice.get("voice_id")
    if not voice_id:
        raise RuntimeError(f"config/{project_id}.json has no voice.voice_id (get it from your ElevenLabs voice library)")

    text = script.get("full_narration")
    if not text:
        raise RuntimeError("script.json sem full_narration.")

    model_id = voice.get("model_id", "eleven_flash_v2_5")
    # previous_text/next_text: dá contexto de prosódia pro ElevenLabs quando o
    # texto é gerado em pedaços (aqui: corpo principal x CTA) — sem isso, cada
    # chamada não sabe que existe frase antes/depois, cadência quebra na
    # emenda. Ver generate_voice_with_cta. eleven_v3 ainda RECUSA esses 2
    # campos (400 "not yet supported with the 'eleven_v3' model" na
    # última vez que foi testado) — só manda pra outros modelos.
    supports_stitching = model_id != "eleven_v3"
    # output_format: mp3_44100_128 é o default da API; formatos de bitrate maior
    # podem exigir um plano pago do ElevenLabs.
    params = {"output_format": voice["output_format"]} if voice.get("output_format") else {}
    resp = requests.post(
        API_URL.format(voice_id=voice_id),
        params=params,
        headers={"xi-api-key": _api_key(), "Content-Type": "application/json"},
        json={
            "text": text,
            "model_id": model_id,
            **({"previous_text": previous_text} if previous_text and supports_stitching else {}),
            **({"next_text": next_text} if next_text and supports_stitching else {}),
            "voice_settings": {
                "stability": voice.get("stability", 0.5),
                "similarity_boost": voice.get("similarity_boost", 0.75),
                "use_speaker_boost": voice.get("use_speaker_boost", True),
                **({"speed": voice["speed"]} if "speed" in voice else {}),
                **({"style": voice["style"]} if "style" in voice else {}),
            },
        },
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()
    audio_bytes = base64.b64decode(data["audio_base64"])
    audio_bytes = post_process(
        audio_bytes,
        voice.get("post_filter", ""),
        voice.get("target_lufs", -22.0) if voice.get("normalize_loudness", True) else None,
    )
    timestamps = data["alignment"]
    return audio_bytes, timestamps


# Ajuste de voz pro CTA (closing_reveal): sai do registro dramático/sussurrado
# pro firme/direto. Primeira tentativa (stability 0.8, style 0) não gerou
# diferença audível — subindo mais forte: stability no teto, speed mais
# rápida (locução firme é mais rápida que narração contemplativa, não mais
# lenta), similarity um pouco menor pra deixar a entrega menos "presa" ao
# tom sussurrado do resto do vídeo.
CTA_VOICE_OVERRIDES = {"stability": 1.0, "style": 0.0, "speed": 1.1, "similarity_boost": 0.65}


def generate_voice_with_cta(
    project_id: str, script: dict
) -> tuple[bytes, dict]:
    """Gera a narração em 2 passadas quando o roteiro tem `closing_reveal`
    (CTA): o corpo dramático com a voz normal, o CTA com registro mais firme
    (CTA_VOICE_OVERRIDES), concatena áudio e re-costura o alignment por
    caractere pra continuar batendo com script['full_narration'] inteiro —
    stages 05/06 dependem disso pra achar timestamp por substring. Sem
    closing_reveal identificável no texto: cai pro generate_voice normal.
    eleven_v3 rejeita previous_text/next_text (confirmado, ver generate_voice) — sem
    como dar contexto de costura entre 2 chamadas, então NÃO separa: corpo+CTA saem
    juntos numa chamada só, a mudança de tom pro CTA vem de tag/pontuação dentro do
    próprio texto (regra do roteirista, script_stage.py), não de um 2º parâmetro de voz.
    """
    config = json.loads((ROOT / "config" / f"{project_id}.json").read_text(encoding="utf-8"))
    vcfg = config.get("voice") or {}
    if vcfg.get("model_id") == "eleven_v3" or not vcfg.get("cta_split", True):
        return generate_voice(project_id, script)

    full = script.get("full_narration", "")
    cta_text = script.get("closing_reveal", "")
    idx = full.find(cta_text[:30]) if cta_text else -1
    if idx == -1:
        return generate_voice(project_id, script)

    main_text = full[:idx].rstrip()
    cta_text_full = full[idx:].strip()

    main_audio, main_align = generate_voice(
        project_id, {**script, "full_narration": main_text}, next_text=cta_text_full
    )
    cta_audio, cta_align = generate_voice(
        project_id,
        {**script, "full_narration": cta_text_full},
        overrides=CTA_VOICE_OVERRIDES,
        previous_text=main_text,
    )

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        main_path, cta_path, combined_path = tmp / "main.mp3", tmp / "cta.mp3", tmp / "combined.mp3"
        main_path.write_bytes(main_audio)
        cta_path.write_bytes(cta_audio)
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(main_path)],
            check=True, capture_output=True, text=True,
        )
        main_duration = float(probe.stdout.strip())

        concat_list = tmp / "concat.txt"
        concat_list.write_text(f"file '{main_path.as_posix()}'\nfile '{cta_path.as_posix()}'\n", encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
             "-c", "copy", str(combined_path)],
            check=True, capture_output=True, text=True,
        )
        combined_audio = combined_path.read_bytes()

    combined_align = {
        "characters": main_align["characters"] + [" "] + cta_align["characters"],
        "character_start_times_seconds": (
            main_align["character_start_times_seconds"]
            + [main_duration]
            + [t + main_duration for t in cta_align["character_start_times_seconds"]]
        ),
        "character_end_times_seconds": (
            main_align["character_end_times_seconds"]
            + [main_duration]
            + [t + main_duration for t in cta_align["character_end_times_seconds"]]
        ),
    }
    script["full_narration"] = main_text + " " + cta_text_full  # mantém em sincronia com o alignment devolvido
    return combined_audio, combined_align


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_id")
    ap.add_argument("--script", required=True, help="path pro script.json (saída do estágio 02)")
    ap.add_argument("--out-audio", required=True)
    ap.add_argument("--out-timestamps", required=True)
    ap.add_argument("--overrides", help='JSON pra sobrescrever voice do config, ex: \'{"model_id":"eleven_multilingual_v2","stability":0.35}\'')
    args = ap.parse_args()

    script = json.loads(Path(args.script).read_text(encoding="utf-8"))
    overrides = json.loads(args.overrides) if args.overrides else None
    if overrides:
        # override manual (teste/depuração) pede o caminho de sempre, sem split de CTA
        audio_bytes, timestamps = generate_voice(args.project_id, script, overrides=overrides)
    else:
        original_full_narration = script.get("full_narration")
        audio_bytes, timestamps = generate_voice_with_cta(args.project_id, script)
        if script.get("full_narration") != original_full_narration:
            # generate_voice_with_cta ajustou o texto (espaço de junção) pra bater
            # com o alignment devolvido — re-grava o script.json pros estágios
            # seguintes (05/06) acharem timestamp por substring corretamente.
            Path(args.script).write_text(json.dumps(script, indent=2, ensure_ascii=False), encoding="utf-8")

    Path(args.out_audio).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_timestamps).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_audio).write_bytes(audio_bytes)
    Path(args.out_timestamps).write_text(
        json.dumps(timestamps, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"audio.mp3 escrito em {args.out_audio} ({len(audio_bytes)} bytes)")
    print(f"timestamps escritos em {args.out_timestamps}")


if __name__ == "__main__":
    main()
