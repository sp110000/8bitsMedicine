"""Descarga los modelos de voz (≈420 MB, una sola vez)."""
import sys, urllib.request
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent))
from studio.config import MODELS, MODEL_FILES

def main(only=None):
    if MODELS.is_symlink() and not MODELS.exists():
        MODELS.unlink()  # enlace roto (p. ej. de otra máquina)
    MODELS.mkdir(parents=True, exist_ok=True)
    for name, url in MODEL_FILES.items():
        if only and not name.startswith(only):
            continue
        dst = MODELS / name
        if dst.exists() and dst.stat().st_size > 0:
            print("✓", name); continue
        print("↓", name); tmp = dst.with_suffix(".part")
        urllib.request.urlretrieve(url, tmp); tmp.rename(dst)
    missing = [n for n in MODEL_FILES if not (MODELS / n).exists()]
    if missing:
        sys.exit(f"Faltan modelos: {missing}")
    print("Modelos listos en", MODELS)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
