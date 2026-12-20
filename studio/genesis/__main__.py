"""CLI: python -m studio.genesis {render|qa|frame} manifest.json [--only ID ...] [--preview]"""
import argparse, json
from .clips import run_manifest
from .qa import run_qa


def main():
    ap = argparse.ArgumentParser(prog="studio.genesis")
    ap.add_argument("cmd", choices=["render", "qa", "all"])
    ap.add_argument("manifest")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--preview", action="store_true")
    a = ap.parse_args()
    if a.cmd in ("render", "all"):
        run_manifest(a.manifest, a.only, a.preview)
    if a.cmd in ("qa", "all"):
        r = run_qa(a.manifest)
        print(json.dumps({"technical": r["all_technical_pass"], "originality": r["originality_pass"]}))


if __name__ == "__main__":
    main()
