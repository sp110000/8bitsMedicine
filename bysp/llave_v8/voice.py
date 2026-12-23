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
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4
    opts.inter_op_num_threads = 1
    v = PiperVoice.load(model)
    v.session = ort.InferenceSession(
        m.SerializeToString(), sess_options=opts, providers=["CPUExecutionProvider"]
    )
    return v


from pathlib import Path

ort.disable_telemetry_events()
D = Path("scene8/voices")
D.mkdir(exist_ok=True, parents=True)
script = Path("scene8/guion.txt").read_text().splitlines()
for role, name in [
    ("R", "es_AR-daniela-high"),
    ("I", "es_ES-sharvard-medium"),
    ("L", "es_ES-davefx-medium"),
]:
    v = load_voice(name + ".onnx")
    sr = v.config.sample_rate
    for i, row in enumerate(script):
        shot, actor, text = row.split(" ", 2)
        if role != actor or (D / f"{i}.json").exists():
            continue
        pace = (
            {"R": 1.115, "I": 1.19, "L": 1.04}[role]
            + (0.09 if len(text) < 32 else 0)
            + 0.034 * np.sin(i * 2.8)
        )
        cfg = SynthesisConfig(
            speaker_id=int(role == "I"),
            length_scale=pace,
            noise_scale=0.57,
            noise_w_scale=0.61,
        )
        chunks = []
        ev = []
        for a in v.synthesize(text, cfg, include_alignments=True):
            if chunks:
                chunks.append(np.zeros(int(0.15 * sr)))
            y = a.audio_float_array
            st = sum(map(len, chunks))
            chunks.append(y * 0.1 / max(0.01, y.std()))
            for ph in a.phoneme_alignments:
                end = st + int(ph.num_samples)
                ev.append([ph.phoneme, st / sr, end / sr])
                st = end
            assert st == sum(map(len, chunks))
        y = np.concatenate(chunks)
        sf.write(D / f"{i}.wav", y * 0.89 / max(abs(y)), sr)
        json.dump(ev, open(D / f"{i}.json", "w"), ensure_ascii=False)
        print(i, role, round(len(y) / sr, 2), flush=True)
    del v
