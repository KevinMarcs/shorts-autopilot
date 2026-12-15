# Guia passo a passo (Português)

[English](guide.en.md) · [Español](guide.es.md) · [Voltar ao README](../README.pt-BR.md)

Este guia leva você do zero (sem experiência com programação) até o primeiro short pronto, no **Windows**. Siga os passos numerados na ordem. O projeto também é testado no Linux, e alguns comandos de Linux aparecem onde diferem.

## O que foi verificado e o que não foi

| Item | Como foi conferido |
|---|---|
| Instalação das dependências Python, importação de todos os módulos, 12 testes unitários, execução offline dos estágios 05 a 07 | Automaticamente nos runners `ubuntu` e `windows` do GitHub (veja o selo "tests" e a aba Actions). Nenhum computador do autor foi usado; os runners são a única verificação. |
| Instalação do ffmpeg com `apt` (Linux) e `choco` (Windows) | Feita nos mesmos runners. O `winget` e os downloads manuais abaixo **não** foram executados pelo autor. |
| Estágios 02, 03, 04 com chaves reais | **Não testados de ponta a ponta** neste repositório público (exigem contas pagas). Sem chaves, foi verificado que param com mensagem clara. |
| Estágio 01 com Google Sheets | **Não testado.** O padrão (arquivo local) é testado. |
| Páginas de conta da Anthropic, ElevenLabs, OpenAI | Botões e menus mudam. Os passos abaixo seguem a documentação oficial como encontrada em 15/12/2026; se uma tela for diferente, siga a página do próprio serviço. |

Importante: este projeto **não envia vídeo ao YouTube**. O estágio 07 só grava um arquivo `package.json` com título, descrição, tags e um horário sugerido. Por isso você **não** precisa de chave da API do YouTube nem de login OAuth. Você mesmo envia o vídeo pronto (YouTube Studio) ou com uma ferramenta sua.

## Parte 1. Instalar as ferramentas

### 1. Python (3.10 ou mais novo; os testes automáticos usam o 3.12)

- **Windows:** baixe o instalador em https://www.python.org/downloads/ , execute e **marque "Add python.exe to PATH"** na primeira tela antes de clicar em Install. Depois abra o menu Iniciar, digite `PowerShell`, abra e confira: `python --version`. Tem de aparecer um número de versão.
- **Linux (Debian/Ubuntu):** abra um terminal e rode `sudo apt install python3 python3-venv python3-pip` (não executado pelo autor; os testes automáticos usam o Python 3.12 da ação de setup do GitHub). Confira `python3 --version`. No Linux use `python3` onde o guia diz `python` fora do ambiente virtual (dentro dele, `python` funciona).

### 2. ffmpeg

- **Windows:** no PowerShell rode `winget install Gyan.FFmpeg` (não executado pelo autor), ou baixe uma versão "full" em https://ffmpeg.org/download.html e coloque a pasta `bin` no PATH. Feche e reabra o PowerShell e confira `ffmpeg -version`.
- **Linux (Debian/Ubuntu):** `sudo apt install ffmpeg` (é o que o runner Ubuntu usa, e passou). Confira `ffmpeg -version`.

A versão precisa ter **libass** (o desenhista de legendas). Confira com `ffmpeg -filters` e procure uma linha com `ass`. As versões "full" do Windows e o pacote do Ubuntu têm.

### 3. Baixar o projeto

Opção A, com Git (https://git-scm.com/downloads no Windows; no Linux `sudo apt install git`):

```
git clone https://github.com/KevinMarcs/shorts-autopilot.git
cd shorts-autopilot
```

Opção B, sem Git: abra https://github.com/KevinMarcs/shorts-autopilot, clique no botão verde **Code**, **Download ZIP**, descompacte e, no terminal, entre na pasta descompactada com `cd` (por exemplo `cd Downloads/shorts-autopilot-main`).

### 4. Criar o ambiente virtual e instalar as dependências

O ambiente virtual é uma pasta privada para os pacotes Python deste projeto, e nada mexe no resto do computador.

Windows (PowerShell):

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Se o PowerShell disser `running scripts is disabled on this system`, pule a linha de ativação e escreva `.venv\Scripts\` na frente dos comandos (por exemplo `.venv\Scripts\python.exe tests\run_all.py`, `.venv\Scripts\pip.exe install -r requirements.txt`).

Linux (terminal):

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Com o ambiente ativo, a linha começa com `(.venv)`. Sempre que abrir um terminal novo, volte à pasta do projeto e ative de novo.

### 5. Conferir se tudo funciona (sem chaves)

```
python tests/run_all.py
```

Última linha esperada: `12 passed, 0 failed`. Depois:

```
python tests/smoke_offline.py
```

Esperado: `OK — stages 01 (dry-run) and the missing-key errors of 02/03/04` e mais duas linhas `OK`. Se aparecer `SKIP — ffmpeg/ffprobe not found`, volte ao passo 2.

## Parte 2. Criar as contas e as chaves

São três serviços pagos. Cada um cobra pelo que você usa, então defina um limite de gasto primeiro. **Preços mudam: abra a página oficial de preços, não confie em números copiados de outro lugar.** Nenhum preço está citado neste guia de propósito, e as páginas abaixo não foram abertas pelo autor, só linkadas.

| Serviço | Para quê | Preços oficiais |
|---|---|---|
| Anthropic (Claude) | escreve o roteiro (estágio 02) | https://www.anthropic.com/pricing e a página de preços da API em https://platform.claude.com/docs |
| ElevenLabs | narração (estágio 03) | https://elevenlabs.io/pricing/api |
| OpenAI | imagens (estágio 04) | https://platform.openai.com/docs/pricing |

### 6. Chave da Anthropic (`ANTHROPIC_API_KEY`)

1. Crie uma conta em https://platform.claude.com (o Claude Console) e adicione forma de pagamento ou créditos em Billing.
2. Abra **API keys**, clique em **Create key**, dê um nome e copie a chave na hora. Ela aparece uma vez só.
3. Limite de gasto: segundo a documentação oficial (https://platform.claude.com/docs/en/manage-claude/workspaces), no Console em **Workspaces**, escolha o workspace, abra **Workspace limits** e clique em **Set limit** ao lado de **Monthly spend limit**. Os limites gerais da organização estão em https://platform.claude.com/docs/en/api/rate-limits.

### 7. Chave da ElevenLabs (`ELEVENLABS_API_KEY`) e o ID de uma voz

1. Crie uma conta em https://elevenlabs.io e escolha um plano (há um plano gratuito com cota pequena; veja a página de preços). A API é separada dos minutos do site, então leia na página de preços o que vale para você.
2. Crie uma chave de API nas configurações de desenvolvedor/API keys da conta. Segundo a documentação oficial (https://elevenlabs.io/docs/overview/administration/workspaces/api-keys), a chave pode ser restrita a alguns endpoints e ter uma **cota de créditos**: defina uma cota para que um erro não gaste tudo. O estágio 03 precisa de permissão para text to speech.
3. Escolha uma voz na seção **Voices** e copie o **voice ID** (o código longo de letras e números nos detalhes da voz). Você vai colá-lo na configuração do canal depois. Se o botão mudou de lugar, procure "voice ID" na documentação da ElevenLabs.

### 7b. Chave de imagens (`OPENAI_API_KEY`)

1. Crie uma conta em https://platform.openai.com e adicione créditos (o faturamento pré-pago está descrito em https://help.openai.com/en/articles/8264644-setting-up-and-managing-prepaid-api-billing).
2. Crie uma chave de API na página de API keys. Segundo https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform é possível definir um **limite mensal rígido na chave** ao criá-la (se a opção existir no seu projeto) e um limite para o projeto inteiro em **Limits** do projeto.
3. O modelo de imagem precisa estar disponível para a sua conta (a OpenAI pode exigir verificação de identidade para alguns modelos de imagem). Se o estágio 04 acusar erro de modelo, veja "Problemas comuns" abaixo.

### 8. YouTube

Nada a configurar neste repositório (veja a nota no começo). O envio é um passo seu, depois que o vídeo estiver pronto.

## Parte 3. Colocar as chaves no terminal, campo por campo

O programa lê **variáveis de ambiente de verdade**. Ele **não** lê arquivo `.env`, então criar um não faz nada sozinho. O `.env.example` é só uma lista de conferência dos nomes.

| Variável | Usada por | Obrigatória? | O que colocar |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | estágio 02 | sim | a chave da Anthropic |
| `ELEVENLABS_API_KEY` | estágio 03 | sim | a chave da ElevenLabs |
| `OPENAI_API_KEY` | estágio 04 | sim | a chave da OpenAI |
| `SHORTS_CLAUDE_MODEL` | estágio 02 | não | nome de um modelo Claude; vazio vale `claude-sonnet-5-5` |
| `SHORTS_IMAGE_MODEL` | estágio 04 | não | nome de um modelo de imagem; vazio vale `gpt-image-2` |
| `GOOGLE_OAUTH_CLIENT_JSON` / `GOOGLE_SERVICE_ACCOUNT_JSON` | estágio 01 | só se usar Google Sheets | caminho do arquivo JSON do Google |
| `SHORTS_STATE_DIR` / `SHORTS_LOGS_DIR` | estágio 07 | não | pastas do estado de agenda e do log de erros (padrão `state/`, `logs/`) |

PowerShell do Windows (vale só nesta janela; cole de novo em cada janela nova):

```
$env:ANTHROPIC_API_KEY = "cole-sua-chave-aqui"
$env:ELEVENLABS_API_KEY = "cole-sua-chave-aqui"
$env:OPENAI_API_KEY = "cole-sua-chave-aqui"
```

Terminal do Linux (vale só nesta janela):

```
export ANTHROPIC_API_KEY="cole-sua-chave-aqui"
export ELEVENLABS_API_KEY="cole-sua-chave-aqui"
export OPENAI_API_KEY="cole-sua-chave-aqui"
```

Nunca salve chaves dentro da pasta do projeto nem cole em conversas ou capturas de tela. Se uma chave vazar, apague-a no site do serviço e crie outra.

## Parte 4. Configurar o seu canal

### 9. Copiar e editar a configuração

Faça uma cópia de `config/example-channel.json` chamada `config/meu-canal.json` (qualquer nome sem espaços). Abra num editor de texto (Bloco de Notas ou VS Code) e mude:

| Campo | Significado |
|---|---|
| `project_id`, `project_name` | o mesmo nome do arquivo, e um nome de exibição |
| `language` | idioma da narração, por exemplo `en`, `pt`, `es`. O roteiro é escrito direto nele. |
| `duration_sec` | faixa de duração alvo em segundos, por exemplo `[45, 60]` |
| `images_per_video` | quantas imagens; cada uma custa dinheiro. 5 é o do exemplo. |
| `themes_file` | caminho da sua lista de temas (passo 11) |
| `voice.voice_id` | o ID da voz do passo 7. É o único campo que você **precisa** mudar. |
| `voice.model_id` | modelo da ElevenLabs, por exemplo `eleven_multilingual_v2` |
| `captions.mode` | `line` (2 a 3 palavras por vez) ou `word_by_word` |
| `captions.font` | nome da família da fonte; veja o passo 12 |
| `art_style`, `art_style_avoid` | como são as imagens, em inglês, e o que evitar |
| `loop` | `{"enabled": false}`, ou `opening_line` / `closing_line` fixas (veja `config/example-wordbyword.json`) |
| `youtube` | categoria, tags, fuso horário e `daily_slots` usados pelo estágio 07 |

Mantenha o arquivo em JSON válido: aspas retas, vírgulas entre itens, nenhuma depois do último.

### 10. Escrever as regras do canal

Copie `knowledge/example-channel/roteirista.md` para `knowledge/meu-canal/roteirista.md` (crie a pasta) e reescreva com a voz e as regras do seu canal. O estágio 02 lê esse arquivo. Se faltar, o estágio 02 avisa: `warning: knowledge/meu-canal/roteirista.md not found`.

### 11. Adicionar temas

Copie `themes/example-channel.json` para `themes/meu-canal.json`. Cada item tem `titulo`, `resumo` e `status` (deixe vazio). O estágio 01 escolhe o primeiro item cujo status não é `usado` e o marca como `usado` no arquivo.

### 12. Fontes e músicas (opcional)

Fontes e músicas não vêm no repositório. Coloque arquivos de fonte (`.ttf`/`.otf`, por exemplo as gratuitas de https://fonts.google.com) em `assets/fonts/`; o nome da família tem de bater com `captions.font`, senão é usada uma fonte do sistema. Faixas livres de direitos vão em `assets/meu-canal/music/`; sem elas o vídeo sai só com narração (ou passe `--no-music`). Confira a licença de cada faixa.

## Parte 5. Rodar

### 13. Veja o plano primeiro (grátis)

```
python engine/runner/run_pipeline.py meu-canal --dry-run
```

Mostra os sete comandos e `dry run only`. Nada é gasto.

### 14. Rodar tudo

```
python engine/runner/run_pipeline.py meu-canal
```

Os estágios 02, 03 e 04 gastam dinheiro. O runner mostra a pasta da rodada (`run/meu-canal/<data-hora>`) e, a cada estágio, `[01 pick_theme] running` e assim por diante. Se falhar, corrija a causa e rode o mesmo comando com `--run-dir <essa pasta>`: os estágios concluídos são pulados.

### 15. Ou rodar cada estágio à mão, e o que você deve ver

Troque `run/x` pela sua pasta. No Linux o `*` do argumento de imagens é expandido pelo shell; no PowerShell escreva `(Get-ChildItem run/x/images/img_*.png).FullName` no lugar.

| Estágio | Comando | Saída esperada | Arquivos |
|---|---|---|---|
| 01 | `python engine/stages/01_pick_theme/pick_theme.py meu-canal --out run/x/theme.json` | `theme.json escrito em run/x/theme.json` | `theme.json` |
| 02 | `python engine/stages/02_script/script_stage.py meu-canal --theme run/x/theme.json --out run/x/script.json` | `script.json escrito em ...` | `script.json` |
| 03 | `python engine/stages/03_voice/voice_stage.py meu-canal --script run/x/script.json --out-audio run/x/audio.mp3 --out-timestamps run/x/timestamps.json` | `audio.mp3 escrito em ... (N bytes)` e `timestamps escritos em ...` | `audio.mp3`, `timestamps.json` |
| 04 | `python engine/stages/04_images/image_stage.py meu-canal --script run/x/script.json --out-dir run/x/images` | `N imagens escritas em run/x/images` | `img_000.png` ... |
| 05 | `python engine/stages/05_assemble_ffmpeg/assemble_stage.py meu-canal --images run/x/images/img_*.png --audio run/x/audio.mp3 --script run/x/script.json --timestamps run/x/timestamps.json --out run/x/video_no_captions.mp4` | `video_no_captions.mp4 escrito em ...` | `video_no_captions.mp4` |
| 06 | `python engine/stages/06_captions/caption_stage.py meu-canal --timestamps run/x/timestamps.json --video run/x/video_no_captions.mp4 --out run/x/video_final.mp4` | `.ass escrito em ...` e depois `video_final.mp4 escrito em ...` | `video_final.mp4`, `video_final.ass` |
| 07 | `python engine/stages/07_publish_package/package_stage.py meu-canal --script run/x/script.json --video run/x/video_final.mp4 --out run/x/package.json` | `pacote escrito em ... — publishAt ...` | `package.json` |

Só o resultado final dos estágios 05, 06 e 07 e as mensagens do 01 foram verificados automaticamente; as saídas esperadas de 02, 03 e 04 foram lidas do código, não de uma execução real.

O estágio 01 altera o seu arquivo de temas (marca o tema como `usado`); `--dry-run` só olha.

### 16. Publicar

Abra `run/.../video_final.mp4` e confira. Envie você mesmo pelo YouTube Studio, usando o `package.json` como fonte do título, da descrição, das tags e do horário sugerido (`publishAt`). Marque o vídeo como conteúdo alterado ou sintético se a plataforma pedir, e siga a política de cada plataforma sobre conteúdo de IA.

## Parte 6. Problemas comuns

| Você vê | Por quê | Solução |
|---|---|---|
| `python` não é reconhecido / `command not found: python` | Python não instalado ou fora do PATH | Reinstale marcando "Add python.exe to PATH" (Windows); no Linux use `python3` fora do ambiente virtual |
| `running scripts is disabled on this system` | O PowerShell bloqueia o script de ativação | Use `.venv\Scripts\python.exe` e `.venv\Scripts\pip.exe` direto |
| `ModuleNotFoundError: No module named 'anthropic'` (ou `requests`) | Ambiente não ativo ou dependências não instaladas | Ative o `.venv` e rode `pip install -r requirements.txt` |
| `missing environment variable ANTHROPIC_API_KEY (needed by stage 02, script)` (igual para `ELEVENLABS_API_KEY`, `OPENAI_API_KEY`) | Variável não definida nesta janela do terminal | Parte 3, na mesma janela que roda o comando |
| `config/meu-canal.json not found (copy config/example-channel.json)` | Nome do canal errado ou arquivo ausente | Use o nome do arquivo sem `.json` |
| `config/meu-canal.json has no voice.voice_id (get it from your ElevenLabs voice library)` | `voice_id` vazio | Passo 7 |
| `no themes left for meu-canal — no row unused (all marked used).` | Todos os temas estão com `status` `usado` | Adicione temas ou apague os `status` |
| `FileNotFoundError` citando `ffmpeg` / `ffprobe` | ffmpeg fora do PATH | Passo 2, depois abra um terminal novo |
| Legenda com fonte errada | Arquivo da fonte ausente | Passo 12 |
| `imagem N: layer 2 esgotada e sem asset de fallback` | A API de imagens bloqueou o prompt 3 vezes | Suavize `art_style` ou o tema, ou ponha uma imagem genérica em `assets/meu-canal/` |
| HTTP 401 ou 403 | Chave errada, vencida ou sem permissão | Crie outra chave; confira créditos e permissões |
| HTTP 404 ou 400 sobre modelo | O nome do modelo não está disponível na sua conta | Defina `SHORTS_CLAUDE_MODEL` ou `SHORTS_IMAGE_MODEL` |
| HTTP 429 | Limite de uso ou de gasto atingido | Espere, ou aumente o limite que você definiu na Parte 2 |
| `Claude's answer was cut off at max_tokens; the script is incomplete, not using it.` | A resposta bateu no limite de tamanho | Rode o estágio 02 de novo; reduza `duration_sec` |
| `ZoneInfoNotFoundError` | Sem banco de fusos horários (Windows) | `pip install tzdata` |
| `aviso: closing_reveal não bateu com full_narration` | A frase final não está na narração palavra por palavra | Inofensivo; os efeitos de suspense que dependem dela são pulados. Rode o estágio 02 de novo se quiser |

Se algo mais falhar, abra uma issue em https://github.com/KevinMarcs/shorts-autopilot/issues com o estágio, o comando exato e o texto do erro **sem nenhuma chave**.
