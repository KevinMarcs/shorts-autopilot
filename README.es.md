<p align="center"><img src="assets/banner.svg" alt="Shorts Autopilot" width="720"></p>

<p align="center">
  <a href="https://github.com/KevinMarcs/shorts-autopilot/actions/workflows/tests.yml"><img alt="tests" src="https://github.com/KevinMarcs/shorts-autopilot/actions/workflows/tests.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="tested on python 3.12 and 3.13" src="https://img.shields.io/badge/python-3.12%20%7C%203.13%20tested-blue.svg">
  <img alt="requires ffmpeg" src="https://img.shields.io/badge/requires-ffmpeg-informational.svg">
</p>

[English](README.md) · [Português](README.pt-BR.md) · **Español**

Un motor en Python que convierte un tema en un short vertical terminado (1080x1920): guion escrito por Claude, narración con ElevenLabs, imágenes con OpenAI, montaje con movimiento Ken Burns y subtítulos incrustados con ffmpeg, más un paquete de metadatos listo para publicar.

<p align="center"><img src="assets/pipeline.svg" alt="Pipeline: 01 pick_theme, 02 script, 03 voice, 04 images, 05 assemble, 06 captions, 07 publish package" width="900"></p>

Todo lo específico del canal (voz, subtítulos, estilo de arte, frases de loop, horarios) vive en un archivo JSON por canal dentro de `config/`. El motor en sí es genérico.

## Empieza aquí

La guía completa, paso a paso para principiantes, para **Windows** (con notas de Linux): Python, Git, ffmpeg, cada cuenta y clave, límites de gasto, configuración del canal, cada etapa con su salida esperada, publicación y errores comunes:

**[Lee la guía paso a paso](docs/guide.es.md)**

Inicio rápido, si ya te defiendes (Python 3.10+, ffmpeg con libass en el PATH):

```
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1      Linux: source .venv/bin/activate
pip install -r requirements.txt
python tests/run_all.py
python engine/runner/run_pipeline.py example-channel --dry-run
```

## Estado, sin adornos

| Comprobación | Resultado |
|---|---|
| Instalación, importación de todos los módulos, 12 pruebas unitarias, ejecución sin conexión de las etapas 05 a 07 | Se ejecutan automáticamente en los runners Linux y Windows de GitHub (distintivo de arriba). El proyecto se prueba solo en Windows y Linux. |
| Etapas 02, 03, 04 con claves reales | **No probadas de punta a punta** en este repositorio público (APIs de pago). Sin claves, se detienen con un mensaje que nombra la variable que falta. |
| Etapa 01 con Google Sheets | **Sin probar** (lo predeterminado, archivo local de temas, sí). |
| Etapa 07 | Solo escribe `package.json`. **No** sube a YouTube. |

## License

MIT, mira [LICENSE](LICENSE). Mira [CONTRIBUTING.md](CONTRIBUTING.md) (en inglés); los issues y pull requests son bienvenidos. Mantén claves, datos personales y contenido de terceros fuera de los commits.
