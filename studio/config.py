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
# Huella de cada peso: la descarga se rechaza si no coincide (verificadas al sintetizar el 2026-12-24).
MODEL_SHA256 = {
    "es_ES-davefx-medium.onnx": "d2c9224e122321aac3c33343957fff4d0f465226cb74c66b0f520ca3f8c0dd07",
    "es_ES-davefx-medium.onnx.json": "7d82d069eccca0f87963bd23c33166fe1ef6d24a6b231543931bfe692397f256",
    "es_ES-sharvard-medium.onnx": "234dc4cf0fdb53ccb76b9b2c4d7ef1330364762674c1b78c1b62d8608c528a54",
    "es_ES-sharvard-medium.onnx.json": "c3d92a576c2fb5ac5120c9feeb6dd09e6577a564e20c75b91981ee1ceb441a90",
    "es_MX-ald-medium.onnx": "6ca4b9bc22b3fa19792c212822186fa0f34cb73c1bdced6be83e4038aa946e10",
    "es_MX-ald-medium.onnx.json": "94bd0137c7736b2b13ec5c04943e4a0a121b2793ad4bf20c64d625365839edc9",
    "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}

VIDEO_W, VIDEO_H, FPS = 1080, 1920, 30
DEFAULT_DURATION = 60.0
SAMPLE_RATE = 24000
