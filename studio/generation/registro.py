"""Registro de modelos intercambiables: licencia leída en origen, requisitos y estado REAL de integración.

estado: "probado"  = ejecutado de extremo a extremo desde este repositorio
        "conector" = el código que lo lanza existe, sin ejecución verificada aún
        "evaluado" = solo licencia y requisitos revisados; no hay código
comercial: "si" | "condicionado" | "no"   (revisado el 2026-12-24; revisar de nuevo antes de explotar)
vram_gb: mínimo práctico con descarga a RAM. Estimación salvo en los modelos probados.
"""
MODELOS = {
    "wan2.2-ti2v-5b": {"nombre": "Wan 2.2 TI2V 5B", "tareas": ["t2v", "i2v"], "hf": "Wan-AI/Wan2.2-TI2V-5B-Diffusers", "licencia": "Apache-2.0", "comercial": "si", "vram_gb": 12, "ram_gb": 24, "disco_gb": 34, "estado": "probado", "motor": "kaggle", "nota": "Medido en T4: 76 min por plano de 121 fotogramas a 1280×704 y 30 pasos."},
    "wan2.1-t2v-1.3b": {"nombre": "Wan 2.1 T2V 1.3B", "tareas": ["t2v"], "hf": "Wan-AI/Wan2.1-T2V-1.3B-Diffusers", "licencia": "Apache-2.0", "comercial": "si", "vram_gb": 8, "ram_gb": 16, "disco_gb": 20, "estado": "conector", "motor": "comfyui"},
    "wan2.1-vace-1.3b": {"nombre": "Wan 2.1 VACE 1.3B", "tareas": ["v2v", "pose", "referencia"], "hf": "Wan-AI/Wan2.1-VACE-1.3B-diffusers", "licencia": "Apache-2.0", "comercial": "si", "vram_gb": 8, "ram_gb": 16, "disco_gb": 19, "estado": "evaluado"},
    "wan2.2-animate-14b": {"nombre": "Wan 2.2 Animate 14B", "tareas": ["pose", "v2v"], "hf": "Wan-AI/Wan2.2-Animate-14B", "licencia": "Apache-2.0", "comercial": "si", "vram_gb": 24, "ram_gb": 64, "disco_gb": 73, "estado": "evaluado"},
    "wan2.2-s2v-14b": {"nombre": "Wan 2.2 S2V 14B", "tareas": ["labios", "i2v"], "hf": "Wan-AI/Wan2.2-S2V-14B", "licencia": "Apache-2.0", "comercial": "si", "vram_gb": 24, "ram_gb": 64, "disco_gb": 50, "estado": "evaluado"},
    "flux2-klein-4b": {"nombre": "FLUX.2 klein 4B", "tareas": ["t2i", "referencia"], "hf": "black-forest-labs/FLUX.2-klein-4B", "licencia": "Apache-2.0", "comercial": "si", "vram_gb": 10, "ram_gb": 24, "disco_gb": 24, "estado": "probado", "motor": "kaggle"},
    "kandinsky-6-lite-distill": {"nombre": "Kandinsky 6.0 Lite distill 3B", "tareas": ["t2v", "i2v", "labios", "audio"], "hf": "kandinskylab/Kandinsky-6.0-Lite-distill-5s-Diffusers", "licencia": "MIT", "comercial": "si", "vram_gb": 14, "ram_gb": 24, "disco_gb": 27, "estado": "probado", "motor": "kaggle", "nota": "Medido en T4: 15 min y 11,5 GB por plano de 5 s a 864×480. Bien en primeros planos que hablan; mal en acción entre personas u objetos."},
    "fastwan2.2-ti2v-5b": {"nombre": "FastWan 2.2 TI2V 5B (3 pasos)", "tareas": ["t2v", "i2v"], "hf": "FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers", "licencia": "Apache-2.0", "comercial": "si", "vram_gb": 14, "ram_gb": 24, "disco_gb": 24, "estado": "conector", "motor": "kaggle", "nota": "Partir de una imagen no está documentado por sus autores; la segunda prueba terminó en T4 (26 min por plano a 1280×704), pero saturó el color y cambió el decorado: descartado."},
    "kandinsky-vsr-2": {"nombre": "Kandinsky VSR 2.0 (2 pasos)", "tareas": ["superresolucion"], "hf": "kandinskylab/Kandinsky-6.0-VSR-2.0-distilled2steps-Diffusers", "licencia": "MIT", "comercial": "si", "vram_gb": 16, "ram_gb": 24, "disco_gb": 18, "estado": "evaluado"},
    "longcat-avatar-1.6": {"nombre": "LongCat Video Avatar 1.6", "tareas": ["labios", "i2v"], "hf": "meituan-longcat/LongCat-Video-Avatar-1.6", "licencia": "MIT", "comercial": "si", "vram_gb": 24, "ram_gb": 64, "disco_gb": 78, "estado": "evaluado"},
    "scail-2": {"nombre": "SCAIL-2 14B", "tareas": ["pose", "v2v"], "hf": "zai-org/SCAIL-2", "licencia": "MIT", "comercial": "si", "vram_gb": 24, "ram_gb": 64, "disco_gb": 60, "estado": "evaluado"},
    "qwen3-tts-1.7b": {"nombre": "Qwen3-TTS 1.7B", "tareas": ["voz"], "hf": "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", "licencia": "Apache-2.0", "comercial": "si", "vram_gb": 6, "ram_gb": 13, "disco_gb": 4.5, "estado": "evaluado", "nota": "Expresiva, pero cambia de timbre entre frases; al fijar el timbre pierde emoción. Sin integrar."},
    "voxcpm2": {"nombre": "VoxCPM2 2B", "tareas": ["voz"], "hf": "openbmb/VoxCPM2", "licencia": "Apache-2.0", "comercial": "si", "vram_gb": 8, "ram_gb": 12, "disco_gb": 5, "estado": "evaluado"},
    "z-image-turbo": {"nombre": "Z-Image Turbo", "tareas": ["t2i"], "hf": "Tongyi-MAI/Z-Image-Turbo", "licencia": "Apache-2.0", "comercial": "si", "vram_gb": 12, "ram_gb": 24, "disco_gb": 33, "estado": "evaluado"},
    "musetalk-1.5": {"nombre": "MuseTalk 1.5", "tareas": ["labios"], "hf": "TMElyralab/MuseTalk", "licencia": "MIT", "comercial": "si", "vram_gb": 6, "ram_gb": 12, "disco_gb": 7, "estado": "evaluado"},
    "latentsync-1.6": {"nombre": "LatentSync 1.6", "tareas": ["labios"], "hf": "ByteDance/LatentSync-1.6", "licencia": "OpenRAIL++", "comercial": "condicionado", "nota": "Uso comercial permitido con restricciones de uso.", "vram_gb": 18, "ram_gb": 24, "disco_gb": 10, "estado": "evaluado"},
    "liveportrait": {"nombre": "LivePortrait", "tareas": ["expresion"], "hf": "KlingTeam/LivePortrait", "licencia": "MIT", "comercial": "condicionado", "nota": "Su detector InsightFace por defecto es solo no comercial: exige sustituirlo.", "vram_gb": 6, "ram_gb": 12, "disco_gb": 2, "estado": "evaluado"},
    "seedvr2": {"nombre": "SeedVR2", "tareas": ["superresolucion"], "hf": "ByteDance-Seed/SeedVR2-7B", "licencia": "Apache-2.0", "comercial": "si", "vram_gb": 16, "ram_gb": 32, "disco_gb": 17, "estado": "evaluado"},
    "ltx-2.5": {"nombre": "LTX-2.5 22B", "tareas": ["t2v", "i2v", "v2v", "audio"], "hf": "Lightricks/LTX-2.5", "licencia": "LTX-2.x Community", "comercial": "condicionado", "nota": "Licencia comunitaria propia; leer su umbral de ingresos antes de explotar.", "vram_gb": 24, "ram_gb": 64, "disco_gb": 45, "estado": "evaluado"},
    "minimax-h3": {"nombre": "MiniMax H3", "tareas": ["t2v", "i2v", "referencia", "audio"], "hf": "MiniMaxAI/MiniMax-H3", "licencia": "MiniMax H3 Community", "comercial": "no", "nota": "Excluye UE, Reino Unido, Corea del Sur y EE. UU., también para mostrar los vídeos generados. Incompatible con distribución internacional.", "vram_gb": 24, "ram_gb": 64, "disco_gb": 90, "estado": "evaluado"},
    "hunyuanvideo-1.5": {"nombre": "HunyuanVideo 1.5", "tareas": ["t2v", "i2v"], "hf": "tencent/HunyuanVideo-1.5", "licencia": "Tencent Hunyuan Community", "comercial": "no", "nota": "Excluye UE, Reino Unido y Corea del Sur, también para los resultados. Incompatible con distribución internacional.", "vram_gb": 14, "ram_gb": 32, "disco_gb": 54, "estado": "evaluado"},
    "wav2lip": {"nombre": "Wav2Lip", "tareas": ["labios"], "hf": None, "licencia": "Investigación, no comercial", "comercial": "no", "nota": "Los pesos se entrenaron con LRS2: uso no comercial.", "vram_gb": 4, "ram_gb": 8, "disco_gb": 1, "estado": "evaluado"},
    "kokoro-82m": {"nombre": "Kokoro 82M", "tareas": ["voz"], "hf": "hexgrad/Kokoro-82M", "licencia": "Apache-2.0", "comercial": "si", "vram_gb": 0, "ram_gb": 2, "disco_gb": 0.4, "estado": "probado", "motor": "local"},
    "piper": {"nombre": "Piper", "tareas": ["voz"], "hf": "rhasspy/piper-voices", "licencia": "GPL-3.0 (motor); por voz (pesos)", "comercial": "condicionado", "nota": "El audio es utilizable; distribuir el motor dentro de un producto obliga a cumplir la GPL.", "vram_gb": 0, "ram_gb": 1, "disco_gb": 0.1, "estado": "probado", "motor": "local"},
}


def elegir(tarea, vram_gb=0, ram_gb=0, solo_comercial=True):
    """Modelos para la tarea ordenados por conveniencia, con `cabe` según el equipo. No oculta los que no caben."""
    if not any(tarea in m["tareas"] for m in MODELOS.values()):
        raise ValueError(f"Tarea desconocida: {tarea}")
    orden = {"probado": 0, "conector": 1, "evaluado": 2}
    r = [{"id": k, **m, "cabe": vram_gb >= m["vram_gb"] and ram_gb >= m["ram_gb"]} for k, m in MODELOS.items()
         if tarea in m["tareas"] and (not solo_comercial or m["comercial"] != "no")]
    return sorted(r, key=lambda m: (not m["cabe"], orden[m["estado"]], m["comercial"] != "si", m["vram_gb"]))
