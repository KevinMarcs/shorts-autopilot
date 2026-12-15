# Guía paso a paso (Español)

[English](guide.en.md) · [Português](guide.pt-BR.md) · [Volver al README](../README.es.md)

Esta guía te lleva desde cero (sin experiencia en programación) hasta tu primer short terminado, en **Windows**. Sigue los pasos numerados en orden. El proyecto también se prueba en Linux, y se dan algunos comandos de Linux donde difieren.

## Qué se verificó y qué no

| Elemento | Cómo se comprobó |
|---|---|
| Instalación de las dependencias de Python, importación de todos los módulos, 12 pruebas unitarias, ejecución sin conexión de las etapas 05 a 07 | Automáticamente en los runners `ubuntu` y `windows` de GitHub (mira el distintivo "tests" y la pestaña Actions). No se usó ningún ordenador del autor; los runners son la única verificación. |
| Instalación de ffmpeg con `apt` (Linux) y `choco` (Windows) | Hecha en los mismos runners. `winget` y las descargas manuales de abajo **no** las ejecutó el autor. |
| Etapas 02, 03, 04 con claves reales | **No probadas de punta a punta** en este repositorio público (requieren cuentas de pago). Sin claves, se verificó que se detienen con un mensaje claro. |
| Etapa 01 con Google Sheets | **Sin probar.** Lo predeterminado (archivo local) sí está probado. |
| Páginas de cuenta de Anthropic, ElevenLabs, OpenAI | Sus botones y menús cambian. Los pasos siguen la documentación oficial tal como se encontró el 15/12/2026; si una pantalla es distinta, sigue la página del propio servicio. |

Importante: este proyecto **no sube videos a YouTube**. La etapa 07 solo escribe un archivo `package.json` con título, descripción, etiquetas y una hora sugerida. Por eso **no** necesitas clave de la API de YouTube ni inicio de sesión OAuth. Tú subes el video terminado (YouTube Studio) o con tu propia herramienta.

## Parte 1. Instalar las herramientas

### 1. Python (3.10 o superior; las pruebas automáticas usan 3.12)

- **Windows:** descarga el instalador de https://www.python.org/downloads/ , ejecútalo y **marca "Add python.exe to PATH"** en la primera pantalla antes de pulsar Install. Luego abre el menú Inicio, escribe `PowerShell`, ábrelo y comprueba: `python --version`. Debe mostrar un número de versión.
- **Linux (Debian/Ubuntu):** abre una terminal y ejecuta `sudo apt install python3 python3-venv python3-pip` (no ejecutado por el autor; las pruebas automáticas usan Python 3.12 de la acción de setup de GitHub). Comprueba `python3 --version`. En Linux usa `python3` donde la guía dice `python` fuera del entorno virtual (dentro de él, `python` funciona).

### 2. ffmpeg

- **Windows:** en PowerShell ejecuta `winget install Gyan.FFmpeg` (no ejecutado por el autor), o descarga una versión "full" de https://ffmpeg.org/download.html y añade su carpeta `bin` al PATH. Cierra y reabre PowerShell y comprueba `ffmpeg -version`.
- **Linux (Debian/Ubuntu):** `sudo apt install ffmpeg` (es lo que usa el runner Ubuntu, y pasó). Comprueba `ffmpeg -version`.

La versión debe incluir **libass** (el dibujante de subtítulos). Compruébalo con `ffmpeg -filters` y busca una línea con `ass`. Las versiones "full" de Windows y el paquete de Ubuntu la incluyen.

### 3. Obtener el proyecto

Opción A, con Git (https://git-scm.com/downloads en Windows; en Linux `sudo apt install git`):

```
git clone https://github.com/KevinMarcs/shorts-autopilot.git
cd shorts-autopilot
```

Opción B, sin Git: abre https://github.com/KevinMarcs/shorts-autopilot, pulsa el botón verde **Code**, **Download ZIP**, descomprime y, en la terminal, entra en la carpeta descomprimida con `cd` (por ejemplo `cd Downloads/shorts-autopilot-main`).

### 4. Crear el entorno virtual e instalar las dependencias

El entorno virtual es una carpeta privada para los paquetes de Python de este proyecto; así no se toca el resto del ordenador.

Windows (PowerShell):

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Si PowerShell dice `running scripts is disabled on this system`, omite la línea de activación y escribe `.venv\Scripts\` delante de los comandos (por ejemplo `.venv\Scripts\python.exe tests\run_all.py`, `.venv\Scripts\pip.exe install -r requirements.txt`).

Linux (terminal):

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Con el entorno activo, la línea empieza por `(.venv)`. Cada vez que abras una terminal nueva, vuelve a la carpeta del proyecto y actívalo otra vez.

### 5. Comprobar que todo funciona (sin claves)

```
python tests/run_all.py
```

Última línea esperada: `12 passed, 0 failed`. Después:

```
python tests/smoke_offline.py
```

Esperado: `OK — stages 01 (dry-run) and the missing-key errors of 02/03/04` y dos líneas `OK` más. Si aparece `SKIP — ffmpeg/ffprobe not found`, vuelve al paso 2.

## Parte 2. Crear las cuentas y las claves

Son tres servicios de pago. Cada uno cobra por lo que usas, así que define primero un límite de gasto. **Los precios cambian: abre la página oficial de precios, no confíes en cifras copiadas de otro lugar.** En esta guía no se cita ningún precio a propósito, y el autor no abrió las páginas de abajo, solo las enlazó.

| Servicio | Para qué | Precios oficiales |
|---|---|---|
| Anthropic (Claude) | escribe el guion (etapa 02) | https://www.anthropic.com/pricing y la página de precios de la API en https://platform.claude.com/docs |
| ElevenLabs | narración (etapa 03) | https://elevenlabs.io/pricing/api |
| OpenAI | imágenes (etapa 04) | https://platform.openai.com/docs/pricing |

### 6. Clave de Anthropic (`ANTHROPIC_API_KEY`)

1. Crea una cuenta en https://platform.claude.com (la Claude Console) y añade un método de pago o créditos en Billing.
2. Abre **API keys**, pulsa **Create key**, ponle un nombre y copia la clave al momento. Solo se muestra una vez.
3. Límite de gasto: según la documentación oficial (https://platform.claude.com/docs/en/manage-claude/workspaces), en la Console, en **Workspaces**, elige el workspace, abre **Workspace limits** y pulsa **Set limit** junto a **Monthly spend limit**. Los límites generales de la organización están en https://platform.claude.com/docs/en/api/rate-limits.

### 7. Clave de ElevenLabs (`ELEVENLABS_API_KEY`) y el ID de una voz

1. Crea una cuenta en https://elevenlabs.io y elige un plan (hay un plan gratuito con cuota pequeña; mira la página de precios). La API es aparte de los minutos del sitio web, así que lee en la página de precios lo que te corresponde.
2. Crea una clave de API en los ajustes de desarrollador/API keys de la cuenta. Según la documentación oficial (https://elevenlabs.io/docs/overview/administration/workspaces/api-keys), la clave se puede restringir a algunos endpoints y tener una **cuota de créditos**: define una cuota para que un error no gaste todo. La etapa 03 necesita permiso para text to speech.
3. Elige una voz en la sección **Voices** y copia su **voice ID** (el código largo de letras y números en los detalles de la voz). Lo pegarás en la configuración del canal más adelante. Si el botón cambió de sitio, busca "voice ID" en la documentación de ElevenLabs.

### 7b. Clave de imágenes (`OPENAI_API_KEY`)

1. Crea una cuenta en https://platform.openai.com y añade créditos (la facturación prepago se describe en https://help.openai.com/en/articles/8264644-setting-up-and-managing-prepaid-api-billing).
2. Crea una clave de API en la página de API keys. Según https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform puedes definir un **límite mensual estricto en la clave** al crearla (si la opción existe en tu proyecto) y un límite para todo el proyecto en **Limits** del proyecto.
3. El modelo de imágenes debe estar disponible para tu cuenta (OpenAI puede exigir verificación de identidad para algunos modelos de imagen). Si la etapa 04 da error de modelo, mira "Problemas comunes" más abajo.

### 8. YouTube

Nada que configurar en este repositorio (mira la nota del principio). Subir el video es un paso tuyo, cuando esté terminado.

## Parte 3. Poner las claves en la terminal, campo por campo

El programa lee **variables de entorno reales**. **No** lee archivos `.env`, así que crear uno no hace nada por sí solo. `.env.example` es solo una lista de comprobación de los nombres.

| Variable | La usa | ¿Obligatoria? | Qué poner |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | etapa 02 | sí | la clave de Anthropic |
| `ELEVENLABS_API_KEY` | etapa 03 | sí | la clave de ElevenLabs |
| `OPENAI_API_KEY` | etapa 04 | sí | la clave de OpenAI |
| `SHORTS_CLAUDE_MODEL` | etapa 02 | no | nombre de un modelo Claude; vacío vale `claude-sonnet-5-5` |
| `SHORTS_IMAGE_MODEL` | etapa 04 | no | nombre de un modelo de imagen; vacío vale `gpt-image-2` |
| `GOOGLE_OAUTH_CLIENT_JSON` / `GOOGLE_SERVICE_ACCOUNT_JSON` | etapa 01 | solo si usas Google Sheets | ruta del archivo JSON de Google |
| `SHORTS_STATE_DIR` / `SHORTS_LOGS_DIR` | etapa 07 | no | carpetas del estado de agenda y del registro de errores (por defecto `state/`, `logs/`) |

PowerShell de Windows (vale solo en esta ventana; pega de nuevo en cada ventana nueva):

```
$env:ANTHROPIC_API_KEY = "pega-tu-clave-aqui"
$env:ELEVENLABS_API_KEY = "pega-tu-clave-aqui"
$env:OPENAI_API_KEY = "pega-tu-clave-aqui"
```

Terminal de Linux (vale solo en esta ventana):

```
export ANTHROPIC_API_KEY="pega-tu-clave-aqui"
export ELEVENLABS_API_KEY="pega-tu-clave-aqui"
export OPENAI_API_KEY="pega-tu-clave-aqui"
```

Nunca guardes claves dentro de la carpeta del proyecto ni las pegues en chats o capturas de pantalla. Si una clave se filtra, bórrala en el sitio del servicio y crea otra.

## Parte 4. Configurar tu canal

### 9. Copiar y editar la configuración

Haz una copia de `config/example-channel.json` llamada `config/mi-canal.json` (cualquier nombre sin espacios). Ábrela en un editor de texto (Bloc de notas o VS Code) y cambia:

| Campo | Significado |
|---|---|
| `project_id`, `project_name` | el mismo nombre que el archivo, y un nombre para mostrar |
| `language` | idioma de la narración, por ejemplo `en`, `pt`, `es`. El guion se escribe directamente en él. |
| `duration_sec` | rango de duración objetivo en segundos, por ejemplo `[45, 60]` |
| `images_per_video` | cuántas imágenes; cada una cuesta dinero. 5 es lo del ejemplo. |
| `themes_file` | ruta de tu lista de temas (paso 11) |
| `voice.voice_id` | el ID de voz del paso 7. Es el único campo que **debes** cambiar. |
| `voice.model_id` | modelo de ElevenLabs, por ejemplo `eleven_multilingual_v2` |
| `captions.mode` | `line` (2 a 3 palabras a la vez) o `word_by_word` |
| `captions.font` | nombre de la familia de la fuente; mira el paso 12 |
| `art_style`, `art_style_avoid` | cómo son las imágenes, en inglés, y qué evitar |
| `loop` | `{"enabled": false}`, o `opening_line` / `closing_line` fijas (mira `config/example-wordbyword.json`) |
| `youtube` | categoría, etiquetas, zona horaria y `daily_slots` que usa la etapa 07 |

Mantén el archivo como JSON válido: comillas rectas, comas entre elementos, ninguna después del último.

### 10. Escribir las reglas del canal

Copia `knowledge/example-channel/roteirista.md` a `knowledge/mi-canal/roteirista.md` (crea la carpeta) y reescríbelo con la voz y las reglas de tu canal. La etapa 02 lee ese archivo. Si falta, la etapa 02 avisa: `warning: knowledge/mi-canal/roteirista.md not found`.

### 11. Añadir temas

Copia `themes/example-channel.json` a `themes/mi-canal.json`. Cada elemento tiene `titulo`, `resumo` y `status` (déjalo vacío). La etapa 01 elige el primer elemento cuyo estado no sea `usado` y lo marca como `usado` en el archivo.

### 12. Fuentes y música (opcional)

Las fuentes y la música no vienen incluidas. Pon archivos de fuente (`.ttf`/`.otf`, por ejemplo las gratuitas de https://fonts.google.com) en `assets/fonts/`; el nombre de la familia debe coincidir con `captions.font`, si no se usa una fuente del sistema. Las pistas libres de derechos van en `assets/mi-canal/music/`; sin ellas el video sale solo con narración (o pasa `--no-music`). Revisa la licencia de cada pista.

## Parte 5. Ejecutar

### 13. Mira primero el plan (gratis)

```
python engine/runner/run_pipeline.py mi-canal --dry-run
```

Muestra los siete comandos y `dry run only`. No se gasta nada.

### 14. Ejecutar todo

```
python engine/runner/run_pipeline.py mi-canal
```

Las etapas 02, 03 y 04 gastan dinero. El runner muestra la carpeta de la corrida (`run/mi-canal/<fecha-hora>`) y, en cada etapa, `[01 pick_theme] running` y así sucesivamente. Si falla, corrige la causa y ejecuta el mismo comando con `--run-dir <esa carpeta>`: las etapas terminadas se omiten.

### 15. O ejecutar cada etapa a mano, y qué deberías ver

Cambia `run/x` por tu carpeta. En Linux el `*` del argumento de imágenes lo expande el shell; en PowerShell escribe `(Get-ChildItem run/x/images/img_*.png).FullName` en su lugar.

| Etapa | Comando | Salida esperada | Archivos |
|---|---|---|---|
| 01 | `python engine/stages/01_pick_theme/pick_theme.py mi-canal --out run/x/theme.json` | `theme.json escrito em run/x/theme.json` | `theme.json` |
| 02 | `python engine/stages/02_script/script_stage.py mi-canal --theme run/x/theme.json --out run/x/script.json` | `script.json escrito em ...` | `script.json` |
| 03 | `python engine/stages/03_voice/voice_stage.py mi-canal --script run/x/script.json --out-audio run/x/audio.mp3 --out-timestamps run/x/timestamps.json` | `audio.mp3 escrito em ... (N bytes)` y `timestamps escritos em ...` | `audio.mp3`, `timestamps.json` |
| 04 | `python engine/stages/04_images/image_stage.py mi-canal --script run/x/script.json --out-dir run/x/images` | `N imagens escritas em run/x/images` | `img_000.png` ... |
| 05 | `python engine/stages/05_assemble_ffmpeg/assemble_stage.py mi-canal --images run/x/images/img_*.png --audio run/x/audio.mp3 --script run/x/script.json --timestamps run/x/timestamps.json --out run/x/video_no_captions.mp4` | `video_no_captions.mp4 escrito em ...` | `video_no_captions.mp4` |
| 06 | `python engine/stages/06_captions/caption_stage.py mi-canal --timestamps run/x/timestamps.json --video run/x/video_no_captions.mp4 --out run/x/video_final.mp4` | `.ass escrito em ...` y luego `video_final.mp4 escrito em ...` | `video_final.mp4`, `video_final.ass` |
| 07 | `python engine/stages/07_publish_package/package_stage.py mi-canal --script run/x/script.json --video run/x/video_final.mp4 --out run/x/package.json` | `pacote escrito em ... — publishAt ...` | `package.json` |

Solo el resultado final de las etapas 05, 06 y 07 y los mensajes de la 01 se verificaron automáticamente; las salidas esperadas de 02, 03 y 04 se leyeron del código, no de una ejecución real. (Algunos mensajes del programa están en portugués; se muestran tal cual.)

La etapa 01 modifica tu archivo de temas (marca el tema como `usado`); `--dry-run` solo mira.

### 16. Publicar

Abre `run/.../video_final.mp4` y revísalo. Súbelo tú mismo en YouTube Studio, usando `package.json` como fuente del título, la descripción, las etiquetas y la hora sugerida (`publishAt`). Marca el video como contenido alterado o sintético si la plataforma lo pide, y sigue la política de cada plataforma sobre contenido de IA.

## Parte 6. Problemas comunes

| Ves | Por qué | Solución |
|---|---|---|
| `python` no se reconoce / `command not found: python` | Python no instalado o fuera del PATH | Reinstala marcando "Add python.exe to PATH" (Windows); en Linux usa `python3` fuera del entorno virtual |
| `running scripts is disabled on this system` | PowerShell bloquea el script de activación | Usa `.venv\Scripts\python.exe` y `.venv\Scripts\pip.exe` directamente |
| `ModuleNotFoundError: No module named 'anthropic'` (o `requests`) | Entorno no activo o dependencias sin instalar | Activa `.venv` y ejecuta `pip install -r requirements.txt` |
| `missing environment variable ANTHROPIC_API_KEY (needed by stage 02, script)` (igual para `ELEVENLABS_API_KEY`, `OPENAI_API_KEY`) | Variable sin definir en esta ventana de la terminal | Parte 3, en la misma ventana que ejecuta el comando |
| `config/mi-canal.json not found (copy config/example-channel.json)` | Nombre de canal equivocado o archivo ausente | Usa el nombre del archivo sin `.json` |
| `config/mi-canal.json has no voice.voice_id (get it from your ElevenLabs voice library)` | `voice_id` vacío | Paso 7 |
| `no themes left for mi-canal — no row unused (all marked used).` | Todos los temas tienen `status` `usado` | Añade temas o borra los `status` |
| `FileNotFoundError` que menciona `ffmpeg` / `ffprobe` | ffmpeg fuera del PATH | Paso 2, y abre una terminal nueva |
| Subtítulos con otra fuente | Falta el archivo de la fuente | Paso 12 |
| `imagem N: layer 2 esgotada e sem asset de fallback` | La API de imágenes bloqueó el prompt 3 veces | Suaviza `art_style` o el tema, o pon una imagen genérica en `assets/mi-canal/` |
| HTTP 401 o 403 | Clave incorrecta, vencida o sin permiso | Crea otra clave; revisa créditos y permisos |
| HTTP 404 o 400 sobre un modelo | El nombre del modelo no está disponible en tu cuenta | Define `SHORTS_CLAUDE_MODEL` o `SHORTS_IMAGE_MODEL` |
| HTTP 429 | Se alcanzó el límite de uso o de gasto | Espera, o sube el límite que definiste en la Parte 2 |
| `Claude's answer was cut off at max_tokens; the script is incomplete, not using it.` | La respuesta llegó al límite de tamaño | Ejecuta la etapa 02 de nuevo; reduce `duration_sec` |
| `ZoneInfoNotFoundError` | Sin base de datos de zonas horarias (Windows) | `pip install tzdata` |
| `aviso: closing_reveal não bateu com full_narration` | La frase final no está en la narración palabra por palabra | Inofensivo; se omiten los efectos de suspenso que dependen de ella. Ejecuta la etapa 02 de nuevo si los quieres |

Si algo más falla, abre un issue en https://github.com/KevinMarcs/shorts-autopilot/issues con la etapa, el comando exacto y el texto del error **sin ninguna clave**.
