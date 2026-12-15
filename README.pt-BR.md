<p align="center"><img src="assets/banner.svg" alt="Shorts Autopilot" width="720"></p>

<p align="center">
  <a href="https://github.com/KevinMarcs/shorts-autopilot/actions/workflows/tests.yml"><img alt="tests" src="https://github.com/KevinMarcs/shorts-autopilot/actions/workflows/tests.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="tested on python 3.12 and 3.13" src="https://img.shields.io/badge/python-3.12%20%7C%203.13%20tested-blue.svg">
  <img alt="requires ffmpeg" src="https://img.shields.io/badge/requires-ffmpeg-informational.svg">
</p>

[English](README.md) · **Português** · [Español](README.es.md)

Um motor em Python que transforma um tema num short vertical pronto (1080x1920): roteiro escrito pelo Claude, narração com ElevenLabs, imagens com a OpenAI, montagem com movimento Ken Burns e legendas queimadas com ffmpeg, mais um pacote de metadados pronto para publicar.

<p align="center"><img src="assets/pipeline.svg" alt="Pipeline: 01 pick_theme, 02 script, 03 voice, 04 images, 05 assemble, 06 captions, 07 publish package" width="900"></p>

Tudo que é específico do canal (voz, legendas, estilo de arte, frases de loop, horários) fica num arquivo JSON por canal em `config/`. O motor em si é genérico.

## Comece aqui

O guia completo, passo a passo para iniciantes, para **Windows** (com notas de Linux): Python, Git, ffmpeg, cada conta e chave, limites de gasto, configuração do canal, cada estágio com a saída esperada, publicação e erros comuns:

**[Leia o guia passo a passo](docs/guide.pt-BR.md)**

Início rápido, se você já se vira (Python 3.10+, ffmpeg com libass no PATH):

```
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1      Linux: source .venv/bin/activate
pip install -r requirements.txt
python tests/run_all.py
python engine/runner/run_pipeline.py example-channel --dry-run
```

## Situação, sem enfeite

| Verificação | Resultado |
|---|---|
| Instalação, importação de todos os módulos, 12 testes unitários, execução offline dos estágios 05 a 07 | Rodam automaticamente nos runners Linux e Windows do GitHub (selo acima). O projeto é testado só no Windows e no Linux. |
| Estágios 02, 03, 04 com chaves reais | **Não testados de ponta a ponta** neste repositório público (APIs pagas). Sem chaves, param com mensagem que nomeia a variável que falta. |
| Estágio 01 com Google Sheets | **Não testado** (o padrão, arquivo local de temas, é testado). |
| Estágio 07 | Só grava o `package.json`. **Não** envia ao YouTube. |

## License

MIT, veja [LICENSE](LICENSE). Veja [CONTRIBUTING.md](CONTRIBUTING.md) (em inglês); issues e pull requests são bem-vindos. Mantenha chaves, dados pessoais e mídia de terceiros fora dos commits.
