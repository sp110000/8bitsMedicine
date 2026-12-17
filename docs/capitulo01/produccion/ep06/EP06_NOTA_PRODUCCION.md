# EP06 «Anatomía de la migración» — nota de producción

**Estado:** producción 3D completa · pendiente de aprobación final de dirección.
- Narración canónica V4.1.1 sin cambios (`plans/ep06/ep06_narracion.json`), con la voz A.

**Ficha técnica**
- Duración total: 163,5 s.
- Formato: 1080×1920, 24 fps, H.264 + AAC a 48 kHz.
- Estructura: apertura de 13 s + 8 planos 3D (142,5 s) + créditos y cierre.

## Planos (todos geometría 3D; el 2D solo se usa para rótulos y subtítulos)
| Plano | Contenido | Recursos |
|---|---|---|
| E1 | Embrión de 3 a 6 semanas: estadios 10 → 12 → 14 → 16 | 10: procedural BySP · 12–16: reconstrucción NIH 3D (CC BY 4.0, reparación r3) |
| E2 | Saco vitelino; CGP en su pared junto a la base del alantoides (aprox. CS11) | `embryo_carnegie` con alantoides y CGP en el saco (nuevo) |
| E3 | Plegamiento CS9 → 12; intestino primitivo e intestino posterior con CGP | `embryo_carnegie` con intestino y CGP en el intestino (nuevo), transparencia |
| E4 | Corte transversal celular aprox. T10, CS16; rótulos al ritmo de la voz | `trunk_cross_section` celular + `epi_tubo` |
| E5 | CGP a 4,5 semanas (intestino y mesenterio) frente a 5,5 semanas (crestas) | Mamsen et al. 2012; posiciones ilustrativas |
| E6 | Ruta migratoria como línea de luz | material `ruta_luz` (convención declarada en pantalla) |
| E7 | Línea media resaltada | material `ruta_luz` |
| E8 | Transición de escala: del corte a una CGP en el epitelio del intestino posterior | corte celular → `pgc_microenvironment` |

## Sonido
- Voz A.
- Música de identidad BySP: `ep00_musica`.
- Efectos originales y procedurales: `scripts/ep06_sonido.py` (lecho, transiciones, barrido, pulsos de la ruta y descenso de escala). Convención: no es sonido real.
- Mezcla: −15,9 LUFS integrados; pico −1,5 dBFS; LRA 5,8 LU.

## Render
- Kaggle 2×T4, perfil 0,75.
- Primera pasada: E1 53 s · E2 64 s · E3 120 s · E4 637 s · E5 276 s · E6 346 s · E7 107 s · E8 112 s.
- Segunda pasada de E4, E5, E6 y E8 tras el control visual: 1342 s.
- Gasto adicional: 0.

## Controles realizados
- **Científico:**
  - edades presentadas como estimaciones;
  - hipótesis y convenciones rotuladas (colores, línea de luz, CGP ilustrativas);
  - atribución CC BY en los créditos;
  - textos del guion intactos.
- **Visual:**
  - hoja de contacto;
  - corrección del color del endodermo (antes se confundía con las CGP) y del encuadre de E5.
- **Narrativo:** la voz cabe en cada plano (lo comprueba el montaje) y hay 23 subtítulos sincronizados.
- **Técnico:** códecs, sonoridad y duración comprobados.

## Limitaciones declaradas
- E1, estadio 10: modelo procedural, menos detallado que las reconstrucciones 12–16. La bóveda craneal de las mallas es casi plana, porque así viene en la fuente.
- E2–E3: embrión procedural esquemático; el plegamiento se muestra por estadios sucesivos, no como una deformación continua.
- Corte celular:
  - sin eritroblastos en los vasos;
  - túbulos mesonéfricos demasiado regulares;
  - cavidad celómica con paredes planas;
  - relieve celular exagerado (6 µm).
- El máster «limpio» (sin rótulos) es, por ahora, la versión rotulada: los rótulos se dibujan en la GPU durante el render. Para otros idiomas hará falta renderizar sin rótulos.
