# Modelo de entidades biológicas y sistema de estados — v0.1 (propuesta)

## 1. Estado actual
- **Entidades** (`library.ENTITIES`): función de construcción + `scale` + `params` + `anchors` + `source` + `fidelity` (+ `version` en los maestros).
  - No tienen identidad biológica, especie ni estados.
- **Instancias:** tipos fijos (`sdf.KINDS`: pgc, mesen, epi, rbc, receptor, ligand, phosphate, generic, pgc_c1) con 4 parámetros de estado codificados en `uI2` (mot, div, apo, state).
  - Su significado es distinto en cada tipo.
- **Mecanismos:** devuelven posiciones y estados en cada instante; el estado no persiste ni se comparte.

## 2. Limitaciones verificadas
1. Añadir una célula nueva exige tocar el sombreador (`INSTANCE_FN`), el compilador y la biblioteca: tres archivos.
2. «Activación» solo puede ser un número (`state`); no cambia receptores ni interacciones.
3. No hay un registro común de tipos celulares ni de moléculas. La C-1 y la CGP original son tipos separados.

## 3. Modelo propuesto: registro declarativo en tres niveles

```yaml
# data/biovisual/entidades/cgp_humana.yaml (ejemplo de diseño; NO implementado)
id: cell.pgc.human
clase: celula
identidad: {tipo: "célula germinal primordial", especie: "Homo sapiens", ontologia: "CL:0000670 ⚑ verificar"}
escala: celular
representaciones:
  glifo: {kind: pgc}             # instancia actual (compatibilidad)
  detallada: {kind: pgc_c1}      # Fase A.1
estados:                         # variables con dominio cerrado
  morfologia: {tipo: enum, valores: [reposo, migracion, apoptosis], defecto: reposo}
  activacion: {tipo: enum, valores: [basal, activada], defecto: basal}
  receptores: {tipo: mapa, clave: molecula, valor: densidad_cualitativa}   # ver SISTEMA_EXPRESION
  compartimento: {tipo: ref, dominio: anatomia}                          # p. ej. "mesenterio_dorsal"
representacion_de_estados:       # estado → cambio geométrico (no solo de color)
  morfologia.migracion: {mot: 1.0}
  morfologia.apoptosis: {apo: 1.0}
evidencia: [ref a declaraciones de studio/evidence.py, por estado]
```

**Niveles:**
1. **Registro de tipos** (YAML o JSON validado): anatomía, células, orgánulos, moléculas y genoma. Se extiende añadiendo archivos, no código, siempre que use representaciones existentes.
2. **Representaciones geométricas** (código, pocas y reutilizables):
   - forma celular paramétrica (un sombreador con parámetros: polarización, protrusiones, núcleo, gránulos);
   - receptor por dominios;
   - ligando dímero;
   - complejo;
   - vesícula;
   - hebra (ADN y ARN).
   Las listas de células y moléculas del director (neutrófilo, linfocito T, mastocito…) se cubren **como datos sobre estas pocas representaciones**, no con un sombreador por célula.
3. **Mecanismos dirigidos por estados:** en lugar de calcular posiciones, un mecanismo emite **transiciones de estado** sobre la línea de tiempo, por ejemplo `t=2,0: receptor KIT#3 → dimerizado`. La capa de representación traduce cada estado a geometría. Las posiciones siguen siendo deterministas (semilla fija).

## 4. Animación por estados frente a simulación
- **Animación pedagógica dirigida por estados (la nuestra):** secuencia de estados discretos con interpolación visual. Es defendible si cada estado y cada transición tienen evidencia. **No** predice cantidades.
- **Simulación cuantitativa validada:** dinámica molecular, cinética química, mecánica celular. **No** es el objetivo. Si un plano usa datos cuantitativos (velocidad de migración, cinética), se declaran unidades y fuente, y el plano lo rotula.
- El validador impedirá que un mecanismo dirigido por estados se declare con el registro de un dato cuantitativo que no posee: la misma regla de sobrecerteza, aplicada por componente.

## 5. Variables de estado contempladas
Identidad, especie, tipo celular, compartimento, activación, diferenciación, localización subcelular, perfil de expresión (ver documento propio), densidad de receptores, fosforilación, conformación, unión a ligandos, internalización, secreción, degradación, proliferación, migración y apoptosis.

Cada una con:
- **dominio cerrado** (enum o cualitativa) o **cuantitativo con unidades**;
- su **representación geométrica**: p. ej. activación de un neutrófilo → forma polarizada, pseudópodos y gránulos hacia la membrana. **Nunca solo color.**

## 6. Compatibilidad
- Las instancias actuales son la representación «glifo» de los nuevos tipos.
- Los mecanismos actuales siguen funcionando: el modelo de estados es una capa nueva que **genera** su salida.

## 7. Riesgos
- Sobreingeniería antes de tener casos reales. Mitigación: implementar solo con el primer mecanismo que lo necesite (BMP → SMAD, Fase B).

## 8. Fases y aceptación
1. **Esquema y validador del registro**, con 3 tipos: CGP, célula mesenquimal y receptor KIT. Aceptación: reproducen exactamente las escenas actuales.
2. **Forma celular paramétrica única** que sustituya a `pgc` y `pgc_c1` sin cambiar sus imágenes doradas.
3. **Mecanismo dirigido por estados para BMP4 → BMPR → SMAD1/5** (cuando se autorice la Fase B). Aceptación: el mismo mecanismo sirve para TGF-β → SMAD2/3 cambiando solo datos.
