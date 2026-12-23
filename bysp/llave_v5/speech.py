import onnx, onnxruntime as ort, numpy as np, soundfile as sf, json
from piper_tts import PiperVoice, SynthesisConfig

model = "es_ES-sharvard-medium.onnx"
m = onnx.load(model)
(duration,) = [n.output[0] for n in m.graph.node if n.op_type == "Ceil"]
m.graph.output.append(
    onnx.helper.make_tensor_value_info(duration, onnx.TensorProto.FLOAT, [1, 1, None])
)
v = PiperVoice.load(model)
v.session = ort.InferenceSession(
    m.SerializeToString(), providers=["CPUExecutionProvider"]
)
from pathlib import Path

Path("take").mkdir(exist_ok=True)
sr = v.config.sample_rate
events = []
for i, (start, role, line) in enumerate(json.load(open("key.json"))):
    chunks = []
    cfg = SynthesisConfig(
        speaker_id=role,
        length_scale=[1.16, 1.23, 1.25, 1.16, 1.23, 1.18, 1.38][i],
        noise_scale=0.58,
        noise_w_scale=0.65,
    )
    for a in v.synthesize(line, cfg, include_alignments=True):
        if chunks:
            chunks.append(np.zeros(int(0.27 * sr)))
        j = sum(map(len, chunks))
        chunks.append(a.audio_float_array)
        n = j
        for p in a.phoneme_alignments:
            end = n + int(p.num_samples)
            events.append([role, p.phoneme, start + n / sr, start + end / sr])
            n = end
        assert n - j == len(chunks[-1])
    audio = np.concatenate(chunks)
    print(i, len(audio) / sr)
    sf.write(f"take/{i}.wav", audio * 0.92 / np.max(abs(audio)), sr)
json.dump(events, open("take/phonemes.json", "w"), ensure_ascii=False)
