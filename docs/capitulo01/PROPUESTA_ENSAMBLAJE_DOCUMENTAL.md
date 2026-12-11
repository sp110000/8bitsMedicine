# Capítulo 01 · Propuesta de ensamblaje en doble formato
Estado: **propuesta de arquitectura; no implementada**. No se ha tocado el motor cinematográfico, Studio ni `storage.py`.

## Objetivo
Renderizar una sola vez el contenido biológico y obtener de él dos productos:
- **A.** 16 episodios verticales para Shorts.
- **B.** El documental completo del capítulo.

## Arquitectura no destructiva por capas
| Capa | Contenido | Se renderiza | A (Shorts) | B (Documental) |
|---|---|---|---|---|
| L0 · Planos maestros | Plano biológico limpio, sin texto ni marca; secuencia de imágenes sin pérdida o intermedio de alta calidad | 1 vez | ✔ | ✔ |
| L1 · Rótulos científicos | Estructuras, especie, evidencia, semana; capa con alfa o definición declarativa | Barata (2D) | ✔ | ✔ |
| L2 · Subtítulos | SRT/ASS generados desde el texto científico | Composición | ✔ quemados | ✔ quemados o pista aparte |
| L3 · Distribución | Título del episodio, marca 8BM animada, cierre de 1,8 s | Composición | ✔ | ✘ (solo un cierre final y créditos) |
| Audio N | Narración 8BM Voice V1 por frase, ya normalizada | 1 vez | ✔ | ✔ (misma pista) |
| Audio Amb | Cama ambiental continua | 1 vez, para todo el capítulo | ✔ recorte por episodio | ✔ continua |

## Timeline declarativa (propuesta)
- Un archivo `cap01_timeline.json` lista los planos maestros (ID, duración, estadio, modelo y hash del render).
- Cada episodio es una **lista de referencias** a esos planos más sus capas L1-L3.
- El documental es la concatenación de los 16 episodios con estas reglas:
  1. Se omite L3 en todos los episodios salvo en el cierre final.
  2. La identidad 8BM aparece una sola vez, en la apertura.
  3. En cada transición de la matriz con continuidad estricta se aplica un fundido encadenado de 12-20 fotogramas, o un corte directo cuando el plano maestro es el mismo.
  4. El audio ambiental va continuo, sin reinicios.
  5. Las pausas entre episodios se reducen a la pausa de párrafo de la voz (0,85 s).
- Los planos se cachean por (estructura de la escena, semilla, versión del motor, hash del modelo), así que reutilizar uno no lo vuelve a renderizar.

## Diferencias de contenido entre versiones
- En el documental, el episodio 15 conserva la autoevaluación: es parte de la obra. El banco de preguntas va como material complementario.
- Las frases de anclaje de cada episodio («el receptor KIT que ya identificamos») sirven en ambas versiones; no hace falta editar el texto.
- Una opción para el documental es quitar el rótulo del título de episodio y sustituirlo por un marcador de capítulo de YouTube. Lo decide el director.

## Encaje en la infraestructura actual (para el día en que se autorice)
- Añadir al render cine3d un modo de **render limpio** (L0) que no dibuje rótulos ni marca, y un compositor posterior (ffmpeg/overlay) para L1-L3. Esto **cambia el motor**, así que requiere autorización.
- La voz se integra según `docs/VOZ_8BM_INTEGRACION_PROPUESTA.md`, en un proceso aislado que nunca coincide con el render.
- Persistencia: los planos maestros pesados van a Drive, no a GitHub. En GitHub solo se versionan la timeline y los hashes.

## Riesgos
- **Espacio:** las secuencias sin pérdida en 1080×1920 son pesadas. Mitigación: intermedios de alta calidad con hash; sin pérdida solo para los planos compartidos.
- **Coherencia de luz entre renders hechos en sesiones distintas:** se fijan los presets de iluminación por modelo maestro.
