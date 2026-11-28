# Erros para evitar

Antes de começar um vídeo, leia esta lista. Quando algo der errado, anote aqui com a data.

- 2026-11-27: o `faster-whisper` falha ao abrir arquivos direto (`metadata_errors`). O `preparar.py` já converte o áudio com ffmpeg antes. Não passe o caminho do arquivo direto para o Whisper.
- 2026-11-27: o modelo `small` do Whisper erra a fala do Arthur em hindi. Use `medium` com o roteiro como `initial_prompt`.
- 2026-11-27: `silencedetect` com limiar baixo não acha as pausas do Arthur. Não use para cortar o vídeo dele; use os tempos das palavras.
- 2026-11-27: só a 1ª fala do gato saía com áudio. O `-ss/-to` estava depois do `-i` e o `afade` usava o tempo do arquivo inteiro, então virava silêncio. Agora `-ss/-to` vêm antes do `-i`. Sempre confira o volume de cada trecho (`volumedetect`) depois de cortar.
- 2026-11-28: a pausa entre falas do gato não serve de regra fixa (0,37 s entre "Hi, hi, hi" e a frase seguinte, 0,39 s dentro de uma frase longa). O `preparar.py` agora separa por silêncio e junta os trechos pela contagem de palavras do roteiro.
- 2026-11-28: o Whisper alucina texto ("Vă mulțumesc...") em trechos sem fala e lê uma só vez frases repetidas ("unt zburător... unt zburător"). Só transcrevo os trechos com voz do Arthur e, quando a contagem não bate, uso as pausas da fala para distribuir as palavras.
