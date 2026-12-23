"""Check the selected performances against the cache before animating."""

import json
from pathlib import Path
import soundfile as sf
import numpy as np

take = Path("take6")
script = json.loads(Path("key.json").read_text())
events = json.loads((take / "phonemes.json").read_text())
assert len(script) == 7
assert all(a[3] <= b[2] + 1e-6 for a, b in zip(events, events[1:]))
count = 0
for i, (start, actor, line) in enumerate(script):
    stem, sr = sf.read(take / f"d{i}.wav")
    assert sr == 48000 and stem.ndim == 1
    assert np.isfinite(stem).all() and 0.05 < np.max(abs(stem)) < 1.0
    stop = start + len(stem) / sr
    assert stop < (script[i + 1][0] if i + 1 < len(script) else 31)
    group = [e for e in events if start <= e[2] < stop]
    assert group and all(e[0] == actor and e[3] >= e[2] for e in group)
    assert abs(group[0][2] - start) < 1e-4 and abs(group[-1][3] - stop) < 1e-4
    count += len(group)
    print(f"{i+1}  {start:.3f}–{stop:.3f}  {line}")
assert count == len(events)
mix, sr = sf.read(take / "mix.wav")
assert mix.shape == (31 * sr, 2) and np.max(abs(mix)) < 1
print("Timing OK")
