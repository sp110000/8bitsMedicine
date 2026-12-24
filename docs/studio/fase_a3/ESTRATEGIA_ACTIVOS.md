# Estrategia de adquisición y generación de activos — Fase A.3

**Principio:** cada activo entra por **una de tres vías** y queda registrado con procedencia, licencia, especie, estadio y validación. El estudio no depende de que una sola persona esculpa todo.

## 1. Las tres vías y su reparto

| Tipo de activo | Vía preferente | Motivo |
|---|---|---|
| Morfología externa de un embrión en un estadio concreto | **A. Activo científico** (malla o segmentación con licencia abierta) → canal `volumes` | La forma real no se inventa; la geometría procedural nunca alcanzará la fidelidad de una segmentación |
| Órganos adultos | A. BodyParts3D (CC BY), con atribución | Abierta y verificada |
| Moléculas | A. PDB (CC0) o AlphaFold DB (CC BY 4.0) → superficie horneada; o glifo o dominios (B) | Ver la gramática molecular |
| Vasos y conductos ramificados | **B. Procedural**: árbol de `chain` (ya existe: cápsulas con radio variable) generado por crecimiento o L-sistema con reglas de calibre | Muchos episodios; la topología es genérica |
| Epitelios y tejidos celulares | B. `tissue_block`, `lattice`, poblaciones instanciadas (ya existen); teselación de Voronoi | Reutilización masiva |
| Membranas y láminas | B. `slab` y superficies paramétricas desplazadas | — |
| Orgánulos | B. Primitivas paramétricas: mitocondria (cápsula con crestas por repetición de dominio), RE (láminas plegadas), vesículas | Esquemáticos y rotulados |
| Fibras (colágeno, actina) | B. Haces de `chain` con torsión | — |
| Complejos moleculares simplificados | B. Dominios (cápsulas y elipsoides con proporciones de la fuente) | — |
| Deformaciones biológicas | B. Operadores de dominio (`beat`, ya existe), torsión, flexión a lo largo de una curva, desplazamiento por ruido acotado | — |
| Estructuras singulares con valor narrativo (la cabeza CS16 si no hay malla abierta; la C-1 hero) | **C. Modelado especializado** (Blender) | Necesita juicio anatómico |

## 2. Generación procedural: más allá de esferas
- **Primitivas existentes en `sdf.py`:** `sphere`, `ellipsoid`, `capsule`, `cone`, `torus`, `box`, `chain` (barridos de radio variable), `lattice`, `slab`, `volume`.
- **Operadores existentes:** unión, intersección y resta suaves, `nest` y `beat`.
- **Propuestas, sin implementar, con coste estimado:**
  1. **Barrido de perfil sobre una curva** (sección elíptica variable). Generaliza `chain` para tubos aplanados (tubo cardíaco, intestino). Unos 1-2 días.
  2. **Árbol ramificado** generado en Python como una lista de `chain`, con reglas de calibre (Murray como convención, rotulada). Unos 2 días. Limitación: los nodos cuentan contra `LIMIT_NODES = 600`. Para árboles grandes, hornear a volumen (canal A.2).
  3. **Superficies desplazadas por campos de datos**, por ejemplo un perfil anatómico medido sobre fotografías publicadas, usado **solo como referencia de consulta**.
  4. **Voronoi o celdas** para epitelios, como instancias o como volumen horneado.
- **Regla:** nada procedural se rotula como «observado». Su evidencia es la de la convención o la de la fuente que fija sus proporciones (`evidence.component`, `kind="morfologica"` o `"convencion"`).

## 3. Blender: flujo reproducible propuesto (Blender es libre, GPL)

```
Studio (SDF v1.1) ──hornear──▶ OBJ (scripts/fase_a2_hornear_cabeza.py)            [automático]
      │                                     │
      │                       Blender: escultura guiada por referencias            [HUMANO: artista + validación médica]
      │                       (multires/sculpt; referencias en capa de imagen)
      │                                     │
      │                       exportar OBJ + ficha (autor, fecha, refs, licencia)   [automático: script bpy]
      ▼                                     ▼
 volumes.mesh_to_sdf  ◀──────────── OBJ esculpido                                    [automático]
      │
 Registro (licencia, SHA-256) → plano de prueba A/B → validación del director
```

**Qué se automatiza con Python (Blender `bpy` y Studio):**
- importar y exportar;
- escala en mm;
- orientación y anclas;
- decimación y remallado;
- comprobación de que la malla es cerrada (manifold);
- horneado;
- métricas (silueta, distancias);
- láminas de comparación.

**Qué requiere a una persona:**
- decidir la forma anatómica (artista con referencias);
- validar el resultado (dirección médica).
**Santiago valida; no tiene por qué esculpir.** Lo razonable es contratar o colaborar con un escultor anatómico por activo singular, o usar mallas abiertas cuando existan (vía A).

**Requisito técnico:** Blender **no** está instalado en este contenedor (`which blender` vacío). El flujo puede ejecutarse en tu equipo; los scripts `bpy` se entregarían en el repositorio.

## 4. Decisión de producción recomendada para el embrión CS16
1. **Primero, la vía A:** evaluar la malla NIH 3D CS16 (CC BY 4.0) tras tu autorización de descarga.
2. **Si es adecuada:**
   - importar con `mesh_to_sdf`;
   - conservar las estructuras internas y los materiales analíticos de v1.1 (corazón, tubo neural, gónadas) como capas SDF;
   - validación médica.
3. **Si no lo es:** una sola iteración de escultura humana sobre el OBJ v1.1 exportado, con las referencias verificadas de la Fase A.1. Después, **congelar** la versión y producir.
4. **No más escultura procedural por script.** En la Fase A.2 se demostró que no aporta anatomía.
