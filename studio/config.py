import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Identidad (V11). El nombre técnico del paquete Python sigue siendo `studio`.
STUDIO_NAME = "BySP Studios"          # identidad institucional
DIGITAL_ID = "BySPStudios"            # identidad digital (repositorio, carpeta de Drive, cuentas)
TECH_ID = "bysp-studios"              # identificador técnico (servidor MCP, paquetes, etiquetas)
LEGACY_NAMES = ("8bitsMedicine", "8BitsMedicine", "8bitsmedicine", "8BM", "8bitsMedicine Studio")


def env(name, default=None):
    """Variable de entorno con prefijo BYSP_ y, por compatibilidad, el histórico BITS_ (BYSP_ tiene prioridad)."""
    v = os.environ.get("BYSP_" + name)
    if v is None:
        v = os.environ.get("BITS_" + name)
    return default if v is None else v


MODELS = Path(env("MODELS", ROOT / "models"))
OUTPUT = Path(env("OUTPUT", ROOT / "output"))

# Modelos abiertos con licencia apta para uso comercial.
MODEL_FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
    "es_MX-ald-medium.onnx": "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/ald/medium/es_MX-ald-medium.onnx",
    "es_MX-ald-medium.onnx.json": "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/ald/medium/es_MX-ald-medium.onnx.json",
    "es_ES-davefx-medium.onnx": "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx",
    "es_ES-davefx-medium.onnx.json": "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx.json",
    "es_ES-sharvard-medium.onnx": "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx",
    "es_ES-sharvard-medium.onnx.json": "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx.json",
}

VIDEO_W, VIDEO_H, FPS = 1080, 1920, 30
DEFAULT_DURATION = 60.0
SAMPLE_RATE = 24000
