# Recuperación verificable del entorno de voz (sin subir pesos)
Los pesos no se guardan en GitHub ni en Drive. Se descargan de su repositorio oficial y se verifican con SHA-256.

## 1. Entornos aislados (no tocan Studio)
```bash
python3 -m venv ~/venv_voz && . ~/venv_voz/bin/activate
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu   # en GPU: el índice CUDA correspondiente
pip install qwen-tts==0.1.1          # arrastra transformers==4.57.3
deactivate
python3 -m venv ~/venv_cb && . ~/venv_cb/bin/activate
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install librosa==0.11.0 s3tokenizer transformers==4.46.3 diffusers==0.29.0 resemble-perth conformer==0.3.2 safetensors omegaconf pyloudnorm soundfile faster-whisper pyworld
apt-get install -y sox
```
## 2. Pesos, en revisiones fijadas
```python
from huggingface_hub import snapshot_download
snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-Base",        revision="fd4b254389122332181a7c3db7f27e918eec64e3")
snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", revision="5ecdb67327fd37bb2e042aab12ff7391903235d3")
snapshot_download("ResembleAI/Chatterbox-Multilingual-TTS-es-mx-latam", repo_type="space", revision="0d2648c4c1637eccfa8d45c7e192a0ad8d5b1fca")
```
Chatterbox descarga sus pesos la primera vez que se usa: `ResembleAI/Chatterbox-Multilingual-es-mx-latam` en la revisión 27e595bf… y `ResembleAI/chatterbox` en la revisión 5bb1f6ee….

## 3. Verificación
Compare `sha256sum` con `casting_v1/pesos_sha256.txt`. Si algún hash no coincide, **no produzca**: la identidad vocal podría cambiar.

## 4. Prueba de identidad tras la recuperación
Genere `textos.json → estabilidad` con la referencia aprobada y mida `tools/similitud.py`. Se exige una similitud ≥ 0,93 con la referencia.
Las referencias de voz están en Git (`casting_v1/referencias/`) y en Drive (`8bitsMedicine/Identidad sonora · 8BM Voice V1`).
