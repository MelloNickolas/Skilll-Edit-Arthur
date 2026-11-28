---
name: skill-editar-video-arthur
description: Monta o Reels final do Arthur (9:16, hindi) a partir da pasta materiais, seguindo o roteiro. Intercala o vídeo do Arthur com o gato animado, coloca o áudio do gato, legenda em hindi com destaque azul palavra por palavra e tradução em inglês embaixo, e o Persistent Hook fixo no topo. Use sempre que o Arthur chamar /skill-editar-video-arthur, pedir para montar, editar, legendar ou renderizar o vídeo, ou disser que colocou os materiais.
---

# Editar vídeo do Arthur

Entrega um MP4 1080x1920, 30 fps em `saida/video-final.mp4`. Tudo roda no PC do Arthur com `ffmpeg`, `python` e `node` (instalação no README).

## Materiais (pasta `materiais/`)
| Pasta | O que tem | O que fazer |
|---|---|---|
| `Roteiro/` | `Roteiro.txt` com `Creator speech`, `AI speech`, `Text overlay` e `Persistent Hook` | Manda em tudo: ordem das cenas, texto da legenda e do hook |
| `Video Arthur/` | Um vídeo só, com todas as falas dele e o áudio pronto | **Não mexer no áudio nem na imagem.** Só cortar nos pontos em que o gato entra |
| `Video Gato/` | Animação do gato | Usar só a imagem (sem o áudio). Continua de onde parou a cada fala, em loop |
| `Audio Gato/` | Um áudio único com todas as falas do gato | Cortar uma fala por `AI speech` e igualar o volume ao do Arthur |

## Regras do estilo (referência do Arthur)
- Cortes secos, sem transição. `Creator speech` = vídeo do Arthur. `AI speech` = gato em tela cheia com o áudio da fala.
- **Text overlay (legenda):** no idioma do vídeo, em branco e negrito (Noto Sans Devanagari para hindi; Poppins para idiomas em alfabeto latino, como o romeno). Nas falas do Arthur, a palavra falada ganha caixa azul (`#1E6BFF`), acompanhando a fala palavra por palavra. Nas falas do gato, o texto aparece inteiro, sem destaque.
- **Tradução em inglês:** SEMPRE embaixo da legenda, estática, texto simples, mesmo que a fala seja em inglês. Não acompanha palavra por palavra.
- **Persistent Hook:** faixa cinza semitransparente no topo, texto branco, sem emoji, no vídeo inteiro.
- Formato 9:16 estilo Reels (1080x1920).
- Se aparecer a imagem do gato dentro do vídeo do Arthur, tirar sempre e deixar só a imagem dele.
- Não alterar o áudio do Arthur. O áudio do gato é normalizado para o mesmo volume do dele.

## Fluxo
1. **Conferir os materiais.** Veja se cada pasta tem seu arquivo e leia o roteiro. Avise o que faltar.
   - **Gato dentro do vídeo do Arthur:** às vezes o vídeo dele já traz a imagem do gato (ou do celular com o gato) em alguns trechos. Confira com uma folha de quadros (`ffmpeg -vf "fps=2,scale=200:-1,tile=10x4"`). Esses trechos **sempre saem**: o vídeo final usa só a imagem do Arthur nas falas dele, e o gato entra apenas com o vídeo e o áudio de `Video Gato/` e `Audio Gato/`. Corte os trechos do gato (imagem e som) do arquivo do Arthur antes do passo 3 (por exemplo, salvando o resultado como novo arquivo em `Video Arthur/`) e avise o Arthur do que tirou.
2. **Tradução.** Crie ou complete `materiais/Roteiro/traducao-en.json` (chave = texto do `Text overlay`, valor = inglês). Mostre ao Arthur para revisar antes de seguir. Para palavra isolada, use a forma "Chacha (uncle)".
3. **Preparar.** Rode `python scripts/preparar.py --idioma <codigo>` (hi, ro, pt, en...; padrão hi). Se o vídeo do Arthur já traz o Persistent Hook gravado, acrescente `--hook-no-video`: o hook do roteiro então só é desenhado nas cenas do gato, que não o têm (ponha a linha `Persistent Hook:` no roteiro com o mesmo texto). Ele tira sozinho os trechos do gato do vídeo do Arthur (detecta o azul do celular/gato), transcreve o Arthur palavra por palavra (Whisper, com o roteiro como dica), acha as falas do gato por silêncio e contagem de palavras, corta o áudio do gato, iguala o volume e gera `editor/public/timeline.json`. Um trecho do Arthur sem fala no começo (ele só reagindo) é mantido como abertura.
   - Se o script disser que o número de falas do gato não bate com o roteiro, mostre os tempos que ele listou e ajuste antes de seguir.
   - Se avisar que a contagem de palavras difere, o tempo foi distribuído por proporção: confira a legenda no passo 4.
4. **Prévia.** `cd editor` e `npm run studio`. Confira cortes, legenda e hook com o Arthur. Ajustes de estilo ficam em `editor/src/Video.tsx`.
5. **Render.** `cd editor` e `npm run render`. Só renderize depois de o Arthur aprovar a prévia. Confira o MP4 (resolução, duração, áudio).

## Ao terminar
Diga o caminho do MP4, a duração e qualquer ajuste feito. Se algo der errado, anote em `ERROS.md` (na raiz) para não repetir.
