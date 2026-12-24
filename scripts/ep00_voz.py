"""EP00 · narración con la voz oficial A: frases del plan → caché de Studio (generación en el entorno aislado).

    python3 scripts/ep00_voz.py plans/ep00/ep00_prologo.json
"""
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio.textnorm import split_sentences
from studio.tts import voz_a_clave, voz_a_sintesis
from studio.config import OUTPUT

plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")); frases = []; n = 0
for s in plan["shots"]:
    for f in split_sentences(s.get("narration") or ""):
        n += 1; frases.append({"clave": voz_a_clave(f), "n": n, "plano": s["id"], "capa1": f, "capa2": voz_a_sintesis(f)})
cache = OUTPUT / "voz_a" / "cache"; cache.mkdir(parents=True, exist_ok=True)
job = OUTPUT / "voz_a" / f"trabajo_{plan['episodio']['id']}.json"; job.write_text(json.dumps({"frases": frases}, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(frases), "frases →", job, flush=True)
py = Path.home() / "venv_voz" / "bin" / "python"
sys.exit(subprocess.run([str(py), str(ROOT / "scripts" / "voz_a_generar.py"), str(job), str(cache)]).returncode)
