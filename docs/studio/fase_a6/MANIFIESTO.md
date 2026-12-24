# A.6 manifest

## Clean MP4 masters (A.6 bis, identity suspended; not stored in GitHub; in Drive, each as its own file)
```
6432362871bfe43feee42878229e7d644bfe4cab2eea58d4bcc6355dbf3b9e8f  Cinematic_Atlas_A6_prueba01_embrion_atlas_cine.mp4
12fe7e2684ffdd3364677eea717f7d1022a1518381a29ee0a5e900083289f1fc  Cinematic_Atlas_A6_prueba02_C1_migracion_atlas_cine.mp4
e87c13eace04fd80570d7bc9c6d766e48fb9daef89329de1922fe6a1c3ee8e9d  Cinematic_Atlas_A6_prueba03_interior_C1_atlas_cine.mp4
```
### Superseded version (with the earlier watermark; kept, do not use)
```
fe0f69b85792d617509ffb9fffc5ee1b5dc577041a87d519fc70af82a357e2d4  8BM_A6_prueba01_embrion_atlas_cine.mp4
04e6e05fa646775eee6f3a194f7ce7f78bc2cd7641feacf6671325ac7ea1aa7c  8BM_A6_prueba02_C1_migracion_atlas_cine.mp4
94d35d02178365433bb01800f9bb8603bad544ac88d60f6d3cdf642d6521359b  8BM_A6_prueba03_interior_C1_atlas_cine.mp4
```
### Recovering them
1. Drive, the backup folder: the three `.mp4` files open directly in the Drive player. If Drive is still processing them, download them and open them with any player.
2. Check them with `sha256sum` against the list above.
3. Or reproduce them from this commit (see below); the output is deterministic for the same code (no noise between frames, as measured).

## Reproduction
```
python3 scripts/fase_a6_planes.py
python3 scripts/fase_a6_animatic.py plans/cine3d_fase_a/fase_a6_prueba01.json output/fase_a6/animatic_01 --fps 4
python3 scripts/fase_a6_render.py plans/cine3d_fase_a/fase_a6_prueba01.json output/fase_a6/prueba01   # 02, 03 the same way
python3 scripts/fase_a6_estabilidad.py output/fase_a6/prueba01 output/fase_a6/estabilidad/prueba01
```
## Tags (the proxy refuses tag pushes; publish manually)
```
git tag fase-a4 3e2fd7d && git tag fase-a5 2f6b937 && git tag fase-a6 <A.6 commit> && git push origin fase-a4 fase-a5 fase-a6
```

## SHA-256 (docs/studio/fase_a6)
```
f63d5ebd2b67352f139dc5d517a750fb31f81c487ccc7b06bc722e7b6ca6b746  ./BENCHMARK_A6.md
5085d0a4798e7c1c8307017c08bf2587e41bebbfa4c9fe5d278b7ab1fc82f85c  ./CHANGELOG.md
d36f20ca34c6c9806736f9f1b5788fcc3c31dab88919508895e1face603b70f2  ./DECISIONES_CINEMATOGRAFICAS.md
e8e9da173652972bb8a27a3e8dcf27872c695378239d2cd9c9f1908e2a063815  ./ESTABILIDAD_TEMPORAL.md
e23d065ee83163d33696071263863a6086c36b2e634bb7b4dcf139babca36c92  ./IDENTIDAD_SUSPENDIDA.md
67425422426e605e18fb731e7ba899060bcf20294c8f978e8299db4eb44d98d0  ./REGISTRO_EVIDENCIA_A6.md
3079d260a9a54d040dc85e2436103308d041e078a1b5f471fdbf58a4196bc5b7  ./REQUISITOS_MULTIESCALA_MOLECULAR.md
f1d417771d559f88fa0e0968836e94aee427d8b05f14966dff6f0d89022b3568  ./estabilidad/diag_camara_fija_latido_off.json
d6dec80b4c914973dcb05c0d064ce999a9824236b874deeb9096f96aa915b613  ./estabilidad/diag_camara_fija_latido_on.json
41e8b654dbfcc0945a7ee17e0479eb71784db6bcc5f657fd3daaab12e9b74b31  ./estabilidad/prueba01.json
88280b23c8e0786e97b3ca47a6ffa8f30740b1232e9ed9acbc1416fd8fd83ba2  ./estabilidad/prueba01_mapa.png
b6529496d93cbf3a52b0da0d9333014aa2882ecdcb66b9e2c27b4b2153439c29  ./estabilidad/prueba01_serie.png
039357152b0e1fc3f4040217874f05098bcd3fca21b90932af7654fe67de41fe  ./estabilidad/prueba02.json
b3a076639872d65aaca85facaf0bed6afbbe210fcd6bb61ff8cfd327de0f5e23  ./estabilidad/prueba02_mapa.png
def9cef6f047462f61f0b4bfbcf0002098f54f4fc518944ad41516973cda42bd  ./estabilidad/prueba02_serie.png
0b1ecd35d3807f156155f466957f2fa9bfe548dead0372fa59240b6a5251da60  ./estabilidad/prueba03.json
5fdfe0801e366e5330faae4b256ddad271d84e8ceebf5ef63e6c1169e547336f  ./estabilidad/prueba03_mapa.png
4a78659a407b388c18d6492a3814184ce610bd11705122ede91753616c4134cc  ./estabilidad/prueba03_serie.png
228dfe0a96f0a157a2e306143a4fae4d4ce85f157dca596b542612f137236b05  ./hojas/ANIMATIC_prueba01.png
da3d9f0392593892f1fbef18df426ac87f489e3e0ef8bbcc0825a97b1b5321b6  ./hojas/ANIMATIC_prueba02.png
e7abba454357497c377f4104f6e5052f8a13f829abb76260b5fbfd0b3fb247f3  ./hojas/ANIMATIC_prueba03.png
71995412ee07d0ea6a8fc0b1b7c0b1bfe56b80fdb4743d5ec31f67bf5daeee52  ./hojas/HOJA_TEMPORAL_prueba01.png
d0870b3be47a8db61780a5281b189cb2d2998b0500fb3ced8a347b778175ade7  ./hojas/HOJA_TEMPORAL_prueba02.png
1c06f553f4120ed76db1a760f677a62dbe30e315be28e45132dec86b637c8ec3  ./hojas/HOJA_TEMPORAL_prueba03.png
f33ca5e23b7fb561159cc69ee5da5beeda61e1d1f12e8cadb9c3700f28097c5d  ./registro_render_prueba01.json
608af50ee1001ba5b9f13d5d6bdd1099985f364231e7cb4905d82ea74e3a43d4  ./registro_render_prueba02.json
a8efa7cc18668074ac32c1885c16d37df404366084e45b649330919ae5735b6b  ./registro_render_prueba03.json
```
