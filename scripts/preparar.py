"""
Prepara os materiais para o Remotion.

Lê:   materiais/Roteiro, materiais/Video Arthur, materiais/Video Gato, materiais/Audio Gato
Gera: editor/public/timeline.json, arthur.mp4, cat.mp4, cat-0.wav, cat-1.wav, ...

Uso:  python scripts/preparar.py --idioma ro [--hook-no-video]
  --idioma         código do idioma das falas (hi, ro, pt, en...). Padrão: hi
  --hook-no-video  o vídeo do Arthur já traz o Persistent Hook gravado: o hook do
                   roteiro só é desenhado nas cenas do gato (que não o têm)
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
MAT = ROOT / "materiais"
PUB = ROOT / "editor" / "public"
FPS = 30
WHISPER_MODEL = "medium"
DEVANAGARI = {"hi", "mr", "ne", "sa"}


def die(msg):
    print(f"\nERRO: {msg}", file=sys.stderr)
    sys.exit(1)


def first_file(folder, exts):
    d = MAT / folder
    files = sorted(p for p in d.iterdir() if p.is_file() and p.suffix.lower() in exts) if d.exists() else []
    if not files:
        die(f"Nenhum arquivo {'/'.join(exts)} em materiais/{folder}")
    if len(files) > 1:
        # usa o mais recente
        files = sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)
        print(f"Aviso: mais de um arquivo em materiais/{folder}; usando o mais recente: {files[0].name}")
    return files[0]


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(r.stdout.strip())


# ---------------------------------------------------------------- roteiro
def parse_roteiro(path):
    lines, hook, cur = [], "", None
    for raw in path.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        m = re.match(r"^(Creator speech|AI speech)\s*:\s*(.*)$", raw, re.I)
        if m:
            speaker = "creator" if m.group(1).lower().startswith("creator") else "ai"
            text = re.sub(r"\s*\*\(.*?\)\*", "", m.group(2)).strip()  # tira a romanização
            cur = {"speaker": speaker, "text": text, "overlay": text}
            lines.append(cur)
            continue
        m = re.match(r"^Text overlay\s*:\s*(.*)$", raw, re.I)
        if m and cur:
            cur["overlay"] = m.group(1).strip()
            continue
        m = re.match(r"^Persistent Hook\s*:\s*(.*)$", raw, re.I)
        if m:
            hook = m.group(1).strip()
    if not lines:
        die("Não achei nenhuma fala no roteiro.")
    return lines, hook


def load_translations(lines):
    path = MAT / "Roteiro" / "traducao-en.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    missing = [l["overlay"] for l in lines if l["overlay"] not in data]
    if missing:
        print("\nFalta a tradução em inglês destas falas (crie/complete materiais/Roteiro/traducao-en.json):")
        for m in missing:
            print(f'  "{m}": "..."')
        sys.exit(2)
    return data


# ---------------------------------------------------------------- áudio
def load_audio_array(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32)


_model = None


def whisper_words(audio, lang, prompt, offset=0.0):
    """Palavras com tempo (em segundos, somados a offset)."""
    global _model
    if _model is None:
        from faster_whisper import WhisperModel

        _model = WhisperModel(WHISPER_MODEL, compute_type="int8")
    segs, _ = _model.transcribe(
        audio, language=lang, word_timestamps=True, initial_prompt=prompt,
        condition_on_previous_text=False, temperature=0,
    )
    return [
        {"t": w.word.strip(), "s": round(w.start + offset, 3), "e": round(w.end + offset, 3)}
        for s in segs for w in s.words
    ]


def silences(path, noise, min_sil=0.2):
    r = run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f"silencedetect=noise={noise}:d={min_sil}", "-f", "null", "-"])
    total = duration(path)
    out, start = [], None
    for line in r.stderr.splitlines():
        m = re.search(r"silence_start: (-?[\d.]+)", line)
        if m:
            start = max(0.0, float(m.group(1)))
        m = re.search(r"silence_end: ([\d.]+)", line)
        if m and start is not None:
            out.append((start, float(m.group(1))))
            start = None
    if start is not None:
        out.append((start, total))
    return out


def voiced(path, noise, min_sil=0.2, min_len=0.15):
    """Trechos com voz (complemento dos silêncios)."""
    total = duration(path)
    segs, pos = [], 0.0
    for s, e in silences(path, noise, min_sil):
        if s > pos:
            segs.append((pos, s))
        pos = e
    if pos < total:
        segs.append((pos, total))
    return [(s, e) for s, e in segs if e - s >= min_len]


def measure_lufs(path):
    r = run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    m = re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"', r.stderr)
    return float(m.group(1)) if m else -16.0


# ---------------------------------------------------------------- gato dentro do vídeo do Arthur
def arthur_chunks(path):
    """Separa o vídeo do Arthur dos trechos em que a imagem do gato/celular aparece
    (muito azul). Devolve [(inicio, fim), ...] só com os trechos do Arthur."""
    W, H = 24, 42
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True,
    ).stdout
    a = np.frombuffer(raw, dtype=np.uint8).reshape(-1, H, W, 3).astype(float)
    blue = ((a[..., 2] > a[..., 0] + 40) & (a[..., 2] > a[..., 1] + 20)).mean(axis=(1, 2))
    is_cat = blue > 0.10
    total = len(is_cat) / FPS
    chunks, start = [], None
    for i, c in enumerate(is_cat):
        if not c and start is None:
            start = i
        if c and start is not None:
            chunks.append([start / FPS, i / FPS])
            start = None
    if start is not None:
        chunks.append([start / FPS, total])
    # margem de 2 quadros onde o corte encosta no gato (evita quadro do gato)
    m = 2 / FPS
    for i, c in enumerate(chunks):
        if c[0] > 0:
            c[0] += m
        if c[1] < total - 0.05:
            c[1] -= m
    return [(round(s, 3), round(e, 3)) for s, e in chunks if e - s >= 0.3], int(is_cat.sum()), total


# ---------------------------------------------------------------- alinhamento das palavras
def phrases(text):
    return [p for p in re.split(r"(?<=[,.;!?…])\s+", text.strip()) if p]


def spread(tokens, s, e):
    """Distribui palavras no intervalo [s, e] proporcional ao tamanho."""
    chars = sum(len(t) for t in tokens) or 1
    pos, out = s, []
    for t in tokens:
        d = (e - s) * len(t) / chars
        out.append({"t": t, "s": round(pos, 3), "e": round(pos + d, 3)})
        pos += d
    return out


def align_block(block_lines, words, bursts):
    """Dá tempo a cada palavra do roteiro (todas as falas de um bloco do Arthur)."""
    tokens = [t for l in block_lines for t in l["overlay"].split()]
    if len(words) == len(tokens):
        timed = [{"t": tok, "s": w["s"], "e": w["e"]} for tok, w in zip(tokens, words)]
    else:
        ph = [p for l in block_lines for p in phrases(l["overlay"])]
        print(f"  Aviso: reconhecimento achou {len(words)} palavras, roteiro tem {len(tokens)}.", end=" ")
        if len(bursts) == len(ph):
            print(f"Usando as {len(ph)} frases e as pausas da fala.")
            timed = []
            for p, (bs, be) in zip(ph, bursts):
                timed += spread(p.split(), bs, be)
        else:
            print("Distribuindo pelo tempo de voz.")
            vs, ve = bursts[0][0], bursts[-1][1]
            total_voice = sum(e - s for s, e in bursts)
            pos, timed = 0.0, []
            chars = sum(len(t) for t in tokens)
            for t in tokens:
                d = total_voice * len(t) / chars
                # mapeia posição de "tempo de voz" para tempo real
                def real(x):
                    acc = 0.0
                    for s, e in bursts:
                        if x <= acc + (e - s):
                            return s + (x - acc)
                        acc += e - s
                    return bursts[-1][1]
                timed.append({"t": t, "s": round(real(pos), 3), "e": round(real(pos + d), 3)})
                pos += d
    # devolve por fala
    out, i = [], 0
    for l in block_lines:
        n = len(l["overlay"].split())
        out.append(timed[i : i + n])
        i += n
    return out


def group_segments(segs, counts, targets):
    """Junta falas vizinhas do áudio do gato até sobrar uma por linha do roteiro,
    escolhendo a junção que deixa a contagem de palavras mais perto do roteiro."""
    M, N = len(segs), len(targets)
    if M < N:
        return None
    INF = 10**9
    pre = [0]
    for c in counts:
        pre.append(pre[-1] + c)
    dp = [[INF] * (M + 1) for _ in range(N + 1)]
    back = [[0] * (M + 1) for _ in range(N + 1)]
    dp[0][0] = 0
    for j in range(1, N + 1):
        for i in range(j, M + 1):
            for k in range(j - 1, i):
                cost = dp[j - 1][k] + abs((pre[i] - pre[k]) - targets[j - 1])
                if cost < dp[j][i]:
                    dp[j][i], back[j][i] = cost, k
    groups, i = [], M
    for j in range(N, 0, -1):
        k = back[j][i]
        groups.append((segs[k][0], segs[i - 1][1]))
        i = k
    return groups[::-1]


# ---------------------------------------------------------------- principal
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--idioma", default="hi")
    ap.add_argument("--hook-no-video", action="store_true")
    args = ap.parse_args()
    lang = args.idioma

    roteiro = first_file("Roteiro", {".txt", ".md"})
    arthur = first_file("Video Arthur", {".mp4", ".mov", ".m4v"})
    gato_v = first_file("Video Gato", {".mp4", ".mov", ".m4v"})
    gato_a = first_file("Audio Gato", {".mp3", ".wav", ".m4a", ".aac"})

    lines, hook = parse_roteiro(roteiro)
    en = load_translations(lines)
    print(f"Roteiro: {len(lines)} falas, hook = {hook!r}, idioma = {lang}")
    creator = [l for l in lines if l["speaker"] == "creator"]
    ai = [l for l in lines if l["speaker"] == "ai"]

    # ---- Arthur: tira os trechos do gato
    chunks, cat_frames, arthur_dur = arthur_chunks(arthur)
    print(f"Vídeo do Arthur: {cat_frames} quadros do gato removidos; trechos mantidos: "
          + ", ".join(f"{s:.2f}-{e:.2f}s" for s, e in chunks))

    # ---- Arthur: palavras de cada trecho com voz
    voice = voiced(arthur, "-32dB")
    arthur_audio = load_audio_array(arthur)
    prompt = " ".join(l["overlay"] for l in creator)
    speaking, silent = [], []  # trechos com fala / sem fala
    for (cs, ce) in chunks:
        bursts = [(max(s, cs), min(e, ce)) for s, e in voice if e > cs and s < ce and min(e, ce) - max(s, cs) >= 0.15]
        if sum(e - s for s, e in bursts) < 0.4:
            silent.append((cs, ce))
            continue
        a0, a1 = max(0.0, bursts[0][0] - 0.3), min(arthur_dur, bursts[-1][1] + 0.3)
        words = whisper_words(arthur_audio[int(a0 * 16000): int(a1 * 16000)], lang, prompt, a0)
        speaking.append({"chunk": (cs, ce), "bursts": bursts, "words": words})

    # blocos do roteiro: falas seguidas do Arthur ficam juntas
    blocks = []
    for l in lines:
        if l["speaker"] == "creator" and blocks and blocks[-1]["type"] == "arthur":
            blocks[-1]["lines"].append(l)
        elif l["speaker"] == "creator":
            blocks.append({"type": "arthur", "lines": [l]})
        else:
            blocks.append({"type": "cat", "line": l})
    arthur_blocks = [b for b in blocks if b["type"] == "arthur"]
    if len(arthur_blocks) != len(speaking):
        die(f"O roteiro tem {len(arthur_blocks)} blocos de fala do Arthur, mas achei {len(speaking)} trechos com fala "
            f"no vídeo dele (sem o gato). Confira o roteiro e o vídeo.")
    for b, sp in zip(arthur_blocks, speaking):
        print(f"Trecho {sp['chunk'][0]:.2f}-{sp['chunk'][1]:.2f}s:")
        timed = align_block(b["lines"], sp["words"], sp["bursts"])
        for l, tw in zip(b["lines"], timed):
            l["words"] = tw
        b["chunk"] = sp["chunk"]

    # ---- gato: acha as falas por silêncio + palavras
    segs = voiced(gato_a, "-42dB", min_len=0.1)
    cat_audio = load_audio_array(gato_a)
    cat_words = whisper_words(cat_audio, lang, " ".join(l["overlay"] for l in ai))
    counts = []
    for s, e in segs:
        counts.append(sum(1 for w in cat_words if s - 0.15 <= (w["s"] + w["e"]) / 2 <= e + 0.15))
    groups = group_segments(segs, counts, [len(l["overlay"].split()) for l in ai])
    print(f"Áudio do gato: {len(segs)} trechos de som, {len(ai)} falas no roteiro.")
    if groups is None:
        die("O áudio do gato tem menos falas do que o roteiro pede. Confira o áudio.")
    for (s, e), l in zip(groups, ai):
        print(f"  {s:6.2f}-{e:6.2f}s  {l['overlay']}")

    # ---- normaliza o áudio do gato para o volume do Arthur (o do Arthur não é alterado)
    target = measure_lufs(arthur)
    print(f"Volume do Arthur: {target:.1f} LUFS -> igualando o gato.")
    PUB.mkdir(parents=True, exist_ok=True)
    for old in PUB.glob("cat-*.wav"):
        old.unlink()
    norm = PUB / "_cat_norm.wav"
    r = run(["ffmpeg", "-y", "-v", "error", "-i", str(gato_a), "-af", f"loudnorm=I={target}:TP=-1.5:LRA=11", "-ar", "48000", str(norm)])
    if r.returncode != 0:
        die(r.stderr)

    total_a = duration(gato_a)
    cat_dur = duration(gato_v)
    scenes, ai_i, cat_pos = [], 0, 0.0

    # abertura: trecho do Arthur sem fala que vem antes de tudo (ele só reagindo)
    if silent and silent[0][0] < 0.1:
        s, e = silent[0]
        scenes.append({"type": "arthur", "from": round(s, 3), "to": round(min(e, 2.0), 3), "lines": []})

    for b_i, b in enumerate(blocks):
        if b["type"] == "cat":
            s, e = groups[ai_i]
            cs, ce = max(0.0, s - 0.12), min(total_a, e + 0.15)
            clip = f"cat-{ai_i}.wav"
            # -ss/-to ANTES do -i: os tempos do afade passam a valer a partir do início do corte
            r = run([
                "ffmpeg", "-y", "-v", "error", "-ss", f"{cs:.3f}", "-to", f"{ce:.3f}", "-i", str(norm),
                "-af", f"afade=t=in:d=0.02,afade=t=out:st={max(0.0, ce - cs - 0.03):.3f}:d=0.03", str(PUB / clip),
            ])
            if r.returncode != 0:
                die(r.stderr)
            d = ce - cs
            scenes.append({
                "type": "cat", "clip": clip, "dur": round(d, 3), "catOffset": round(cat_pos % cat_dur, 3),
                "text": b["line"]["overlay"], "en": en[b["line"]["overlay"]],
            })
            cat_pos += d
            ai_i += 1
        else:
            ls, (cs_, ce_) = b["lines"], b["chunk"]
            first, last = ls[0]["words"][0]["s"], ls[-1]["words"][-1]["e"]
            start, end = max(cs_, first - 0.4), min(ce_, last + 0.4)
            out_lines = []
            for j, l in enumerate(ls):
                ws = l["words"]
                out_lines.append({
                    "words": ws, "en": en[l["overlay"]],
                    "start": round(start if j == 0 else ws[0]["s"] - 0.05, 3),
                    "end": round(end if j == len(ls) - 1 else ls[j + 1]["words"][0]["s"], 3),
                })
            scenes.append({"type": "arthur", "from": round(start, 3), "to": round(end, 3), "lines": out_lines})

    norm.unlink(missing_ok=True)
    shutil.copyfile(arthur, PUB / "arthur.mp4")
    shutil.copyfile(gato_v, PUB / "cat.mp4")
    timeline = {
        "fps": FPS, "width": 1080, "height": 1920, "hook": hook,
        "hookScope": "cat" if args.hook_no_video else "all",
        "font": "devanagari" if lang in DEVANAGARI else "latin",
        "catVideoDuration": round(cat_dur, 3), "scenes": scenes,
    }
    (PUB / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    total = sum((s["to"] - s["from"]) if s["type"] == "arthur" else s["dur"] for s in scenes)
    print(f"\nPronto: editor/public/timeline.json ({len(scenes)} cenas, {total:.1f}s)")


if __name__ == "__main__":
    main()
