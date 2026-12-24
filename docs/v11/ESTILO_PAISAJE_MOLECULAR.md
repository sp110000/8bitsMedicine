# Estilo «paisaje molecular» — células con detalle molecular

**Petición (dirección científica, 2026-12-16):** que las células del universo BySP se vean con el nivel de detalle
de tres capturas de referencia (publicaciones de Instagram de divulgación científica): interiores celulares
abarrotados de macromoléculas, membranas en sección, orgánulos abiertos.

## Qué muestran las referencias (análisis, sin copiarlas)

- **Escala mesoscópica** (decenas a cientos de nanómetros): cada «grano» es una proteína o un complejo.
- **Abarrotamiento**: el citoplasma no es un líquido vacío; las macromoléculas ocupan del orden del 20–30 % del
  volumen (≈ 200–300 mg/ml).
- **Membranas en sección** como bandas de color crema con proteínas integrales; mitocondria con crestas; retículo
  endoplasmático con ribosomas; jaulas de clatrina (poliedros amarillos); microtúbulos (tubos huecos);
  filamentos; envoltura nuclear con poros y cromatina.
- **Color convencional**: la propia segunda referencia lo dice: los colores no son los reales; se añaden para
  distinguir estructuras. A esta escala, por debajo de la longitud de onda de la luz visible, no hay «color»
  fotográfico.

**Decisión de estilo.** «Hiperrealista» significa aquí **fidelidad estructural**: tamaños, densidades,
formas y disposición verosímiles. El color es convencional y se declara en pantalla con la leyenda
«colores convencionales», igual que hacemos con los tiempos ralentizados.

**Derechos.** Las capturas son obras de terceros. Se usaron sólo como guía de estilo: no están en el
repositorio y no se reproduce su composición, su encuadre ni su paleta exacta. Alguna podría corresponder
a una ilustración científica conocida (no verificado); por eso no se copia nada.

## Implementación (V11)

| Pieza | Dónde | Qué hace |
|---|---|---|
| `molfield` | `studio/render/scenegen.py` | Campo de macromoléculas por repetición de dominio con hash: una molécula por celda, arquetipos (globular, complejo de 4 subunidades, fibroso, ribosoma de dos subunidades), paleta por instancia, rejilla girada según la semilla (sin filas visibles), máscaras analíticas sobre el **centro** de cada molécula (dentro, fuera o banda de membrana): ninguna queda cortada. |
| Cota de trazado | ídem | Cada molécula cabe en su celda con un margen del 10 %. Así, «distancia a la cara + margen» es una cota válida y el trazador no se arrastra por las caras de 15 rejillas superpuestas. Fuera de cada región, la salida temprana devuelve la distancia a la región. |
| `actin` | ídem | Filamento de actina como hélice de subunidades (subida 2,75 nm, giro −166,6°). |
| Mundo `cell_landscape` | `studio/worlds/cell_landscape.py` | Lámina de ≈ 150 nm a través de una región de célula eucariota: membrana plasmática con proteínas integrales y glicocáliz, corteza de actina (filamentos colocados sin atravesar orgánulos), vesícula con jaula de clatrina de 60 vértices (arista ≈ 18 nm), mitocondria (doble membrana, crestas, proteínas de la membrana interna y matriz), RE rugoso (cisternas con ribosomas en la cara citosólica y contenido luminal), dos microtúbulos con la red 13-PF desde PDB 4HNA, vesículas, envoltura nuclear doble con poros y cromatina, citosol en tres escalas. |
| Materiales `mol_*` | `data/materials/bio_pbr.json` y `studio/cine3d/looks.py` | 14 materiales con `basis: "convention"` y nota «color convencional». |
| Prueba EST-01 | `projects/bysp/estilo/paisaje_molecular_celula.shot.json` | Tres fotogramas a 1080×1920 ss2 (`output/v11/estilo/`): vista general (≈ 0,9 × 1,6 µm), primer plano de mitocondria y microtúbulo, y membrana plasmática con corteza de actina y vesícula recubierta de clatrina. Cada uno en versión con rótulos y `_limpio`. |

Tamaños usados (del orden real): bicapa ≈ 4,6 nm; ribosoma ≈ 25–30 nm; proteínas solubles 4–18 nm;
microtúbulo 25 nm; actina ≈ 7 nm; espacio perinuclear ≈ 35 nm; poro nuclear ≈ 100–120 nm; lumen del RE ≈ 30 nm.
Fuentes: Goodsell, *The Machinery of Life* (convención de paisaje molecular); Milo y Phillips, *Cell Biology by the
Numbers* (tamaños y concentraciones); Fotin *et al.* 2004 (clatrina); Holmes *et al.* 1990 (actina).

## Mediciones (fotogramas finales, 1080×1920 ss2, CPU sin GPU, con otro render a la vez)

| Encuadre | Anchura visible | s/fotograma | Compilación del shader |
|---|---|---|---|
| Vista general | ≈ 0,9 µm × 1,6 µm | 134 | 53 s (primera compilación del proceso, llvmpipe) |
| Primer plano (mitocondria + microtúbulo) | ≈ 270 nm × 490 nm | 43 | ≈ 3 s (caché) |
| Membrana (corteza de actina + clatrina) | ≈ 250 nm × 450 nm | 46 | ≈ 4 s (caché) |

Un plano animado de 8 s a 24 fps costaría en esta máquina ≈ 2,3–7 h según el encuadre: sirve para fotogramas
clave y planos cortos; para series hace falta GPU (Colab gratuito) o calidad *draft*.

## Límites honestos

1. Las proteínas solubles son **arquetipos genéricos**, no estructuras concretas. Sólo la tubulina procede de PDB.
2. La composición es **ilustrativa**: no es una región reconstruida a partir de crio-tomografía.
3. Por ahora la escena es estática (sin difusión browniana) y faltan el aparato de Golgi, los peroxisomas y el
   glucógeno.
4. Es el motor SDF en CPU: no tiene iluminación global; la oclusión ambiental está ajustada a la escala de una proteína.

## Siguientes pasos propuestos

1. **Especies reales** para las moléculas más abundantes: ribosoma 80S, proteasoma, chaperoninas y enzimas
   glucolíticas, desde PDB/EMDB con licencia registrada. Hay que ampliar el límite actual de 6 activos
   moleculares por escena con un atlas de texturas.
2. **Movimiento**: difusión browniana por molécula (hash temporal) y transporte dirigido sobre los microtúbulos,
   reutilizando el mundo de la kinesina.
3. **Continuidad de escala** para el universo: plano de la célula (µm) → acercamiento → paisaje molecular (nm)
   dentro de la misma célula. Por ejemplo, el interior de la CGP de EP06, con orgánulos y densidades coherentes
   entre escalas.
4. **Perfil MASTER** (Cycles) para los fotogramas de máxima calidad, con iluminación global.
5. **Revisión por dirección científica** de la composición y de la convención de colores antes de usarlo en series.
