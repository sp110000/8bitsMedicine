# Licencias de componentes nuevos en V8.1

| Componente | Uso | Licencia | ¿Se distribuye con el estudio? |
|---|---|---|---|
| ModernGL | contexto OpenGL y shaders del motor 3D | MIT | dependencia pip |
| Mesa (llvmpipe, EGL) | OpenGL por CPU cuando no hay GPU | MIT (Mesa) | paquete del sistema (`libegl1`) |
| scikit-image | marching cubes (`export_mesh`) | BSD-3-Clause | dependencia pip |
| Blender `bpy` | **sólo** comparativa y verificación de mallas exportadas | GPL-3.0-or-later | **no**: opcional, el usuario lo instala si quiere |
| Fuentes DejaVu | rótulos | Bitstream Vera / DejaVu (libre) | del sistema |
| Cormorant Garamond SemiBold (`studio/brand/assets/`) | marca 8bitsMedicine Studios | SIL OFL 1.1 (archivo original de CatharsisFonts/Cormorant, licencia incluida) | sí |
| Instrument Sans SemiBold (`studio/brand/assets/`) | «historiasclinicas.net», tipografía del ERP | SIL OFL 1.1 (licencia incluida) | sí |
| Logotipo de historiasclinicas.net (`studio/brand/assets/`) | marca de agua y cierre | propiedad de su titular (© Santiago Polo Ballesteros); uso autorizado por él en 8bitsMedicine. No es libre: no reutilizar fuera de 8bitsMedicine | sí, sin modificar |
| Geometría anatómica (`studio/cine3d/library.py`) | embrión CS13, amnios, saco vitelino, tejidos, moléculas | propia del proyecto (mismo licenciamiento que el repositorio) | sí |
| Recursos importados (`data/assets3d/*.json`) | ninguno incluido todavía | sólo CC0-1.0, PD, CC-BY-4.0, CC-BY-SA-4.0, MIT, Apache-2.0 o propia; fuente obligatoria (el validador rechaza el resto) | — |

No se usa ningún servicio de pago, API de generación ni crédito externo. Las referencias científicas del plan de
ejemplo están marcadas `verified: false` hasta que el médico responsable las revise.
