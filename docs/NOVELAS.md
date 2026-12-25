# Motor de novelas

Convierte una historia en un episodio: planos, voces, imágenes, actuación en vídeo, labios, música, subtítulos y montaje. Está en el módulo **Novela** del editor y necesita el motor en tu equipo.

## Formato

Toma como referencia el drama corto en español de canales como Novelas Cortas IA. Se reproduce el género, no sus historias, personajes ni imágenes.

| Rasgo observado | Cómo lo resuelve el motor |
|---|---|
| Episodios horizontales de 5 a 13 minutos | De 30 segundos a 13 minutos |
| Titular que cuenta la injusticia y deja una pregunta | «Gancho», en un cartel al empezar |
| Conversaciones en plano y contraplano sobre el hombro | Planificador con lados fijos: nadie cambia de lado dentro de un mismo lugar |
| Reacciones y objetos que revelan el secreto | `[REACCION NOMBRE]` y `[DETALLE]`; tras una frase dura añade solo la reacción |
| Vestuario y peinado constantes | Un retrato de referencia por personaje, usado en todos sus planos |
| Subtítulos palabra a palabra | Con los tiempos reales de la voz |
| Cortos verticales con «historia completa» | «Crear corto vertical»: hasta 55 segundos, encuadre en quien habla |

Se estudiaron los títulos, duraciones, portadas y fotogramas de muestra públicos. YouTube no permitió ver los vídeos desde el entorno de desarrollo, así que el ritmo de corte, la música y las voces son criterio propio.

## Crear una novela

1. **Escribe la historia.** Con tu IA local, a mano, o con «Copiar instrucciones para otra IA» y pegando su respuesta.
2. **Producción**, en orden:
   - **Voces**: en tu equipo. Fijan la duración de cada plano.
   - **Imágenes**: FLUX.2 klein 4B (Apache-2.0) en Kaggle, dos por plano. El programa propone la mejor y avisa si falta alguien o no se parece a su retrato. Elige tú o pide otras.
   - **Actuación en vídeo**, en Kaggle: Kandinsky 6.0 Lite (MIT) para quien habla o reacciona, guiado por la voz del plano, y Wan 2.2 5B (Apache-2.0) para la acción.
   - **Labios** (repaso de la boca, recomendado en los diálogos): MuseTalk 1.5 (MIT) en tu equipo.
3. **Abrir en el montaje** en cualquier momento. Lo que aún no tiene vídeo aparece como imagen fija o cartón de storyboard.

Los cuadernos de Kaggle son privados y usan tu cuota gratuita. Reciben descripciones y diálogos de personajes inventados, nunca retratos ni voces tuyas. Si una sesión se queda sin tiempo, «Continuar» genera solo lo que falta. Al cambiar una frase se rehace únicamente ese plano y los que dependan de él.

## Escribir una escena

    REBECA (enfadada): Con ese abrigo no se sienta en mi mesa.
    [REACCION TOMAS] He looks down, ashamed
    [DETALLE] A folded property deed on a white tablecloth
    Tomás pulls out a chair for Amparo.

Emociones: neutral, íntima, triste, tensa, enfadada, alegre y solemne. Las descripciones visuales van en inglés porque las lee el generador de imágenes.

## Series con guion cerrado

- **Al pie de la letra** (`literal`): no se añaden planos, carteles ni reacciones, y los subtítulos salen por frases.
- **Indicaciones de plano**, al final de la línea: `{4s, 85mm, primero, acercar, solo}`. Duración de 2 a 5 s; tamaño general, medio, primero o detalle; cámara fija, acercar, alejar, izquierda, derecha, subir, bajar o seguir. Lente y cámara son instrucciones al generador, no garantías.
- `[NEGRO] texto` intercala un fondo negro con rótulo.
- **Personaje sin rostro** (`sin_rostro`): solo se oye. Lo que se ve mientras habla va tras `[SE VE]`.
- **Personaje reservado** (`local`): ni sus planos, ni su nombre, ni su descripción se envían a Kaggle. Si aparecen en otro sitio del guion, el envío se detiene. Sus planos quedan pendientes de material propio.
- **Aprobación por fases** (`por_fases`): guion, personajes, voces, imágenes y vídeo. Ninguna etapa arranca sin las anteriores, y un cambio posterior anula la aprobación. Los agentes no pueden aprobar.
- **Serie** (`serie`): los episodios con el mismo nombre de serie reutilizan los retratos ya hechos.
- `rapido`: planos solo tan largos como hacen falta, y el motor de rostros también para la acción de una sola persona. Probado en Kaggle: un diálogo de 3 s baja de unos 15 a unos 7 min por tarjeta sin pérdida visible; la acción de una persona sale en unos 11 min, pero hay que revisarla (la cámara se movió y apareció una segunda lámpara). Los decorados vacíos siguen con Wan: el motor de rostros desvió la cámara. Desactivado por defecto; si un episodio de la `serie` lo tiene activo, los episodios nuevos lo heredan (salvo `"rapido": false`).

## Voces creadas

Para personajes que el catálogo no cubre (por ejemplo, un niño), `"voz": "creada:<id>"` usa una voz inventada con [Qwen3-TTS](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) (Apache-2.0) a partir de una descripción.

- La muestra elegida se guarda en la carpeta privada: `~/.videoscope/voces/<id>/ref.wav` y `voz.json` (`texto`: lo que dice la muestra; `guia`: voz de Kokoro de la que salen los tiempos).
- El modelo necesita su propio entorno de Python (`qwen-tts`): su ruta va en `VIDEOSCOPE_QWEN`. Funciona sin tarjeta gráfica, varias veces más lento que el audio.
- De cada frase se generan 3 tomas y se queda la más parecida a la muestra en altura, timbre y duración.
- Los labios usan los tiempos de la misma frase dicha por Kokoro, trasladados a la voz creada. Son aproximados, no los del propio modelo.
- La emoción escrita en el guion no se aplica a estas voces.
- No uses como muestra la voz de una persona real sin su permiso.

## Agentes

Cualquier IA conectada por MCP puede usar `novel_guide`, `novel_save`, `novel_list`, `novel_get` y `novel_produce`. Solo puede lanzar Kaggle si tú ya has escrito tu usuario en el módulo.

## Estado

Probado con la novela original de ejemplo `projects/novelas/la_silla_vacia.json` (15 planos, 46 s):

| Etapa | Estado |
|---|---|
| Planificación, voces, música, subtítulos, montaje y corto | Funciona |
| Imágenes | Funciona: 30 imágenes, 13 de 15 planos aprovechables a la primera |
| Actuación en vídeo | Los dos motores funcionan en la escena piloto. Primera novela: 12 de 15 planos recibidos y sin revisar; producción cancelada |
| Labios | Funciona en la escena piloto: siguen la voz en 2 de 3 diálogos |
