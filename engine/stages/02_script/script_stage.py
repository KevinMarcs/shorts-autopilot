"""Stage 02 — script.

Reads theme.json (stage 01) + config/<project_id>.json + the project's
roteirista.md + the 2 shared knowledge docs, calls the Claude API, and
writes script.json (GPC structure: Gancho / Progresso / Clímax).

Usage:
    python script_stage.py <project_id> --theme PATH [--out PATH]

Auth: ANTHROPIC_API_KEY env var. Model: SHORTS_CLAUDE_MODEL env var (default claude-sonnet-5-5).
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

STAGE_DIR = Path(__file__).parent
ROOT = STAGE_DIR.parent.parent.parent
MODEL = os.environ.get("SHORTS_CLAUDE_MODEL") or "claude-sonnet-5-5"
MOOD_VOCAB = ["melancholic", "contemplative", "tense", "dramatic", "hopeful", "solemn", "mysterious"]

SCHEMA_INSTRUCTIONS = """
REGRA CRÍTICA DO HOOK — gap de curiosidade máximo: o hook nunca nomeia o dilema, a escolha,
o tema central ou o desfecho. Ele mostra um EFEITO ou estado estranho/intrigante sem revelar
a CAUSA. Errado (entrega demais): "The deep sea is silent because the pressure crushes sound."
— isso já conta a causa, a pergunta morre ali. Certo (mantém gap): "At the bottom of the
ocean, a creature is shouting. And nothing answers." — mostra sintoma, esconde causa, obriga
a continuar assistindo pra descobrir o quê/porquê. Teste antes de responder: se o hook sozinho já deixa
claro do que o vídeo trata, reescreve.

REGRA DE NARRAÇÃO COM INTENÇÃO — pontuação é pausa dramática, não só gramática: o texto
vai virar áudio narrado, então pontua pra guiar a interpretação, não só pra
estar gramaticalmente correto. Usa reticências "..." pra pausa de suspense entre a
consequência e o efeito (ex: "He already knew the price... It was his own life.")
e travessão/vírgula longa onde a fala precisa respirar antes de uma virada. Isso vale pro
`full_narration` inteiro, não só o hook — cada frase carrega intenção dramática na pontuação.

RESPIRO DE PARÁGRAFO — além da pontuação, `full_narration` pode ter quebra de linha dupla
(uma linha em branco) entre frases, mas SÓ onde a cadência dramática pede — nunca
mecanicamente entre todas as frases. Coloca a quebra quando: a frase anterior fecha uma ideia
e a próxima precisa de um instante de silêncio antes de continuar (depois de uma revelação,
antes de uma virada, num momento de peso emocional). NÃO coloca quebra entre frases que fluem
juntas naturalmente (uma explicação continuando o raciocínio anterior, por exemplo). Você
entende a narrativa que acabou de escrever — decide isso como diretor de cena, não como regra
cega de formatação.

CENA VISUAL POR BEAT — pro estágio de imagem, evita uma chamada de API extra por imagem: pra
cada um dos 5 beats (hook/development/climax_line/reflection_or_consequence/closing_reveal),
traduz a linha numa cena visual SIMBÓLICA/ATMOSFÉRICA, em inglês, pra virar imagem depois — nunca
uma ilustração literal da frase. Regra central (regra de direção, não invenção): a
imagem carrega a SENSAÇÃO do momento, não a AÇÃO literal. Se a frase fala de solidão, não é "um
homem sozinho numa cadeira" — é uma figura pequena diante de um espaço vasto (oceano, corredor,
paisagem), a escala comunicando a emoção. Espaço negativo generoso. O personagem nunca "posa"
pra câmera nem preenche o quadro — ele existe dentro de um mundo maior que ele. Uma frase só por
beat, em inglês, uma cena concreta e filmável que EVOCA aquilo — não metáfora abstrata tipo
"solidão visualizada". Vai no campo `image_scenes` do JSON abaixo, uma chave por beat.

__AUDIO_TAGS_BLOCK__Responda APENAS com um JSON válido, sem markdown, sem explicação, no formato exato:
{
  "hook": "texto do gancho (0-5s) — efeito/estado intrigante, NUNCA a causa/tema/dilema",
  "development": "escalada emocional / desenvolvimento",
  "climax_line": "a frase da escolha impossível / virada / clímax",
  "reflection_or_consequence": "consequência emocional e/ou reflexão universal",
  "closing_reveal": "fechamento — revelação final ou ponte pro CTA, conforme o projeto",
  "full_narration": "texto completo de narração, na ordem em que é falado, pronto pro estágio de voz",
  "checkpoints": [{"time_sec": 15, "rehook_line": "frase curta de rehook verbal nesse ponto, ou null se não aplicável"}],
  "mood": "UMA palavra da lista, o clima emocional dominante do roteiro inteiro (usada pra escolher trilha de fundo): __MOOD_LIST__",
  "image_scenes": {
    "hook": "cena simbólica em inglês pro hook, ver regra CENA VISUAL POR BEAT acima",
    "development": "idem pro development",
    "climax_line": "idem pro climax_line",
    "reflection_or_consequence": "idem pro reflection_or_consequence",
    "closing_reveal": "idem pro closing_reveal"
  },
  "estimated_duration_sec": 75,
  "word_count": 140
}
checkpoints: um item por marcador de corte (ponto onde a imagem troca e a pergunta reabre)
(se o config não pedir rehook verbal, deixa rehook_line null mas mantém o time_sec).
Quando rehook_line existir, ela é FALADA: a mesma frase precisa aparecer, palavra por
palavra, dentro do `full_narration` (e do campo do beat correspondente) naquele ponto —
uma rehook que só existe no campo checkpoints nunca vira áudio.
""".replace("__MOOD_LIST__", " | ".join(MOOD_VOCAB))

AUDIO_TAGS_INSTRUCTIONS = """
AUDIO TAGS (eleven_v3) — a narração deste projeto usa o modelo eleven_v3, que interpreta
tags entre colchetes como DIREÇÃO DE CENA — nunca lidas em voz alta — tipo [sighs], [pause],
[sorrowful], [firmly], [whispers]. Usa de 3 a 6 no `full_narration` inteiro, só nos pontos de
peso emocional real (nunca uma por frase) — mesma lógica de "menos é mais" da REGRA DE
NARRAÇÃO COM INTENÇÃO acima, em tag em vez de pontuação. Exemplo: "[sorrowful]
The last lantern went out that night..." e mais adiante "[firmly] This is the
price of staying silent." — a tag muda o REGISTRO da voz; pontuação e CAPS
continuam fazendo o resto do trabalho de cadência.

Não existe mais uma 2ª chamada separada de voz pro CTA/closing_reveal (eleven_v3 não aceita
costurar 2 áudios) — corpo inteiro + closing_reveal saem narrados juntos, na MESMA chamada. É
uma tag tipo [firmly] bem no início do closing_reveal que marca a virada de tom pro
fechamento, não mais um parâmetro de voz diferente.

"""


def _audio_tags_block(config: dict) -> str:
    model_id = (config.get("voice") or {}).get("model_id")
    return AUDIO_TAGS_INSTRUCTIONS if model_id == "eleven_v3" else ""


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def build_prompt(project_id: str, config: dict, theme: dict) -> tuple[str, str]:
    knowledge_dir = ROOT / "knowledge"
    roteirista = _read(knowledge_dir / project_id / "roteirista.md")
    metodo = _read(knowledge_dir / "_metodo-mineracao-e-pesquisa.md")
    pacote = _read(knowledge_dir / "_pacote-e-retencao.md")

    loop = config.get("loop", {})
    hook_style = config.get("hook_style", {})
    suspense = config.get("suspense_techniques", {})

    if not roteirista:
        print(f"warning: knowledge/{project_id}/roteirista.md not found; the scriptwriter rules will be empty.", file=sys.stderr)
    language = config.get("language", "en")

    system = f"""Você é o roteirista do canal {config.get('project_name', project_id)}.
IDIOMA DA NARRAÇÃO E DE TODOS OS CAMPOS DO JSON (exceto image_scenes, sempre em inglês): "{language}". Escreva a narração direto nesse idioma, nunca traduza do português.

# Base de conhecimento do roteirista (regras completas, seguir à risca)
{roteirista}

# Método de mineração e ângulo (compartilhado entre projetos)
{metodo}

# Embalagem e retenção (compartilhado entre projetos)
{pacote}

# Regras de loop/hook deste projeto (config/{project_id}.json)
loop.enabled = {loop.get('enabled')}
{"Use OBRIGATORIAMENTE a abertura e fechamento fixos abaixo:" if loop.get('enabled') else "SEM frase-molde fixa — hook in medias res específico do tema:"}
{json.dumps(loop if loop.get('enabled') else hook_style, ensure_ascii=False, indent=2)}

# Técnicas de suspense aprovadas (aplicar quando fizerem sentido no roteiro)
{json.dumps(suspense, ensure_ascii=False, indent=2)}

# Duração alvo
{config.get('duration_sec')} segundos — {config.get('duration_note', '')}

{SCHEMA_INSTRUCTIONS.replace("__AUDIO_TAGS_BLOCK__", _audio_tags_block(config))}
"""

    user = f"""Tema escolhido (da lista de temas, já marcado como usado):
Título: {theme.get('titulo')}
Resumo: {theme.get('resumo')}

Gera o roteiro completo em JSON, seguindo GPC e todas as regras acima.
"""
    return system, user


def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    return json.loads(text)


def generate_script(project_id: str, theme: dict) -> dict:
    import anthropic

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("missing environment variable ANTHROPIC_API_KEY (needed by stage 02, script)")

    config = json.loads((ROOT / "config" / f"{project_id}.json").read_text(encoding="utf-8"))
    client = anthropic.Anthropic(api_key=api_key)

    system, user = build_prompt(project_id, config, theme)
    resp = client.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    if getattr(resp, "stop_reason", None) == "max_tokens":
        raise RuntimeError("Claude's answer was cut off at max_tokens; the script is incomplete, not using it.")
    text_blocks = [b.text for b in resp.content if getattr(b, "type", None) == "text"]
    if not text_blocks:
        raise RuntimeError(f"resposta sem bloco de texto: {resp.content!r}")
    script = _extract_json("".join(text_blocks))
    script["project_id"] = project_id
    script["theme_titulo"] = theme.get("titulo")
    return script


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project_id")
    ap.add_argument("--theme", required=True, help="path pro theme.json (saída do estágio 01)")
    ap.add_argument("--out", help="onde escrever script.json (default: stdout)")
    args = ap.parse_args()

    theme = json.loads(Path(args.theme).read_text(encoding="utf-8"))
    script = generate_script(args.project_id, theme)

    text = json.dumps(script, indent=2, ensure_ascii=False)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"script.json escrito em {args.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
