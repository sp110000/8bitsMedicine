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
git tag fase-a2-prototipo 520b6d0 && git tag fase-a3 831d976 && git tag fase-a4-experimental 9c232e1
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

## Drive backup (folder 1luKxHt8RQJBVdLiexHEztoMHOqe-tYLa), verified by re-download
Reassemble: `cat fase_a4_backup.tar.xz.part0* > fase_a4_backup.tar.xz && tar -xJf fase_a4_backup.tar.xz`
```
d261e61e76e34d07c7f41f8e336c4a45b8a487fcc12d256cedbdc9d53b60c61f  fase_a4_backup.tar.xz
9002223c298001753704cb6c5f5c3cddb123cb9c4aecceec3eea4600e24ba90e  fase_a4_backup.tar.xz.part00
cd3b4977abd755b53776740e24a9ff975051ce96e734dcf21793c72e764e79da  fase_a4_backup.tar.xz.part01
be7a58d83efcfda888821d3a7c0f716c491b46e13e21f36cf83920bf118079d4  fase_a4_backup.tar.xz.part02
09a54bdd0118e244a804ece8e8a48104ee88ce621cecd8b9dc151d4fc83d2562  fase_a4_backup.tar.xz.part03
92f705771efb7e05d079bf9a474c7de8d1b8dd34452e264f4ec27ad6fff9ffb4  fase_a4_backup.tar.xz.part04
a923d9ff260a60e8a35abc8a83018dd22e7e1cf83379f76fb648936b821ce8cc  fase_a4_backup.tar.xz.part05
15b638f623dfa51c5ee639378f19fc1fd21f0a7d0e61189f8705098a0152e206  fase_a4_backup.tar.xz.part06
32d5a8adfde74eb7597760b588e91608cb7bf110160c1772d5190041595fccf5  fase_a4_backup.tar.xz.part07
```
