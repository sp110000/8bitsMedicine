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
