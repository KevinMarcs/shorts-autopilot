"""Stage 07 — publish_package.

Reads script.json (stage 02) + the final video (stage 06) + config/<project_id>.json
and builds the metadata package (title, description, tags, category, schedule slot,
synthetic-media disclosure) that an uploader uses to call YouTube's `videos.insert`.
This stage does NOT talk to Google: the upload and its OAuth credential live in
whatever tool you use to publish (a workflow tool, a script of yours, manual upload). Keeping
auth out of this repo means no YouTube token ever needs to exist on disk here.

Scheduling: picks the next open slot from config.youtube.daily_slots, respecting
config.youtube.max_uploads_per_day (the YouTube Data API default quota is 10,000
units/day and `videos.insert` costs 1,600, so ~6 uploads/day is the practical ceiling).
State (which slots are taken) persists in `state/<project_id>_schedule.json` so
re-running the pipeline does not double-book a slot.

On failure: appends a line to `logs/<project_id>_publish_errors.log` and exits non-zero.

Needs `tzdata` (pip install tzdata) on Windows, which ships no timezone database.

Usage:
    python package_stage.py <project_id> --script PATH --video PATH --out PATH
"""
import argparse
import json
import os
import re
import sys
import traceback
from datetime import datetime, time as dtime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

STAGE_DIR = Path(__file__).parent
ROOT = STAGE_DIR.parent.parent.parent
STATE_DIR = Path(os.environ.get("SHORTS_STATE_DIR") or ROOT / "state")
LOGS_DIR = Path(os.environ.get("SHORTS_LOGS_DIR") or ROOT / "logs")


def _load_state(path: Path) -> list[str]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return []


def _save_state(path: Path, scheduled: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(scheduled), indent=2), encoding="utf-8")


def next_publish_slot(
    state_path: Path,
    tz_name: str,
    daily_slots: list[str],
    max_per_day: int,
    now: datetime | None = None,
    lead_minutes: int = 30,
) -> datetime:
    """Primeiro slot livre (não usado, no futuro), respeitando o teto/dia.
    `lead_minutes`: o YouTube rejeita publishAt no passado na hora do
    videos.insert, e entre esta reserva e o upload passam minutos
    — slot mais perto que isso é pulado.
    Nota: varre dia a dia a partir de hoje — não tem previsão de rodar
    meses no futuro, então não precisa de nada mais esperto que isso."""
    tz = ZoneInfo(tz_name)
    now = (now or datetime.now(tz)).astimezone(tz) + timedelta(minutes=lead_minutes)
    scheduled_local = {datetime.fromisoformat(s).astimezone(tz) for s in _load_state(state_path)}

    day = now.date()
    for _ in range(3650):  # trava de segurança, nunca deveria chegar perto disso
        used_today = sum(1 for s in scheduled_local if s.date() == day)
        if used_today < max_per_day:
            for hm in sorted(daily_slots):
                h, m = (int(x) for x in hm.split(":"))
                slot = datetime.combine(day, dtime(h, m), tzinfo=tz)
                if slot > now and slot not in scheduled_local:
                    return slot
        day += timedelta(days=1)
    raise RuntimeError("não achou slot livre em 10 anos — revisa daily_slots/max_uploads_per_day")


def reserve_slot(project_id: str, config: dict) -> datetime:
    yt = config.get("youtube", {})
    state_path = STATE_DIR / f"{project_id}_schedule.json"
    slot = next_publish_slot(
        state_path,
        yt.get("timezone", "UTC"),
        yt.get("daily_slots", ["12:00"]),
        yt.get("max_uploads_per_day", 6),
    )
    scheduled = _load_state(state_path)
    scheduled.append(slot.astimezone(timezone.utc).isoformat())
    _save_state(state_path, scheduled)
    return slot


AUDIO_TAG_RE = re.compile(r"\[[^\]]*\]\s*")


def _tags(fixas: list, do_video: list) -> list:
    """Fixas do canal + específicas do roteiro (pessoas, obras, conceitos), sem repetir, dentro
    dos 500 caracteres do YouTube (contando vírgulas e as aspas das tags com espaço)."""
    out, vistos, total = [], set(), 0
    for t in list(do_video) + list(fixas):
        t = " ".join(str(t).split()).strip().lower()
        if not t or t in vistos:
            continue
        t = t.replace("<", "").replace(">", "").replace(",", " ")
        custo = len(t) + 1 + (2 if " " in t else 0)  # o YouTube conta aspas em tag com espaço
        if total + custo > 480:  # folga abaixo dos 500
            continue
        out.append(t); vistos.add(t); total += custo
    return out


def strip_audio_tags(text: str) -> str:
    """Remove audio tags do eleven_v3 ([firmly], [sorrowful]...) — são direção
    de cena pra voz, nunca texto público. Sem isso, "[firmly]" apareceria na descrição do
    YouTube."""
    return AUDIO_TAG_RE.sub("", text).strip()


def build_title(script: dict, limit: int = 100) -> str:
    """Reaproveita o hook (já escrito pra nunca entregar o tema/causa, ver
    script_stage.py) — sem chamada extra, só corta se passar do limite do YouTube."""
    # hook pode ter quebra de parágrafo — título do YouTube é 1 linha
    title = " ".join(strip_audio_tags(script.get("title") or script["hook"]).split())
    if len(title) <= limit:
        return title
    cut = title[: limit - 1].rsplit(" ", 1)[0]
    return cut + "…"


def build_description(script: dict, config: dict) -> str:
    lines = [strip_audio_tags(script["closing_reveal"]), ""]
    affiliate = config.get("affiliate")  # opcional
    if affiliate:
        lines += [f"{affiliate['target']}: {affiliate['link']}", "", affiliate["disclosure_text"], ""]
    lines.append("#Shorts")
    return "\n".join(lines)


def build_package(project_id: str, script: dict, video_path: Path) -> dict:
    config = json.loads((ROOT / "config" / f"{project_id}.json").read_text(encoding="utf-8"))
    yt = config.get("youtube", {})
    slot = reserve_slot(project_id, config)

    return {
        "video_path": str(video_path.resolve()),
        "snippet": {
            "title": build_title(script),
            "description": build_description(script, config),
            "tags": _tags(yt.get("default_tags", []), script.get("tags") or []),
            "categoryId": yt.get("category_id", "22"),
            "defaultLanguage": config.get("lang") or config.get("language", "en"),
            "defaultAudioLanguage": config.get("lang") or config.get("language", "en"),
        },
        "status": {
            "privacyStatus": "private",
            "publishAt": slot.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
            "selfDeclaredMadeForKids": yt.get("made_for_kids", False),
            "containsSyntheticMedia": yt.get("contains_synthetic_media", False),
        },
    }


def log_failure(project_id: str, error: Exception) -> Path:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOGS_DIR / f"{project_id}_publish_errors.log"
    ts = datetime.now(timezone.utc).isoformat()
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"{ts} | {project_id} | ERRO: {error}\n")
    return log_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_id")
    ap.add_argument("--script", required=True, help="path pro script.json (estágio 02)")
    ap.add_argument("--video", required=True, help="path pro vídeo final (estágio 06)")
    ap.add_argument("--out", required=True, help="onde escrever o pacote de metadados (JSON)")
    args = ap.parse_args()

    try:
        script = json.loads(Path(args.script).read_text(encoding="utf-8"))
        video_path = Path(args.video)
        if not video_path.exists():
            raise FileNotFoundError(f"vídeo não encontrado: {video_path}")

        package = build_package(args.project_id, script, video_path)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(package, indent=2, ensure_ascii=False), encoding="utf-8")
        # pacote novo = vídeo novo: apaga o registro do upload anterior (o uploader
        # grava upload.json depois do envio; na retomada, se ele existe, o envio é pulado)
        (Path(args.out).parent / "upload.json").unlink(missing_ok=True)
        print(f"pacote escrito em {args.out} — publishAt {package['status']['publishAt']}")
    except Exception as e:  # noqa: BLE001 — estágio final da esteira, precisa logar e sair, não quebrar silencioso
        log_path = log_failure(args.project_id, e)
        print(f"FALHOU: {e}\ndetalhe em {log_path}", file=sys.stderr)
        traceback.print_exc()
        raise SystemExit(1)


if __name__ == "__main__":
    main()
