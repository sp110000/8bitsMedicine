import onnx, onnxruntime as ort, numpy as np, soundfile as sf, json
from piper_tts import PiperVoice, SynthesisConfig


def load_voice(model):
    m = onnx.load(model)
    (duration,) = [n.output[0] for n in m.graph.node if n.op_type == "Ceil"]
    m.graph.output.append(
        onnx.helper.make_tensor_value_info(
            duration, onnx.TensorProto.FLOAT, [1, 1, None]
        )
    )
    v = PiperVoice.load(model)
    v.session = ort.InferenceSession(
        m.SerializeToString(), providers=["CPUExecutionProvider"]
    )
    return v


voices = [
    load_voice("es_ES-davefx-medium.onnx"),
    load_voice("es_ES-sharvard-medium.onnx"),
]
phrases = [
    [("Leo.", 1.21, 0.21), ("¿Quién te dio la llave de mi casa?", 1.12, 0)],
    [("Tu mamá.", 1.14, 0.34), ("Ayer por la tarde.", 1.11, 0)],
    [("Leo.", 1.24, 0.38), ("Mi mamá lleva diez años muerta.", 1.17, 0)],
    [("Entonces,", 1.12, 0.12), ("explícame esta foto.", 1.1, 0)],
    [("Ese espejo.", 1.17, 0.42), ("Lo instalé esta mañana.", 1.13, 0)],
    [("Inés.", 1.2, 0.21), ("¿Quién está detrás de ti?", 1.09, 0)],
    [("No abras.", 1.32, 0)],
]
from pathlib import Path

Path("take6").mkdir(exist_ok=True)
sr = voices[0].config.sample_rate
assert voices[1].config.sample_rate == sr
events = []
for i, (start, role, line) in enumerate(json.load(open("key.json"))):
    chunks = []
    v = voices[role]
    for text, pace, pause in phrases[i]:
        cfg = SynthesisConfig(
            speaker_id=role, length_scale=pace, noise_scale=0.61, noise_w_scale=0.72
        )
        for a in v.synthesize(text, cfg, include_alignments=True):
            j = sum(map(len, chunks))
            samples = a.audio_float_array
            chunks.append(samples * 0.12 / max(0.01, samples.std()))
            n = j
            for ph in a.phoneme_alignments:
                end = n + int(ph.num_samples)
                events.append([role, ph.phoneme, start + n / sr, start + end / sr])
                n = end
            assert n - j == len(samples)
        chunks.append(np.zeros(int(pause * sr)))
    audio = np.concatenate(chunks)
    print(i, len(audio) / sr)
    sf.write(f"take6/{i}.wav", audio * 0.92 / np.max(abs(audio)), sr)
json.dump(events, open("take6/phonemes.json", "w"), ensure_ascii=False)
