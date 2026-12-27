"""Fit the film to the recorded narration. Run in the skill's shell setup: python -B narrate.py
Reads assets/narracao/original.wav. Writes the voice with new pauses and the mix with music in assets/, and tempo.json: the film time of every frame of the video."""
import json, os, subprocess, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator

v = Path(os.environ["VIDEO_DIR"]); a = v / "assets/narracao"; SR = 48000
# Pause before, start and end in the recording, then what is said when: (time in the recording, film time of the picture that belongs to it).
# After the end, "+" anchors count from the end of the piece. Film times are those of the film without narration.
# The recording starts with a stray "Esse é o discurso", which is left out.
PIECES = [
    (1.00, 1.52, 11.20, [(6.80, 4.5)], [(0.05, 8.6)]),                                    # Nos últimos anos ... documentar construções
    (0.63, 11.50, 17.55, [(12.40, 9.9), (14.58, 12.4)], [(0.05, 14.6)]),                   # Nelas, cada ponto é uma medida
    (0.42, 17.66, 25.70, [(17.75, 15.1), (23.10, 19.9)], [(0.13, 23.7)]),                 # É aí que surge o impasse ... a nuvem não cabe
    (0.55, 25.86, 31.07, [(26.20, 24.7), (27.00, 25.8), (28.30, 27.6)], [(0.38, 30.8)]),  # e a saída costuma ser reduzi-la
    (0.98, 31.70, 36.30, [(31.80, 31.45), (34.10, 33.0)], [(0.28, 35.7)]),                # O Nebula parte da ideia oposta
    (0.73, 36.68, 44.15, [(37.20, 36.4), (39.10, 38.4), (41.50, 41.3)], [(0.08, 44.6)]),  # Todos os pontos ficam no disco, em uma octree
    (0.55, 44.42, 49.82, [(45.00, 45.8), (46.30, 47.0), (47.40, 48.4)], [(0.18, 51.2)]),  # Assim, ele carrega só os blocos
    (0.60, 50.00, 55.75, [(50.60, 52.2), (53.40, 54.6)], [(0.10, 56.9)]),                 # E, escrito em Rust
    (0.61, 56.10, 63.82, [(56.40, 57.7), (59.14, 61.0), (60.60, 62.0), (62.80, 63.5)], [(0.08, 64.6)]),  # Com a nuvem inteira à mão ... marca os pares
    (0.25, 63.85, 65.60, [(64.10, 65.3)], [(1.45, 68.5)]),                                # e o ajuste fino é automático
    (1.98, 65.92, 68.22, [(66.00, 69.2), (67.00, 70.7)], [(1.00, 72.7)]),                 # Corta o edifício e mede por dentro
    (1.31, 68.30, 71.05, [(68.60, 73.4), (69.10, 74.1), (70.30, 75.5)], [(0.78, 76.8)]),  # Separa a construção
    (1.23, 71.33, 73.60, [(71.45, 77.4), (72.80, 78.8)], [(1.50, 81.2)]),                 # Compara duas datas
    (1.80, 73.88, 75.95, [(74.10, 81.8), (75.00, 83.0)], [(1.25, 85.2)]),                 # Extrai a ortofoto
    (1.90, 76.15, 78.90, [(76.25, 85.9), (77.60, 87.2)], []),                             # E, na hora de apresentar
    (0.39, 79.24, 80.45, [(79.40, 88.7)], []),                                            # Com sol e sombra
    (0.45, 80.55, 81.62, [(80.62, 90.5)], []),                                            # em raio X
    (0.44, 81.64, 82.85, [(81.75, 91.9)], [(0.55, 93.5)]),                                # como ilustração
    (1.16, 82.95, 84.32, [(83.30, 94.8)], [(2.31, 97.8), (7.21, 103.4)]),                 # ou em um voo de câmera; then the flight, with music only
    (7.94, 84.58, 86.70, [(84.70, 104.25)], [(2.36, 108.7)]),                             # Isso é só uma parte
    (3.75, 86.90, 90.66, [(87.10, 110.4), (89.36, 112.7)], [(0.89, 115.0), (1.09, 115.2), (4.09, 118.2)]),  # O projeto é livre
    (5.43, 91.08, 94.68, [(91.20, 119.95)], []),                                          # Baixe, teste e conte o que falhou
    (0.46, 95.05, 96.00, [(95.20, 123.0)], [(2.60, 127.6), (3.50, 128.5), (11.60, 136.6)]),  # O link está na bio; then the logos
]
def ff(*args): return subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", *map(str, args)], check=True, capture_output=True, text=True, encoding="utf-8").stderr
def read(p, ch): return np.frombuffer(subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(p), "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"], check=True, capture_output=True).stdout, "<f4").reshape(-1, ch)
def write(p, x): subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ac", str(x.shape[1]), "-ar", str(SR), "-i", "-", "-c:a", "pcm_s24le", str(p)], input=x.astype("<f4").tobytes(), check=True)
def lufs(p): return float(ff("-i", p, "-af", "ebur128", "-f", "null", "-").rsplit("I:", 1)[1].split("LUFS")[0])

at, anchors, spoken = 0.0, [(0.0, 0.0)], []
for gap, s, e, words, after in PIECES:
    start = at + gap; at = start + e - s
    spoken.append((start, at))
    anchors += [(start + w - s, f) for w, f in words] + [(at + d, f) for d, f in after]
x, y = np.array(anchors).T
assert (np.diff(x) > 0).all() and (np.diff(y) > 0).all(), anchors
n = round(x[-1] * 30); T = n / 30
film = PchipInterpolator(x, y)(np.minimum(np.arange(n) / 30, x[-1]))
(v / "nebula-three-atelier/tempo.json").write_text(json.dumps([round(float(f), 4) for f in film]) + "\n", encoding="utf-8")
for (x0, y0), (x1, y1) in zip(anchors, anchors[1:]):
    r = (y1 - y0) / (x1 - x0); print(f"{x0:7.2f} {y0:7.2f}  x{r:.2f}{'  <--' if not 0.7 <= r <= 1.4 else ''}")

# the voice, in pieces with short fades
raw, voice = read(a / "original.wav", 1)[:, 0], np.zeros(round(T * SR))
for (start, _), (_, s, e, *_) in zip(spoken, PIECES):
    p = raw[round(s * SR):round(e * SR)].copy(); k = np.linspace(0, 1, SR // 66); p[:len(k)] *= k; p[-len(k):] *= k[::-1]
    i = round(start * SR); voice[i:i + len(p)] += p
write(a / "voz.wav", voice[:, None])

# the music, with its accents on the new scene times, lower while somebody speaks
sys.path.insert(0, str(v)); from render import scenes
marks = [t for _, t in scenes(film)] + [T]
subprocess.run([sys.executable, "-B", str(v / "../../docs/design/video/music.py"), str(a / "musica.wav"), *(f"{q - p:.4f}" for p, q in zip(marks, marks[1:]))], check=True)
music = np.pad(read(a / "musica.wav", 2), ((0, SR), (0, 0)))[:len(voice)] * 10 ** ((-20 - lufs(a / "musica.wav")) / 20)
t = np.arange(len(voice)) / SR; low = np.zeros(len(t))
for s, e in spoken: low = np.maximum(low, np.clip(np.minimum((t - s + 0.45) / 0.4, (e + 1.1 - t) / 0.9), 0, 1))  # down before the first word, up slowly after the last
music = music * 10 ** (-9 * low * low * (3 - 2 * low) / 20)[:, None]
mix = music + voice[:, None] * 10 ** ((-16 - lufs(a / "voz.wav")) / 20)
write(a / "soma.wav", mix)
ff("-i", a / "soma.wav", "-af", f"volume={-15 - lufs(a / 'soma.wav'):.2f}dB,aresample=192000,alimiter=limit=0.8:level=false:attack=2:release=60,aresample={SR}", "-c:a", "pcm_s16le", v / "assets/narrado.wav")
print(f"{T:.2f} s, {n} frames; mix", *[l.strip() for l in ff("-i", v / "assets/narrado.wav", "-af", "ebur128=peak=true", "-f", "null", "-").splitlines()[-14:] if "I:" in l or "Peak:" in l])
print(json.dumps([[round(s, 2), round(e, 2)] for s, e in spoken]))
