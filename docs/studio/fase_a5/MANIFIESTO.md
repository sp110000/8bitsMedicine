# A.5 manifest

## SHA-256 (docs/studio/fase_a5)
```
f54e52a52407c4001b7641ba794cb7a6f8970f4a0122ebca1c04e1bfa12a73f7  ./BIBLIA_VISUAL_PROPUESTA_A5.md
b6fd7011d066e41901b37de85f3eda8ed34d2c0f0213a7556417a7cd4d2b2016  ./C1_V2_REFINAMIENTO.md
b962e89b052a8f0b95124fca2503095baccd50b6f71db26ec50432ea4531783f  ./CHANGELOG.md
af9e28b9caef409e07655d22945098e35aeb356f9d70ed12b0de8d579e92d385  ./CS16_V1_2_CORRECCIONES.md
c350c424651df2f0600941b98a5cfbe958d1476301f0d3e54a268086e7883c6f  ./DIRECCION_ARTISTICA_A5.md
f56712fe786e8494eb6425c03b82769363d5b1f299eb6ec4a1bd2c6aa440d4c9  ./RENDIMIENTO_ACLARACIONES.md
fefb9d2ed182fe695a0333c94795ec06dc94cddf0dce2b31086c2b29c19e79ad  ./SERIE_02_ANATOMIA_REGISTRO.md
eeef45be2403ad11f945a8a20a9e51d410e3a51f226977dea00ac19b8368748b  ./ajuste_v12.json
755120415f9df19bc6ee043f8ab6d55389f0062c58fa7db436b2585714aa43f0  ./benchmark_a5.json
dbd790eb189722b78b4f9de320aea8cc0667839a9e1688d447ec975c05fc544d  ./coherencia_interna.json
5605e0f62d49fc7a33f3bd8512f5e3d149b6ffc0f0453afe0a441e8c42a82551  ./discrepancia_v11.json
8ec1b6a3a6f1189d858cc255dfd1b80a2ecc3edfad00d592f2076d50c4bd5599  ./hojas/HOJA_ARTE_ABC.png
23687f91907edf521be234d6e15b44c9b3f592b25a2b35c83c1223fddf09f980  ./hojas/HOJA_C1_v11_v2.png
1295144c60aef1c98492ead3eff3adec7991facca1faef58017be876588a4b7f  ./hojas/HOJA_CS16_v11_NIH_v12.png
7a0b397018c3685e7d1f6d67e89d19981443e5be5cd76c26af3cfdcbf2c0a4f9  ./silueta_v11_nih.png
999a47b64051216bd2c65cbebb2ee213603caca6c7f7a4ba3d3441a7e7c934bb  ./silueta_v12_nih.png
```

## Reproduction
```
python3 scripts/fase_a5_ajuste_v12.py output/fase_a5/ajuste_v12.json && python3 scripts/fase_a5_evaluar_v12_final.py
python3 scripts/fase_a_stills.py output/fase_a5/cs16_v12 --ss 2 --plan plans/cine3d_fase_a/fase_a5_cs16_v12.json
python3 scripts/fase_a_stills.py output/fase_a5/c1_v2 --ss 2 --plan plans/cine3d_fase_a/fase_a5_c1_v2.json
for v in A B C; do python3 scripts/fase_a_stills.py output/fase_a5/arte_$v --ss 2 --plan plans/cine3d_fase_a/fase_a5_arte_$v.json; done
python3 scripts/fase_a5_hojas.py {cs16|c1|arte} OUT.png ; python3 scripts/fase_a5_benchmark.py OUT.json
```
## Tags (the proxy refuses tag pushes; publish manually)
```
git tag fase-a4 3e2fd7d && git tag fase-a5 <A.5 commit> && git push origin fase-a4 fase-a5
```
