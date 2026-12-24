# Manifiesto del respaldo completo de la Fase A.2 (verificado)

## Paquete
- **Nombre:** `cap01_fase_a2_completo.tar.gz`
- **Tamaño:** 20216767 B
- **SHA-256:** `826162ddf43080359d8f75b221864ace35c37e252b8344e4dcb7ee489e8b9443`
- **Contenido (64 archivos):**
  - `output/fase_a2/` (30 renders, hoja de contacto, OBJ cruda, refinada y esculpida, métricas, logs);
  - `data/volumes/` (3 volúmenes `.npy` + JSON);
  - `docs/studio/arquitectura/`;
  - `docs/studio/fase_a2/`.
- **El código no va en el paquete:** está en GitHub, en el commit `520b6d037c78a7a1182057c39c922e824474df78` de la rama `ccr-2fb3f87a-pvsg8a-fase-a2`.

## Partes en Google Drive (carpeta del proyecto)
Partes de 6 000 000 B, porque el conector admite unos 7 MB por subida.

| Parte | Bytes | SHA-256 | ID de Drive |
|---|---|---|---|
| .part00 | 6000000 | c5738ba1b2d5f2eaa844210071643be7fc84ce188bd11c8b5cde3602a7a2dca8 | 1UrgWCYCSFizYXPhIaK2I5j1DKxCXib31 |
| .part01 | 6000000 | 5a20d3f1a19f8f7604d6b7693b9e123ad28d2862867a3428d91a30f11368205c | 1Y3I13MwmciuP-39-HEDlNMKNPPrmeSyy |
| .part02 | 6000000 | 40f65e656fa3b8b931c1ac8c5ccb93da72784cd33eaa5c7efa15fc1ff5c8dcd1 | 1-prarmCcBkiH_Klwe5qpFl2KKnzfKQh7 |
| .part03 | 2216767 | 323fcd96e7726f75a92f90ab1542cc9b48ae97aa7f75d17d113f975bca1fe234 | 1JJMRJDOa_TsGzfXuGepsD1viSvvOZV57 |

**Verificación hecha:**
1. Se descargaron las 4 partes desde Drive.
2. El SHA-256 de cada parte coincide con la tabla.
3. Las partes concatenadas reproducen el SHA-256 del paquete.
4. Al extraerlo, los 64 archivos coinciden uno a uno con los originales (`diff` de los SHA-256).

## Reconstrucción (Linux/macOS)
```bash
cat cap01_fase_a2_completo.tar.gz.part0{0,1,2,3} > cap01_fase_a2_completo.tar.gz
sha256sum cap01_fase_a2_completo.tar.gz   # macOS: shasum -a 256 …  → debe dar 826162dd…9443
tar xzf cap01_fase_a2_completo.tar.gz
```
**Windows (PowerShell):**
```powershell
cmd /c copy /b cap01_fase_a2_completo.tar.gz.part00+cap01_fase_a2_completo.tar.gz.part01+cap01_fase_a2_completo.tar.gz.part02+cap01_fase_a2_completo.tar.gz.part03 cap01_fase_a2_completo.tar.gz
Get-FileHash cap01_fase_a2_completo.tar.gz -Algorithm SHA256
tar -xzf cap01_fase_a2_completo.tar.gz
```

## SHA-256 de cada archivo del paquete
```
84542e02509f58ecf6fe5e29945c27b218f98643604dcd50468878672c0c0a52  data/volumes/cs16_cabeza_esculpida_n128.json
ca16cf3608edd889e144e60bb15feec92ca9f6fbe4ffb9d0ca5acce1106ccbae  data/volumes/cs16_cabeza_esculpida_n128.npy
005d9b7f74bdfa937f80d2c4f6836cc3fde8e9254ea1cdf80e5175534e2f0404  data/volumes/cs16_cabeza_idavuelta_n128.json
8d60114d40737b3edd259d6bfa1ea8b975c7b88fb43751a645241c9158ff3253  data/volumes/cs16_cabeza_idavuelta_n128.npy
d818b9b541071726760713a13f0d6ac0e6b2848ef24dfc6d09484aab19423615  data/volumes/cs16_cabeza_refinada_n128.json
266d0469acccc85d162211b86ef0bb48091f22b60cff4a1a30a622e4bb240758  data/volumes/cs16_cabeza_refinada_n128.npy
afb50110df5934504fe39d02f49604ad30b08fd307f9c5917fceb4b28d366add  docs/studio/arquitectura/ARQUITECTURA_BIOVISUAL_MULTIESCALA.md
f2d7534ca8314d7d80856c12c5a0bc8e727668787957e83f34c4f14d498179ed  docs/studio/arquitectura/ESTRATEGIA_RENDER_HIBRIDO.md
9a12e91c6d1294b20b8d17d0228fc92d512823bbdce72de16406e0c9855a854d  docs/studio/arquitectura/GRAMATICA_VISUAL_MOLECULAR.md
69f114de146420408e1538c2f23ed083470f5833f4394ff6b01b4cc519b62e43  docs/studio/arquitectura/MODELO_ENTIDADES_BIOLOGICAS.md
058bead58cb73ed5569025b2dfeceda7605721810c2fb3714f4ef840b4b26b83  docs/studio/arquitectura/REQUISITOS_INMUNOLOGIA_FUTURA.md
c1e739119c7ef3e00d4d5450eb85015b446640a172dce0bc8b36080ce6a5cd7f  docs/studio/arquitectura/ROADMAP_CAPACIDADES_STUDIO.md
2883ad48920bb13a99ce0e34c82eccf6f338d49afa46b93b0002a14779811e02  docs/studio/arquitectura/SISTEMA_EXPRESION_CELULAR.md
42b544e4d9cc03afd25b129282b9364ce82c7a20550d282c66a88e07ca211fbe  docs/studio/fase_a2/CHANGELOG.md
42df69ba1d7cfb7c991a4f664fd8d090ec393f594a5047eab8682b340b59976f  docs/studio/fase_a2/HOJA_CONTACTO_A2_comparacion.png
ffc6b105715b68b04f06557b3f292c19251b241ff8633ff0ee7e3e3c91a195e0  docs/studio/fase_a2/fidelidad.json
8000854f47536fbbcfd49b666ffefdeeb96023685aed598c6bc12221b5bc2c7e  docs/studio/fase_a2/horneado_n128.json
62f2748091d23919cf02872daf1a2aa8b23d8bb077e8754e05c2b051453e5f38  docs/studio/fase_a2/metricas.json
b10d46f21f9bfda6375deeb643a9072a32b2d3e79e72e37a7526a3de9f8e5651  output/fase_a2/aclaraciones.json
1c5ca9d7a69c17e35e0541be64fb37c82927227caf82b73c77f727375a9d4473  output/fase_a2/comparacion/A_corte_sagital_A_t0_000.png
e91a4e70b3838c1c659490a4994e9587c7716ecaecc2d7be555fae5feef3f133  output/fase_a2/comparacion/A_corte_sagital_B0_t0_000.png
1b2b929d803ee7ab929bd554882665f23ef054ac0b196ddd453c90843330a857  output/fase_a2/comparacion/A_corte_sagital_B2_t0_000.png
4c3c24cd755a4598a48f0ad187683fe4faccc6193123f44e005af93ade8f0840  output/fase_a2/comparacion/A_detalle_nasolagrimal_A_t0_000.png
7232fa920aa19de7cd52165a76c1457f57d2080c8f7f6a6fa444ec5217548762  output/fase_a2/comparacion/A_detalle_nasolagrimal_B0_t0_000.png
6d84160158d3bb5df6c31b4fd4bee5816b3ba66d568a99326d7a4870bc98c542  output/fase_a2/comparacion/A_detalle_nasolagrimal_B2_t0_000.png
ea57e3931eed6b7aff1206518fb9e380377fc6703ce3aa61091ad6c9054c211d  output/fase_a2/comparacion/A_frontal_A_t0_000.png
8cfb3330b915a14509040b5ce3010f2e20dddc913d9825e53f0a78aa0743a355  output/fase_a2/comparacion/A_frontal_B0_t0_000.png
9050b1efc878a3a10f20ef0abf4d769dbd15a630a7d795f1585d4136b20fb851  output/fase_a2/comparacion/A_frontal_B2_t0_000.png
2bdd1a3e472385d2fecf654b958920aa3ad2fb7e9242b1c3c6614c1fc20f9bd0  output/fase_a2/comparacion/A_lateral_A_t0_000.png
251317cbdd1b9e4d5a4af0f1b0c83df3e216b2e9da04b6ab394c2ad20f7dcbde  output/fase_a2/comparacion/A_lateral_B0_t0_000.png
8f867f2af104f6cdac5d79f25bdb71307f1b2ec2417c7fce4637818da70c7ce8  output/fase_a2/comparacion/A_lateral_B2_t0_000.png
27d914be8a514bbce2bcbb2e32f54bfa2fbe740d43b19b194e427184aefb5709  output/fase_a2/comparacion/A_oblicua_A_t0_000.png
5c3d59402baf170a8be4518fd323e0f612691d99c7292a79175a5d697d283604  output/fase_a2/comparacion/A_oblicua_B0_t0_000.png
99159e43cd4485af66a6d20ff9291bb61ed568b7acdebbc16d303733c956db93  output/fase_a2/comparacion/A_oblicua_B2_t0_000.png
42df69ba1d7cfb7c991a4f664fd8d090ec393f594a5047eab8682b340b59976f  output/fase_a2/comparacion/HOJA_CONTACTO_CS16.png
8565abaca6712495229e9d17c5e6d7039d451bf5ca36f4ff10776c150d2c57ae  output/fase_a2/comparacion/N_corte_sagital_A_t0_000.png
2fa2ce65d179ddcd314e4f8f6b8c62b8e19cb7b287cb77b8cbe07008741f0c0e  output/fase_a2/comparacion/N_corte_sagital_B0_t0_000.png
7a9c8dd3e7a8ad513a9807058a19d4971bb76781824ae04ba1603e173ce736f2  output/fase_a2/comparacion/N_corte_sagital_B2_t0_000.png
d045f97a6566f13bfd8a0ff6ba5b98e5e53b42944c5b3715f533b55bd78a1c0f  output/fase_a2/comparacion/N_detalle_nasolagrimal_A_t0_000.png
eeb66bf816b27485fa1ec63569337e11dbd7a5c5d814050d34d114231a3c68b2  output/fase_a2/comparacion/N_detalle_nasolagrimal_B0_t0_000.png
a2c641f9b4e57ee1b1aff525a698e26e9677073c60741dc2b2fad2dacb6fcfe3  output/fase_a2/comparacion/N_detalle_nasolagrimal_B2_t0_000.png
caf0032af449a68115fb589a6573c513637b11291d1985eed800d44fea4d9360  output/fase_a2/comparacion/N_frontal_A_t0_000.png
f1021cd758dee68a9ffdf87966bd0c18334a50a932a813591644007b3a925d68  output/fase_a2/comparacion/N_frontal_B0_t0_000.png
7620e2c0dd1b0fef479f88b8656a26bf6146ebc01c283480ef43faa1a2ca87b2  output/fase_a2/comparacion/N_frontal_B2_t0_000.png
20fc04d78ed1f90ec987a349c4b78feac94b3fa7f213e6de442ee33ac1f3ab45  output/fase_a2/comparacion/N_lateral_A_t0_000.png
447b42acd37a5250261cab00a53e364e4cb7fb2a0fcf2bf6005a1bc9074f4e00  output/fase_a2/comparacion/N_lateral_B0_t0_000.png
67300e1163a61a266faaff74c2bcf6e73fb9249d9456b5304a4064f6fc82d53e  output/fase_a2/comparacion/N_lateral_B2_t0_000.png
47e9c593cb6c22dc2e1a24e40e881bcb6fe7c79315495c1db753213d781a1824  output/fase_a2/comparacion/N_oblicua_A_t0_000.png
2d6527a6f5e4928133e1b79723a98344bd0361ef5519b37b6375e4a26c3ed879  output/fase_a2/comparacion/N_oblicua_B0_t0_000.png
c156c347adf65c2b8daaddffa6c0818905c033686952f5067580e69861792c98  output/fase_a2/comparacion/N_oblicua_B2_t0_000.png
b1913512a4b472f657d02d090237996095e1d3941e0d0ba55d25fcdf9046c173  output/fase_a2/comparacion/stills.json
ffc6b105715b68b04f06557b3f292c19251b241ff8633ff0ee7e3e3c91a195e0  output/fase_a2/fidelidad.json
8474b4ede99adb186dbac0bb505981d0a8a3551a863db7bc6a097dc8d8f63acf  output/fase_a2/horneado/cabeza_cs16_v11_n128_cruda.obj
924ad3e968dd3e25f337a2b6271fef481e115d66c128580d10a26fdd27edf878  output/fase_a2/horneado/cabeza_cs16_v11_n128_esculpida.obj
5884d79599521b06364aad95bbadbb6cf2a170501f12ff776122864a6379fe56  output/fase_a2/horneado/cabeza_cs16_v11_n128_refinada.obj
8000854f47536fbbcfd49b666ffefdeeb96023685aed598c6bc12221b5bc2c7e  output/fase_a2/horneado/horneado_n128.json
b1d53a8a0800e445243156c68e722ae2bc5e69b987f8ab13e9bf8b328920afa5  output/fase_a2/hornear128.log
62f2748091d23919cf02872daf1a2aa8b23d8bb077e8754e05c2b051453e5f38  output/fase_a2/metricas.json
bb2e3e2a465c8988d9c8dd118bacd8899236d4b18088db9221a0a6b9ea906eea  output/fase_a2/stills_log.txt
```
(En la lista no aparece `output/fase_a2/aclaraciones.json` si se generó después del paquete.)

## Dependencias para regenerar (versiones usadas)
- Python 3.13.18
- numpy 2.5.3
- scipy 1.18.1 (`cKDTree`)
- scikit-image 0.26.0 (`marching_cubes`)
- moderngl 5.13.0 + glcontext 3.2.0 (OpenGL 3.3+; aquí Mesa llvmpipe con EGL)
- pillow 13.0.0
- pytest 9.1.1
- ffmpeg, solo para vídeo; no se usa aquí

No hace falta GPU, Blender ni ningún servicio externo.

## Orden de regeneración (determinista; verificado bit a bit)
```bash
git checkout 520b6d0
python3 scripts/fase_a2_hornear_cabeza.py output/fase_a2/horneado --n 128     # ~3,5 min: volúmenes ida y vuelta y refinada + OBJ
python3 scripts/fase_a2_esculpir_cabeza.py output/fase_a2/horneado            # ~1,5 min: volumen esculpido
python3 scripts/fase_a2_fidelidad.py cs16_cabeza_idavuelta_n128 cs16_cabeza_esculpida_n128
COLS=6 python3 scripts/fase_a_stills.py output/fase_a2/comparacion --ss 2 --plan plans/cine3d_fase_a/fase_a2_hibrido_cabeza.json
python3 scripts/fase_a3_aclaraciones.py output/fase_a2/aclaraciones.json
python3 -m pytest -q
```

## Estado remoto de Git
- **Commit `520b6d0`:** disponible en remoto (`git ls-remote`: refs/heads/ccr-2fb3f87a-pvsg8a-fase-a2).
- **Etiquetas `fase-a-v1.0`, `fase-a1-v1.1` y `fase-a2-prototipo`:** **NO están en remoto.**
  - El proxy de este entorno rechaza las etiquetas con HTTP 403, tanto por `git push` como por la API.
  - Existen en local y en el historial.
- **Para publicarlas desde tu equipo** (con acceso al repositorio):
```bash
git fetch origin ccr-2fb3f87a-pvsg8a-fase-a ccr-2fb3f87a-pvsg8a-fase-a2
git tag fase-a-v1.0      1c66a8f60d6f50971454d5784a96ae49bd65e7ca
git tag fase-a1-v1.1     732670255a2fd2a9a7e5df85a11aadb57a4aa626
git tag fase-a2-prototipo 520b6d037c78a7a1182057c39c922e824474df78
git push origin fase-a-v1.0 fase-a1-v1.1 fase-a2-prototipo
git ls-remote --tags origin          # comprobar
```
- **Alternativa en la web de GitHub:** Releases → «Draft a new release» → «Choose a tag», escribir el nombre y elegir como destino el commit indicado (la rama correspondiente).
