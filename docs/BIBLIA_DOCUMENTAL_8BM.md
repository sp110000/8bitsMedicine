# Biblia documental · 8bitsMedicine Studios

Versión 1 · 2026-12-11 · establecida por la revisión editorial del director. Se aplica a **todas las asignaturas y capítulos**, presentes y futuros.

## 1. Qué producimos
Producimos documentales médicos universitarios serializados en episodios verticales (9:16). Cada capítulo es **una sola obra documental continua**, científicamente rigurosa, dividida en episodios consecutivos para distribuirla en YouTube Shorts. No es una colección de videos independientes. Quien vea los episodios en orden debe sentir que ha visto un documental completo; quien vea uno suelto debe poder entenderlo.

Orden de prioridades (Prompt Maestro, Parte I): exactitud > rigor > fidelidad > pedagogía > cine > dinamismo > retención > eficiencia. El rigor prevalece sobre la viralidad.

## 2. Jerarquía oficial
```
8bitsMedicine Studios
└── Asignatura (p. ej., Embriología médica)
    └── Capítulo NN: <tema>
        └── Episodios 00 … N (el 00 es el prólogo)
```
- Públicamente siempre se dice **«Episodio»**. Los identificadores técnicos (MC00–MC15, EP00–EP15) son internos y solo sirven para la trazabilidad.
- **Prohibido** dividir un capítulo en «Mundos», niveles, temporadas o cualquier estructura que parezca una obra aparte dentro del documental. Esto rige en guiones, títulos, subtítulos, rótulos, storyboards, interfaces, documentación editorial, registros de continuidad y prompts maestros. *(Nota técnica: `cine/worlds.py` usa la palabra «mundo» para designar la geometría de una escena en el motor; es nomenclatura de código, no editorial, y no aparece en pantalla.)*
- Para trabajar se pueden usar **momentos narrativos** o **bloques temáticos** (en el capítulo 01: Apertura, Identidad, Viaje, Memoria, Clínica, Cierre). Son internos, nunca aparecen en pantalla y **no son periodos cronológicos**: procesos como la migración, la proliferación y la reprogramación epigenética pueden ser simultáneos.

## 3. Títulos
Formato fijo: **`<Nombre del capítulo> (NN/TT) — <Título académico del episodio>`**. Ejemplo: *Células germinales primordiales (03/15) — El origen celular*.
- No se usan titulares sensacionalistas. La optimización de descripciones, miniaturas y metadatos se hace después, por separado (VideoScope), sin tocar el título académico.

## 4. Escritura del guion
1. Primero se escribe **un guion maestro continuo** del capítulo; después se divide en episodios.
2. Cada episodio debe entenderse por sí solo: su primera frase sitúa al espectador sin necesitar el anterior. Al mismo tiempo debe continuar semánticamente la última frase del episodio anterior.
3. Están prohibidos los saludos, las presentaciones del canal, las recapitulaciones largas, las despedidas, los «en el próximo video» y los «suscríbete».
4. El cierre de un episodio es un **gancho de contenido**: una pregunta o un umbral científico, nunca un anuncio.
5. Los mecanismos ya explicados se citan con una sola frase de anclaje («el receptor KIT que ya identificamos»), no se vuelven a explicar.
6. Ritmo: la narración la fija la voz oficial (≈119 palabras/min con 8BM Voice V1). El límite de cada episodio es de 3 min; el capítulo dura lo que exija el contenido, sin recortar profundidad para cumplir un total.
7. El **prólogo (00)** es cinematográfico y científico: plantea el misterio, el tipo de evidencia y lo que está en juego. **No lee el índice.**
8. El **episodio final** cierra el documental: síntesis que conserva los niveles de evidencia, autoevaluación integrada con tono sobrio (sin estética de concurso) y una frase de cierre. El banco completo de preguntas va en un documento complementario.

## 5. Control científico (inviolable)
- Se distinguen siempre: embrión o tejido humano (H), modelo celular humano (H-iv), ratón (M), otras especies (O) y primate no humano (PNH).
- Ningún resumen, transición o síntesis puede convertir en «demostrado en humanos» lo que solo se ha demostrado en modelos animales o celulares. Las síntesis llevan marcadores como «según los modelos» o «en células humanas en cultivo».
- Categorías editoriales: hecho · causal en el modelo · asociación · hipótesis · desconocido.
- Expresar un marcador ≠ tener una función (por ejemplo, OCT4/NANOG ≠ pluripotencia funcional).
- No se inventan referencias, ediciones, páginas, DOI ni PMID. No se cita lo que no se ha leído. Verificar un DOI no equivale a leer el artículo.
- Lo que depende de libros de texto no consultados se marca con ⚑ y no se presenta como verificado.

## 6. Continuidad visual
- Hay un único universo visual por capítulo: los mismos **modelos maestros** (embrión, disco, célula protagonista, ADN, figura clínica), que envejecen de forma anatómicamente correcta.
- Cada corte entre episodios se diseña en una **matriz de continuidad** con estos campos: frases de salida y entrada, estados visuales, estadio, escala, cámara, identidad de los modelos, luz, paleta, movimiento biológico, sonido y rótulos.
- **No se fuerza una continuidad cronológica falsa.** Cuando hay que retroceder para explicar un proceso simultáneo, el retroceso se declara con narración y rótulo de semana.
- El código de color es estable dentro de una asignatura: un color para la célula protagonista, otro para las señales y otro para la patología.

## 7. Identidad sonora
- Hay una sola voz oficial: **8BM Voice V1** (voz A, Qwen3-TTS Base con referencia fija; véase `docs/VOZ_8BM.md`). Cambiar de voz o de motor requiere autorización expresa del director.
- La personalidad, el timbre, la velocidad, la prosodia y el tratamiento acústico son idénticos en todo el capítulo (−16 LUFS, sin efectos).
- El capítulo debe sonar como una sola grabación: los episodios contiguos mantienen el mismo ambiente sonoro y la voz entra sin pausas largas.
- Las pronunciaciones se validan término a término en la revisión del guion (`docs/DICCIONARIO_FONETICO.md`).

## 8. Doble formato
Cada capítulo existe en dos versiones que salen de los mismos planos maestros (véase la propuesta de ensamblaje del capítulo 01):
- **A. Episodios verticales** para Shorts, con identidad 8BM animada, título y cierre corporativo de 1,8 s.
- **B. Documental completo**, ensamblado sin cartelas repetidas ni cierres intermedios.

El contenido biológico se renderiza **una sola vez**; todo lo propio de la distribución va en capas superpuestas no destructivas.

## 9. Entregables por capítulo (preproducción)
1. Auditoría científica.
2. Guion documental maestro.
3. Guiones por episodio (14 campos).
4. Matriz de continuidad.
5. Propuesta de identidad visual y narrativa.
6. Propuesta de ensamblaje.
7. Banco de preguntas.
8. Registro de cambios.

Cada entregable se versiona en GitHub y en Drive con verificación SHA-256. Las versiones anteriores se conservan intactas.

## Regla permanente · Contraste bibliográfico y curricular (desde 2026-12-11)
1. Todo capítulo se contrasta, afirmación por afirmación, con los libros de texto de referencia de la asignatura, con investigaciones originales y con fuentes oficiales y de consenso. Se clasifica cada afirmación como confirmada, compatible no desarrollada, ampliada, contradictoria, imprecisa o no verificable.
2. El libro es la referencia curricular, anatómica y conceptual. Los artículos actualizan. Los consensos fijan la nomenclatura. Ninguna fuente tiene prioridad automática: se ponderan la fecha, el modelo experimental y la calidad.
3. Se cita con edición, año, ISBN y página impresa (o capítulo y sección si el libro no tiene paginación impresa). Se distingue página impresa de página del PDF. Nunca se cita lo que no se ha leído.
4. No se reproducen textos ni ilustraciones de los libros: las figuras de Studio son originales.
5. **Correspondencia de certeza en la animación.**
   - Hecho: trazo nítido.
   - Modelo animal o celular: icono de especie o sistema.
   - Hipótesis: semitransparencia, contorno discontinuo y rótulo «HIPÓTESIS».
   - Desconocido: zona difusa.

   La imagen nunca transmite más certeza que la narración.
6. **Una ausencia en una ilustración no demuestra una ausencia anatómica.** Una estructura que no aparece en una figura de un libro no se elimina por ese motivo; se busca evidencia directa.
7. **Primer capítulo de cada asignatura:** no se presupone el contenido de capítulos posteriores. Los conceptos necesarios se introducen con una definición mínima en su primer uso.
8. **Cierre de capítulo:** termina como documental, con una síntesis y una conclusión memorable. Las preguntas de autoevaluación van en un documento complementario, no en la narración.
