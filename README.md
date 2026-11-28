# Skilll-Edit-Arthur

Skill do Claude Code que monta o Reels do Arthur (9:16, em hindi): intercala o vídeo dele com o gato animado, coloca o áudio do gato, legenda em hindi com destaque azul palavra por palavra, tradução em inglês embaixo e o Persistent Hook fixo no topo.

## Instalação (uma vez só, no Windows)

Abra o PowerShell e rode cada linha:

```powershell
winget install Gyan.FFmpeg
winget install OpenJS.NodeJS.LTS
winget install Python.Python.3.12
npm install -g @anthropic-ai/claude-code
```

Feche e abra o PowerShell, depois baixe o projeto e instale as dependências:

```powershell
git clone https://github.com/MelloNickolas/Skilll-Edit-Arthur.git
cd Skilll-Edit-Arthur
pip install -r scripts/requirements.txt
cd editor
npm install
cd ..
```

Na primeira execução o Whisper baixa um modelo (~1,5 GB) e o Remotion baixa um Chrome. Isso só acontece uma vez.

## Como usar em cada vídeo

1. Coloque os arquivos em `materiais/`:
   - `Video Arthur/` — o vídeo dele falando (áudio pronto)
   - `Video Gato/` — a animação do gato (só a imagem é usada)
   - `Audio Gato/` — o áudio com todas as falas do gato
   - `Roteiro/` — `Roteiro.txt` com `Creator speech`, `AI speech`, `Text overlay` e `Persistent Hook`
2. Abra o Claude Code na pasta do projeto (`claude`) e peça: `/skill-editar-video-arthur`.
3. O Claude gera a tradução em inglês (você revisa), prepara os cortes, mostra a prévia e, depois da sua aprovação, renderiza.
4. O vídeo final fica em `saida/video-final.mp4`.

### Sem o Claude (manual)

```powershell
python scripts/preparar.py
cd editor
npm run studio
npm run render
```

## Estrutura

| Pasta | Para que serve |
|---|---|
| `materiais/` | Os arquivos de cada vídeo (não vão para o Git) |
| `scripts/preparar.py` | Acha os tempos, corta o áudio do gato e gera o `timeline.json` |
| `editor/` | Projeto Remotion (visual da legenda, hook e cortes em `src/Video.tsx`) |
| `saida/` | MP4 final (não vai para o Git) |
| `.claude/skills/` | A skill `skill-editar-video-arthur` |
| `ERROS.md` | Erros já cometidos, para não repetir |
