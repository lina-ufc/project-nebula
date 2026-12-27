"""Render the film with the make-video tools. Run in the skill's shell setup, after narrate.py: python -B render.py [output name]"""
import json, os, subprocess, sys
from pathlib import Path
import numpy as np

v = Path(os.environ["VIDEO_DIR"])
FILM = [("documentar", 0), ("ponto", 9), ("memoria", 15), ("reduzir", 24), ("ideia", 31), ("octree", 36), ("camera", 45), ("rust", 52), ("registro", 58), ("corte", 69),
        ("classes", 73.2), ("comparacao", 77.2), ("ortofoto", 81.6), ("render", 85.6), ("voo", 94.6), ("funcoes", 104.2), ("versoes", 109.9), ("simbolo", 115.2), ("logos", 128.5)]
def scenes(film):
    """Start of each scene in the video. film: film time of every frame."""
    return [(name, int(np.searchsorted(film, t)) / 30) for name, t in FILM]

if __name__ == "__main__":
    from tools.video.video_compose import VideoCompose
    name = sys.argv[1] if len(sys.argv) > 1 else "final"
    film = json.loads((v / "nebula-three-atelier/tempo.json").read_text(encoding="utf-8"))
    marks = scenes(film)
    ends = [t for _, t in marks[1:]] + [len(film) / 30]
    os.environ["VIDEO_STUDIO_GPU"] = "1"  # three.js draws the points on the graphics card
    audio = str(v / "assets/narrado.wav")
    ed = {
        "version": "1.0", "render_runtime": "remotion", "composition_mode": "atelier",
        "cuts": [{"id": n, "source": "atelier", "in_seconds": a, "out_seconds": b} for (n, a), b in zip(marks, ends)],
        "bespoke": {"entry": str(v / "nebula-three-atelier/index.tsx"), "composition_id": "Film", "public_dir": str(v / "public"),
                    "art_direction": "LInA colours and type; one cloud of points, colour arrives with Nebula", "crf": 18, "concurrency": 8},
        "audio": {"music": {"src": audio}},
    }
    (v / "render_props.json").write_text(json.dumps(ed, ensure_ascii=False, indent=1), encoding="utf-8")
    r = VideoCompose().execute({"operation": "render", "edit_decisions": ed, "audio_path": audio, "output_path": str(v / f"output/{name}.mp4")})
    print(r.success, r.error)
    if not r.success:
        sys.exit(1)
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(v / f"output/{name}.mp4"), "-vf", "scale=720:-2", "-crf", "21", "-c:a", "copy", str(v / f"output/{name}-phone.mp4")], check=True)
