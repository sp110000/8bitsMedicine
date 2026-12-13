# BySP | VideoScope Films · Protocolo permanente de producción académica y cinematográfica
Dirección, 2026-12-13. Obligatorio para todas las series, asignaturas, capítulos y episodios (excepto los prólogos de
capítulo en el punto 1-b). Complementa: `docs/norma_narrativa.md`, `docs/NORMA_OBJETIVOS_APRENDIZAJE.md`,
`docs/MARCA.md` y la identidad recogida en `studio/brand/brand.json`.

## 1. Fases y puertas de aprobación (en este orden)
a. **Revisión académica exhaustiva** del tema, de nivel universitario de Medicina, independiente de la duración del episodio:
   definiciones y fundamentos; contexto embriológico y cronológico; anatomía, histología y biología celular;
   mecanismos moleculares y genéticos; correlaciones clínicas; hechos demostrados, controversias e incertidumbres;
   tipo de evidencia (humana, animal, experimental in vitro, inferencia); bibliografía verificable (Langman, Larsen,
   literatura primaria). Nunca referencias inventadas ni lecturas simuladas: cada fuente declara qué se leyó realmente.
b. **Objetivos de aprendizaje del Short** (Bloom revisada) según `docs/NORMA_OBJETIVOS_APRENDIZAJE.md`.
c. **Propuesta preliminar de contenidos visuales.**
d. ⟶ **Aprobación académica de la dirección.** Sin ella no se redacta la narración definitiva ni se renderiza.
e. Guion definitivo + **matriz de correspondencia audiovisual** (punto 3) ⟶ aprobación.
f. Producción: pruebas de escena ⟶ aprobación ⟶ montaje ⟶ entrega.

## 2. Riqueza cinematográfica
- Más escenas y planos que el EP00; los procesos se **visualizan**, no solo se narran sobre un modelo.
- Cuando corresponda: perspectivas anatómicas diversas; transiciones entre escalas (embrionaria → celular →
  subcelular → molecular); cortes y revelaciones progresivas; orgánulos, membranas, receptores, proteínas, genes y
  moléculas pertinentes; interacciones dinámicas; cambios morfológicos y temporales; comparaciones entre estructuras y
  estados; movimientos de cámara con intención pedagógica.
- Prohibido: elementos decorativos sin significado científico y estructuras inventadas.

## 3. Correspondencia audiovisual
- Cada frase de la narración tiene una representación visual pertinente. Matriz obligatoria por frase: fragmento ·
  concepto · escena/plano · elementos visuales · acción biológica · movimiento de cámara · duración · fuente.
- No se mantiene la misma composición durante mecanismos distintos.
- Anotaciones: sólo con modelo y cámara estabilizados (pausa 0,3-0,6 s, aparición secuencial), pequeñas, ordenadas,
  legibles y estables (implementado: `reposo` en el plan, `studio/cine3d/director.py`).

## 4. Identidad permanente e internacionalización
- Catálogo producido primero en español. Tras completar y publicar el catálogo original: inglés, italiano, francés y
  portugués. **No se inician traducciones ni nueva infraestructura hasta entonces.**
- Obligatorio desde ahora:
  - Másteres limpios, sin textos ni marcas incrustadas.
  - Capas independientes: narración, música, efectos, subtítulos, anotaciones, títulos académicos, capas corporativas.
  - Elementos lingüísticos parametrizados (rótulos, leyendas, títulos y textos en planes/archivos de idioma, no en código).
  - Modelos biológicos, cámaras, animaciones y mecanismos conservados y reutilizables en cualquier idioma.
  - Sincronización reajustable a la duración de cada narración.
  - Misma identidad cinematográfica, música original, logotipos y marcas en todos los idiomas.
  - Conservación de guiones académicos, referencias y registros de producción.
  - Traducciones futuras con terminología médica y científica propia de cada idioma.
- La identidad BySP | VideoScope Films + historiasclinicas.net es invariable internacionalmente.
