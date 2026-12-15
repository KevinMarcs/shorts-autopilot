"""Stage 04 — images.

Reads script.json (stage 02) + config/<project_id>.json -> art_style/
image_safety, generates N images (9:16) via OpenAI (gpt-image-2), one per
narrative beat, with the 3-layer safety net when config.image_safety exists:
  1. Prevention — art_style + layer_1_prevention guidance baked into every prompt.
  2. Retry — blocked prompt gets its trigger line stripped and retried, up to 3x.
  3. Fallback — retries exhausted, uses a generic asset from assets/<project>/;
     the stage never hard-fails on one image.

Generator: OpenAI Images API (default model gpt-image-2, override with SHORTS_IMAGE_MODEL).
Continuity between images comes from the edits endpoint, not from a fixed seed.

Interpretation: the image must never illustrate the narration
text literally — it carries the atmosphere/subtext of the beat (small figure
before a vast space, negative space, scale as emotion), as a direction rule. Stage 02 now writes that symbolic
scene translation itself, per beat, into script.json's `image_scenes` (merged into stage 02 to save one Claude call per image).

Character continuity: the FIRST image of a run is text-only (no reference —
gpt-image-2 + the style guide text alone was enough, validated by test).
Every image after that anchors on the PREVIOUS generated image via
images.edit, so the same figure/world carries through one video without a
fresh reference roulette per beat.

Usage:
    python image_stage.py <project_id> --script PATH --out-dir DIR
"""
import argparse
import base64
import json
import os
import time
from pathlib import Path

import requests

STAGE_DIR = Path(__file__).parent
ROOT = STAGE_DIR.parent.parent.parent
OPENAI_GEN_URL = "https://api.openai.com/v1/images/generations"
OPENAI_EDIT_URL = "https://api.openai.com/v1/images/edits"
MODEL = os.environ.get("SHORTS_IMAGE_MODEL") or "gpt-image-2"
BEAT_FIELDS = ["hook", "development", "climax_line", "reflection_or_consequence", "closing_reveal"]


def _api_key() -> str:
    key = os.environ.get("OPENAI_API_KEY")
    if key:
        return key
    raise RuntimeError("missing environment variable OPENAI_API_KEY (needed by stage 04, images)")


def _split_sentences(text: str) -> list[str]:
    parts = [p.strip() for p in text.replace("...", "…").split(". ")]
    return [p.replace("…", "...") for p in parts if p]


def beats_from_script(script: dict, n: int) -> list[dict]:
    """Deriva n beats {text, scene} a partir do roteiro. `scene` é a cena
    visual simbólica já escrita pelo estágio 02 em `image_scenes` (fundida
    no estágio 02 pra poupar uma chamada Claude por imagem). Nota: os 5 campos fixos (hook/development/
    climax_line/reflection_or_consequence/closing_reveal) já são os beats
    naturais do GPC. Se precisar de mais imagens, quebra `development` em
    frases até bater o n pedido — essas frases extras não têm `image_scenes`
    pré-calculado (caso raro, script.json antigo ou n forçado alto), então
    usa a frase crua como cena em vez de gastar outra chamada de API. Se
    precisar de menos, usa só os n primeiros beats.
    """
    if isinstance(script.get("scenes"), list) and script["scenes"]:
        # roteiro com cenas explícitas: uma cena por batida, já na ordem
        return [{"text": sc.get("text", ""), "scene": sc.get("scene") or sc.get("text", "")} for sc in script["scenes"]][:n]
    image_scenes = script.get("image_scenes", {})
    base = [
        {"text": script[f], "scene": image_scenes.get(f) or script[f]}
        for f in BEAT_FIELDS
        if script.get(f)
    ]
    if n <= len(base):
        return base[:n]

    extra_needed = n - len(base)
    dev_idx = BEAT_FIELDS.index("development") if "development" in script else 1
    dev_sentences = _split_sentences(script.get("development", ""))
    if len(dev_sentences) < extra_needed + 1:
        return base  # não tem como quebrar mais sem virar frase solta demais

    # substitui o beat "development" único pelas frases dele — sem cena
    # pré-calculada, usa a frase crua (raro, e mais barato que chamar de novo)
    extra = [{"text": s, "scene": s} for s in dev_sentences]
    result = base[:dev_idx] + extra + base[dev_idx + 1 :]
    return result[:n]


def build_prompt(scene: str, config: dict, continuity: bool = False) -> str:
    art_style = config.get("art_style", "")
    avoid = config.get("art_style_avoid", "")
    if continuity:
        # imagem 2+ do mesmo vídeo: a referência é a imagem anterior gerada
        # (mesmo personagem/mundo). Redação testada: variar pose/câmera/ambiente
        # de verdade, nunca clonar a composição da referência.
        prompt = (
            f"This continues the same story as the reference image, a new moment in the "
            f"narrative — a different image, not a repeat. If this new scene naturally "
            f"includes the main character, it MUST be the same person/identity as in the "
            f"reference — but do NOT repeat the same pose, gesture, body position, camera "
            f"angle, or environment as the reference. Vary the setting and the character's "
            f"posture substantially. If this scene does not call for the character to be "
            f"present at all, do not include them. New scene: {scene}"
        )
    else:
        prompt = f"{scene}."
    prompt += f" {art_style}"
    if avoid:
        prompt += f" Avoid: {avoid}."
    aspecto = "Widescreen 16:9" if str(config.get("image_size", "")).startswith("1536") else "Vertical 9:16"
    prompt += f" {aspecto} composition, no text, no captions, no watermark, no illegible writing."
    safety = config.get("image_safety")
    if safety and safety.get("layer_1_prevention"):
        prompt += f" IMPORTANT composition rule: {safety['layer_1_prevention']}"
    return prompt


def _strip_trigger(prompt: str) -> str:
    """Nota: reescrita simples pra layer 2 (retry) — remove a última
    cláusula (depois da última vírgula) e reforça composição segura. Upgrade:
    reescrita mais inteligente (ex: via Claude) se o strip ingênuo não bastar
    na prática — hoje não sabemos qual trigger real bloqueia sem testar."""
    if "," in prompt:
        prompt = prompt.rsplit(",", 1)[0]
    return prompt + ", safe for work, tasteful composition, no explicit content"


def _generate_edit(prompt: str, reference: Path, key: str, quality: str, size: str = "1024x1536") -> bytes:
    with open(reference, "rb") as f:
        resp = requests.post(
            OPENAI_EDIT_URL,
            headers={"Authorization": f"Bearer {key}"},
            files={"image": (reference.name, f, "image/png")},
            data={"model": MODEL, "prompt": prompt, "size": size, "n": 1, "quality": quality},
            timeout=120,
        )
    resp.raise_for_status()
    return base64.b64decode(resp.json()["data"][0]["b64_json"])


def _generate_text_only(prompt: str, key: str, quality: str, size: str = "1024x1536") -> bytes:
    resp = requests.post(
        OPENAI_GEN_URL,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={"model": MODEL, "prompt": prompt, "size": size, "n": 1, "quality": quality},
        timeout=120,
    )
    resp.raise_for_status()
    return base64.b64decode(resp.json()["data"][0]["b64_json"])


def generate_one(
    prompt: str, key: str, reference: Path | None = None, quality: str = "low", max_retries: int = 3,
    size: str = "1024x1536",
) -> bytes:
    for attempt in range(max_retries):
        try:
            if reference:
                return _generate_edit(prompt, reference, key, quality, size)
            return _generate_text_only(prompt, key, quality, size)
        except requests.HTTPError as e:
            body = e.response.text.lower() if e.response is not None else ""
            blocked = e.response is not None and e.response.status_code in (400, 403, 422) and (
                "content" in body or "safety" in body or "moderation" in body
            )
            if blocked:
                prompt = _strip_trigger(prompt)
                time.sleep(1)
                continue
            raise
    raise RuntimeError("retries esgotados (layer 2) — cai pro fallback (layer 3)")


def _fallback_asset(project_id: str) -> bytes | None:
    assets_dir = ROOT / "assets" / project_id
    candidates = [p for p in assets_dir.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png")]
    return candidates[0].read_bytes() if candidates else None


def generate_images(project_id: str, script: dict, out_dir: Path) -> list[Path]:
    config = json.loads((ROOT / "config" / f"{project_id}.json").read_text(encoding="utf-8"))
    n = config.get("images_per_video", 10)
    if isinstance(n, list):
        n = round(sum(n) / len(n))
    quality = config.get("image_quality", "low")
    size = config.get("image_size", "1024x1536")  # 9:16 vertical; 1536x1024 se quiser 16:9
    beats = beats_from_script(script, n)
    key = _api_key()

    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    previous_image: Path | None = None
    for i, beat in enumerate(beats):
        scene = beat["scene"]
        continuity = previous_image is not None
        prompt = build_prompt(scene, config, continuity=continuity)
        try:
            img_bytes = generate_one(prompt, key, reference=previous_image, quality=quality, size=size)
        except RuntimeError:
            img_bytes = _fallback_asset(project_id)
            if img_bytes is None:
                raise RuntimeError(
                    f"imagem {i}: layer 2 esgotada e sem asset de fallback em assets/{project_id}/ "
                    "— coloque uma imagem genérica nessa pasta ou ajuste o prompt."
                )
        path = out_dir / f"img_{i:03d}.png"
        path.write_bytes(img_bytes)
        paths.append(path)
        previous_image = path
    return paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_id")
    ap.add_argument("--script", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()

    script = json.loads(Path(args.script).read_text(encoding="utf-8"))
    paths = generate_images(args.project_id, script, Path(args.out_dir))
    print(f"{len(paths)} imagens escritas em {args.out_dir}")


if __name__ == "__main__":
    main()
