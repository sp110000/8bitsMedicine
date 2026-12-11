# Manifest — Fase A.4

## Reproduction (from the repo root)
```
python3 scripts/fase_a4_auditar_malla.py            # audit -> output/fase_a4/auditoria_malla.json
python3 scripts/fase_a4_alinear_nih.py              # -> output/fase_a4/derivados/
python3 scripts/fase_a4_hornear_nih.py output/fase_a4/derivados --n 128 --n 192
python3 scripts/fase_a4_hornear_nih.py output/fase_a4/derivados --n 192 --signo paridad
python3 scripts/fase_a4_hornear_nih.py output/fase_a4/derivados --n 192 --exacta
python3 scripts/fase_a4_hornear_nih.py output/fase_a4/derivados --n 192 --signo devanado --exacta
python3 scripts/fase_a4_error_conversion.py output/fase_a4/derivados
python3 scripts/fase_a4_benchmark.py
# stills: the cine3d stills script with the plans plans/cine3d_fase_a/fase_a4_*.json
python -m pytest -q tests       # 124 passed
```
The exact arguments for each script are in its argparse/`sys.argv`. The NIH STL must be in `data/externos/nih3d_3DPX-016953/original/` (Drive backup).

## Tags (create from an authorised environment; this proxy refuses them)
```
git tag fase-a2-prototipo 520b6d0 && git tag fase-a3 831d976 && git tag fase-a4-experimental <A.4 commit>
git push origin fase-a2-prototipo fase-a3 fase-a4-experimental
```

## SHA-256
```
860b1cd366775463d064997cc144010e4bae2389e7d242232d02756f6f1e8334  data/externos/nih3d_3DPX-016953/original/entry.html
06e996fd0f92dd0ed1402f73e3bdb5a3318b9e7769a18098c71e10ddbb4a0257  data/externos/nih3d_3DPX-016953/original/h2.txt
bd94b35e926a67738c9ba05ae98ecb6ae8afb1e070cd9a263035803ccf92b777  data/externos/nih3d_3DPX-016953/original/headers.txt
203fb9e6fd754a892856dabca1fe684bfe1eb9325b7a428351f092f364c15d40  data/externos/nih3d_3DPX-016953/original/metadatos_extraidos.txt
ef9e3839043b3b9149255ba7fa3eb6aac90668500bd1a5c1881ee16bdcfa9a40  data/externos/nih3d_3DPX-016953/original/p_about.html
f40e48a671fb0743c9556d46dfbc82af94d76b98134284dadde66c24ef16145b  data/externos/nih3d_3DPX-016953/original/p_faqs.html
88a3a5b0995cbc0041a5b425319b79c313fc9f559c43999ff565a0f5c7d8a5cf  data/externos/nih3d_3DPX-016953/original/stage_16-repaired-nih3d.stl
4df7177301cb20a7677dd127360fb9d7f193391c2b913e649b1715a1f9243997  data/volumes/nih3d_cs16_devanado_exacta_n192.npy
205c8eda1e2ce9e2e8449e9aedb3dbd72a4ffc4dddfd8490dc3ce2a830a21b4b  data/volumes/nih3d_cs16_exacta_n192.npy
eb540ac75ec81ed2c5feac67eed89d09d409c9a15d18c4321da6a74455a66bdf  data/volumes/nih3d_cs16_n128.npy
48419b3abfa02eaf2174b3e108e7e1b126c85ab5957f490e3db344b7294d5d90  data/volumes/nih3d_cs16_n192.npy
ba7cba1e4cce3b4df527c43b83d8e1f34e73ea1f54014917b80dc3826a5290d4  data/volumes/nih3d_cs16_paridad_n192.npy
af70691883af1175826b28de3a727b0662cf272d5ef3ceed1f7500eda2414f23  docs/studio/fase_a4/hojas/HOJA_ABC_cuerpo_neutra.png
9f7fe8e643a0d6eeb36f1d4bba1463c17c11bb83eee919b9aa9fb8d56d2ef6c5  docs/studio/fase_a4/hojas/HOJA_ABC_detalle_neutra.png
413e56d1ad6fcad6c10a8a46ff326d30b98d1347fe86d468b4f9ab7552b072a8  docs/studio/fase_a4/hojas/HOJA_C1_multicapa.png
04775bee85d6dde3a70e42f2858da4056424a24f368c32b7831a41ca58b67d00  docs/studio/fase_a4/hojas/HOJA_NIH_conversion.png
8da0634744dee36ef45ca264abd7a29a56c49e4b6021528d5e7bf4e5075e0fd6  docs/studio/fase_a4/alineacion.json
9f90f5941f0fb27ce475295067b70688b5eff23c86481546fcb53f22cdc27430  docs/studio/fase_a4/auditoria_malla.json
f168b76059502f9d28eae973016e569af3e84a61997a46a1539e72dd603fa911  docs/studio/fase_a4/benchmark.json
3dda7dabf7d0d637ad4ba85d82649e2594ccd11120a2d807c63ef209ae0e804b  docs/studio/fase_a4/error_conversion.json
9146d7eb87ad2d727419db28d6bebc526a7774753dae76fdbe1aca31539fcedf  docs/studio/fase_a4/horneado_nih.json
b10b04038934884e51c74a7b0bf1094f1ca37ce6c6acf6ad7f93d00734bf6692  docs/studio/fase_a4/objetivos_nih.json
```
