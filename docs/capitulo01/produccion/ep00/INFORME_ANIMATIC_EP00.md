# EP00 · Prólogo — Animatic con narración (pendiente de aprobación)

Plan: `plans/ep00/ep00_prologo.json` (generado por `scripts/ep00_plan.py`), guion V4.1.1 y storyboard v1.1 sin cambios de texto.
Estilo: `atlas_cine` (provisional de producción). Voz: **voz A** oficial (Qwen3-TTS-12Hz-1.7B-Base @fd4b2543, referencia
oficial, frase a frase, semilla 100+n, velocidad natural; loudnorm 2 pasadas −16 LUFS / TP −1,5 / LRA 11 lineal, 48 kHz).
Animatic: 12 fps, ss1 (baja calidad de render, encuadres definitivos). El render final será a 24 fps, ss2.

## Decisiones aplicadas
- **Latido**: misma frecuencia (150 lpm, registro 1A). La subida de la contracción dura ahora 0,32 del ciclo
  (`beat_rise`): sin salto de un fotograma. La **forma** de la contracción es **convención pedagógica (registro 4)**.
- **Representación cardíaca CS16**: sin ventana cardíaca. La prominencia externa pulsa con la pared íntegra
  (`prominence_beat` 0,035). La ventana (`heart_window`) queda reservada a una revelación anatómica **declarada** en el plano.
- **Rótulos**: estilo `movil` (tipografía proporcional al ancho, ~45 px de rótulo a 1080 px, sin colisiones).
- **Identidad**: master limpio; sin marca, eslogan, logos ni marcas de agua. Autoría en metadatos: Santiago Polo, MD.
  El título académico (T00) es apertura narrativa, no corporativa.
- **Voz**: la ausencia de una frase en la caché detiene el render (sin sustitución por otra voz ni motor).
  Sustitución fonética de capa 2: ADN → «a de ene»; los subtítulos usan la capa 1.

## Stems (`output/ep00/animatic/stems/`)
`master_limpio.mp4` (sin audio) · `narracion.wav` · `subtitulos.srt` · `mezcla_revision.mp4` · `episodio.json`
(segmentos, huecos corporativos vacíos, música/SFX = null). `scripts/ensamblar_capitulo.py` une episodios en un
documental continuo con huecos corporativos sólo al inicio y al final.

## Recursos pendientes (tarjetas de previsualización rotuladas, no imágenes sustitutas)
| Plano | Recurso pendiente |
|---|---|
| P05a | Disco embrionario 2-3 semanas (B1) y zona de origen no observada |
| P05b | Escena de ratón para la guía química (se muestra C-1 humana, registro 4) |
| P05c | Metilación del ADN (H1, H2) |
| P06b | Placa de cultivo / modelo celular humano |
| P06c | Embrión de ratón (B1, variante) |
| P06d | Volumen de incertidumbre |
| P07 | Desvanecimiento de CGP fuera de destino |
| — | Música y SFX |

## Ajustes de duración por la locución
P05a 10,0→10,8 s · P05b 8,5→8,6 s · P06c 4,5→8,0 s. Duración total ≈ 127,7 s.

## Pendiente de dirección
Aprobación de encuadres, ritmo y voz antes del render definitivo. Validación médica: corresponde a dirección.

## Identidad BySP Studios (decisión oficial, dic. 2026)
Capa independiente, **desactivada por defecto** (másteres limpios). Símbolo `studio/brand/assets/logo_bysp.png`
derivado del símbolo anterior (mismo círculo abierto y triángulo naranja; «BySP» en Cormorant Garamond SemiBold).
Exportación por capas: `scripts/marca_bysp_exportar.py`. Sin eslogan aprobado (campo vacío). Pendiente de aprobación.
Ondas azules de la referencia: sólo en apertura (3 s, `apertura_bysp.mov`) y cierre; la marca de agua queda transparente. Sin eslogan (confirmado).

## Animatic v2 (revisión de dirección, 2026-12-12) — borrador de trabajo, sin render final

**Activos científicos (sustituyen las 7 tarjetas provisionales).** Módulo `studio/cine3d/masters/ep00_activos.py`; cada plano rotula su registro:

| Plano | Activo | Registro | Rótulo en pantalla |
|---|---|---|---|
| P05a | disco embrionario bilaminar (corte sagital) | 4 · inferencia | ORIGEN HUMANO · NO OBSERVADO DIRECTAMENTE |
| P05b | tejido de embrión de ratón + guía química | 2 · ratón | MODELO ANIMAL · no observado en el embrión humano |
| P05c | núcleo C-1 con cromatina y marcas de metilación | 1B · reconstrucción (Tang 2015) | queda un residuo (≈12 %): «casi toda», no toda |
| P06b | placa de cultivo con agregados | 3 · células humanas in vitro | — |
| P06c | embrión de ratón | 2 · ratón | — |
| P06d | nube de incertidumbre | 6 · desconocido | NO SE CONOCE |
| P07 | corte del tronco + CGP ectópicas | 5 · hipótesis | el destino de las CGP fuera de lugar en humanos no está demostrado |

**P07** ya no muestra desaparición: las CGP ectópicas aparecen y permanecen.

**Corte transversal** (`embryo_cs16`, opción `cut_detail`, por defecto apagada): epitelio celómico, esclerotomo, dermomiotomo, venas cardinales posteriores y luces de túbulos mesonéfricos; render en 3 capas con oclusión del corte.

**C-1 integrada** en el tejido: membrana mate `c1_membrana_tejido` (sin brillo gelatinoso), anillo cercano de 16 células vecinas a alturas variadas, fibras de matriz extracelular.

**Diseño sonoro** (`scripts/ep00_sonido.py`, procedural, sin servicios externos): lecho grave, granos, latido a 150 lpm (una convención, no un dato), clics sincronizados con la pérdida de marcas en P05c y lecho tenso en la hipótesis. Ambiente a −30 LUFS, atenuado −5 dB bajo la voz; mezcla de revisión a −16 LUFS. Sin música.

**Marca:** se mejora la nitidez de la marca de agua (rasterizado a tamaño final, sin reescalado). Las ondas aparecen solo en la apertura y el cierre corporativos.

**Desviaciones respecto al guion gráfico:**
- P05a usa un corte sagital del disco en lugar de una vista dorsal.
- P05b muestra la señal como partículas (esquema).

## Dirección cinematográfica (revisiones v3–v4, 2026-12-12)

**Dos lenguajes visuales oficiales de BySP Studios.**

| | Aperturas | Documentales |
|---|---|---|
| Carácter | clásico, monumental | realismo médico contemporáneo |
| Código | `studio/brand/apertura_cine.py` | look `naturalista` (`studio/cine3d/naturalista.py`) |
| Geometría | sombreador dedicado; reutiliza el embrión CS16 del motor | mismas escenas, cámaras y mecanismos del motor |
| Tipografía | serif 3D dorada, biselada | anotaciones en minúsculas, una familia, líneas finas |
| Luz | volumétrica cálida sobre azul marino | sol suave con sombras blandas, cielo frío |
| Materiales | tejidos translúcidos | transluminación, oclusión, textura histológica opcional |
| Acabado | profundidad de campo, floración, ACES | profundidad de campo sin halos, ACES neutro |

- **Apertura:** la jerarquía (asignatura · capítulo · episodio) es un parámetro y cada asignatura declara su universo en `UNIVERSOS`.
  - Guion: viaje entre células, barrido de luz sobre el título, retroceso, capítulo y episodio, y ascenso al embrión.
  - Música original (`scripts/apertura_cine_render.py`): motivo de cinco notas en re menor (re–la–fa–sol–la → re agudo), cuerdas, trompas sintetizadas, redoble de timbal y resolución en re mayor al completarse el título; arpegio de arpa final. No hay muestras de terceros.
- **Documentales:** las barras de escala solo aparecen donde existe calibración (`mm_per_unit`). La escena celular no tiene calibración en µm y no se inventa. La textura histológica es ilustrativa: unas 3 veces el tamaño celular real.

**Evaluación técnica.**
- Hardware de la sesión: 4 núcleos, sin GPU, OpenGL por software; Blender no está disponible para este Python.
- Con el motor actual, una apertura de 13 s (312 fotogramas a 1080×1920) tarda unos 15 minutos.
- Limitaciones demostrables:
  - Iluminación global real.
  - Rayos de luz con sombra volumétrica.
  - Geometría anatómica de alta resolución, que requiere modelado o escaneo.
- Alternativa complementaria evaluada, sin migrar: Blender (Cycles o Eevee) con GPU en el equipo de dirección o en Google Colab, importando las mallas exportables del motor (`export_obj`).
