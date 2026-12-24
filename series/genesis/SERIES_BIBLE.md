# GÉNESIS — El experimento humano · Biblia de la serie

**BySP Studios** · Director creativo y científico: Santiago Polo, MD · Temporada 1 · v1.0
Internacional: *GENESIS — The Human Experiment*
Eslogan: *La evolución creó la inteligencia. La inteligencia creó la tecnología. ¿Qué creará la tecnología?*

## 1. Pregunta central y tesis

¿Es la inteligencia artificial una **contingencia histórica** o un **resultado recurrente** de la evolución
tecnológica de una especie inteligente?

La serie **no responde con una ley**. Responde con un experimento: muestra la trayectoria principal de Thalassa,
y en el Acto III muestra *ramas* (observadas o simuladas) en las que la computación nace de engranajes, fluidos,
luz, moléculas o neuronas cultivadas. La conclusión honesta que la serie sostiene es:

> **Lo recurrente no es el silicio, sino la presión**: toda civilización que acumula conocimiento termina buscando
> sustratos que procesen información más rápido que sus miembros. *Qué* sustrato encuentra depende de sus recursos,
> sus accidentes y sus errores.

Esto es una tesis **narrativa** (clasificación: *Exclusivamente narrativa / especulativa*), no un resultado científico.

## 2. Estructura circular

- EP00 abre con **P01**: Thalassa desde órbita (fotograma de referencia `GENESIS_EP00_P01`, renderizado y versionado
  en `renders/phase3_tests/`).
- EP29 cierra con **el mismo fotograma, bit a bit** — pero el espectador ya sabe que ahora quien mira es la
  civilización de Thalassa, mirando otro planeta. Excepción declarada a la política de originalidad
  (`"reuse_exception": "GENESIS_EP00_P01"` en el manifiesto de EP29).

## 3. Identidad visual (biblia visual)

**Principio rector:** *la ciencia decide la imagen.* Si un plano es bello pero físicamente falso, se rehace.

| Elemento | Norma |
|---|---|
| Luz | Siempre motivada por una fuente física identificable (sol, cielo, fuego, lámpara, pantalla). Prohibida la luz «porque sí» |
| Color | Pipeline lineal HDR → ACES. Saturación moderada. Sin neón arbitrario; los emisivos tienen temperatura de color justificada |
| Fondo | Prohibido el «fondo negro con objeto flotante» salvo el espacio real |
| Escala | Cada episodio combina ≥ 3 escalas (p. ej. planeta → valle → mano) |
| Cámara | Movimientos justificados por la narración (ver §5); prohibidas las órbitas por defecto alrededor de un objeto |
| Humanos | Hasta disponer de pipeline de personajes aprobado: siluetas, contraluz, planos de manos y herramientas. Nunca maniquíes iluminados de frente en primer plano |
| Texto en pantalla | Mínimo. Tipografía: serif de alto contraste para el título; sans técnica para datos. Siempre en zona segura vertical (márgenes 8 % laterales, 14 % superior, 20 % inferior para UI de las plataformas) |
| Título | «GÉNESIS» en versalitas espaciadas, aparece sólo al final de cada episodio, 1,5 s |
| Grano | Fino (0,8–1,8 % σ), aplicado tras el reescalado |

### Paletas por acto
| Acto | Dominante | Acento | Motivo |
|---|---|---|---|
| I — El despertar | tierras, verdes oliva | fuego 1 800 K | luz natural y fuego |
| II — Dominar la materia | piedra clara, bronce | incandescencia de forja | metalurgia |
| III — Arquitecturas del pensamiento | color propio por rama (ver Biblia del universo §8) | — | divergencia |
| IV — La segunda inteligencia | blancos neutros, acero | LED 6 500 K | laboratorio |
| V — Los nuevos creadores | negro del espacio, azul atmosférico | luz estelar | retorno al origen |

## 4. Formato

Vertical 9:16, 1080×1920, 24 fps, 60–90 s. MP4 H.264 + AAC. SRT separado. Versión limpia y versión con subtítulos.
Narración en español; guion con marcas de tiempo por frase para doblaje inglés. Composición pensada en vertical:
horizonte en el tercio inferior o superior, sujetos apilados verticalmente, movimientos de grúa (verticales) más que
panorámicas horizontales.

## 5. Lenguaje de cámara

| Movimiento | Úsese cuando… |
|---|---|
| Aproximación orbital | la entidad mira (sólo Actos I y V) |
| Vuelo de establecimiento | presentamos un lugar que volverá a aparecer |
| Dolly a altura de ojos | entramos en la vida humana |
| Grúa descendente | de la causa al efecto (mecanismos) |
| Travelling lateral | seguimos un proceso (cadena de montaje, laboratorio) |
| Macro / microscopía | el principio físico ocurre a escala pequeña |
| Transición multiescala | un descubrimiento cambia el planeta (de la mano al satélite) |
| Cámara fija | el tiempo pasa (timelapse del meandro del Aurel) |

## 6. Estructura de cada short (60–90 s)

0–3 s impacto · 3–15 s problema · 15–35 s descubrimiento · 35–55 s transformación · 55–75 s consecuencia ·
últimos segundos: gancho al siguiente episodio. El misterio nace de los hechos, nunca de afirmaciones falsas.

## 7. Narración y sonido

Voz media-grave, serena, sin énfasis publicitario. Ritmo ≈ 130–145 palabras/min. Silencios deliberados de 1–2 s
antes de las preguntas. **Prohibido clonar voces reales.** Motores candidatos: Kokoro-82M (Apache-2.0, ya integrado)
y Piper (MIT/GPL según componente; verificar licencia de cada voz). Música original (compuesta o generada con
herramientas de licencia verificada). En el vacío no hay sonido diegético: en planos orbitales sólo música/
narración, o sonido «interno» (respiración de la entidad no; tono grave abstracto sí).

## 8. Temporada 1 — títulos

Ver `scripts/SEASON1_SCRIPTS.md` (guiones propuestos completos de los 30 episodios).

## 9. Referencias de calidad (sólo orientación general)
*2001*, *Interstellar*, *Arrival*, *Foundation*, *Dune*, documentales científicos de alta producción.
No se reproduce ningún personaje, diseño, escena, partitura ni elemento protegido de esas obras.
