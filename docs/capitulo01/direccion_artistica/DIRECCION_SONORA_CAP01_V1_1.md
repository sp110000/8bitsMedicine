# Propuesta de dirección sonora · Capítulo 01 · v1.1
Estado: **propuesta para decisión del director; no aprobada**. No se ha generado ningún audio aparte de la muestra de pronunciación V4. En esta fase no se integra el motor de voz ni se generan narraciones definitivas. La v1.0 se conserva.

## 0. Tres alternativas conceptuales (dictamen V4.1)
Las tres usan la voz A (8BM Voice V1) sin aceleración y con las mismas pausas. Cambia solo lo que acompaña a la voz.

| | A · Voz y silencio | B · Voz y ambiente no melódico | C · Voz, ambiente y motivo de tres notas |
|---|---|---|---|
| Contenido | Voz; fondo de sala casi inaudible (≤ −60 dBFS) para que el silencio no suene a corte digital | Voz y la cama de §2 | B más el motivo de §3: P03 del EP00, última frase del EP15 y resolución en el plano final |
| Fidelidad a «sin música» | Total | Alta: el ambiente no es melódico | Parcial: el motivo es música mínima |
| Identidad de estudio | Débil: depende solo de la imagen y la voz | Media: textura reconocible | Alta: firma sonora reutilizable en toda la biblioteca |
| Riesgos | Sensación de vacío en planos largos sin narración | El ambiente puede leerse como «sonido real» de las células; se mitiga con §4 | Sentimentalismo; el motivo puede competir con la voz. Solo dos apariciones por capítulo |
| Coste | Ninguno | Síntesis propia, gratuita, reproducible por semilla | Igual que B, más la composición del motivo (original, propio) |
| Registro de evidencia | El sonido no comunica evidencia | Firma de laboratorio (§2) para los registros 2 y 3 | Igual que B |
| Recomendación | — | **Recomendada para la prueba**: identidad suficiente sin música | Opción de identidad a largo plazo, si el director autoriza música mínima |

**Regla común:** ningún sonido sugiere que el latido o las CGP «suenan». El efecto de latido (§4), si se usa, va sincronizado con la contracción **mostrada**, nunca con un pulso de luz.

La prueba cinematográfica de 8-12 s se presentará primero muda. Las maquetas A/B/C (sin voz definitiva) solo se generarán con autorización.

## 1. Voz
- **8BM Voice V1, voz A, única.** Qwen3-TTS Base en modo clonación con la referencia oficial, segmentación frase a frase y semillas registradas (manifiesto).
- **Sin aceleración** (sin time-stretch). Si una narración medida supera los 3:00, se ajusta el texto con la aprobación del director.
- **Pausas naturales** del manifiesto: 0,38 s entre frases y 0,85 s entre párrafos. Se admiten pausas dramatúrgicas de hasta 1,5 s, solo en estos puntos: tras «¿qué hace diferente a una célula germinal?» (EP00), tras «NO SE CONOCE» y antes del cierre del EP15.
- **Pronunciación:** depende de la escucha de la muestra V4 (14 términos). Las correcciones se hacen en el diccionario fonético (capa 2), nunca en el guion.
- **Mezcla:** la voz siempre en primer plano, a −16 LUFS integrados; el ambiente al menos 18 dB por debajo de la voz mientras se habla.
- Las narraciones definitivas **no se generan** en esta fase.

## 2. Ambiente (cama sonora)
⚑ El Prompt Maestro original pide «sin música». Esta propuesta es **ambiente no melódico**, que no es música en sentido estricto. La decisión es del director.

| Escala | Textura propuesta | Intención |
|---|---|---|
| Embrión (00, 06, 10, 15) | Drone grave y continuo (≈55-80 Hz) con un pulso suave sincronizado con la **contracción** mostrada (≈150 lpm en tiempo real; si el plano va a cámara lenta, el pulso se ralentiza en la misma proporción) | «Estamos dentro de un cuerpo vivo» |
| Tejido y célula (06-10) | Se añade un granulado fino (líquido, roce) que sigue el movimiento de C-1 | Escala íntima; sensación de desplazamiento |
| Molecular y nuclear (04-05, 11-12) | El grave desaparece; quedan armónicos agudos, cristalinos y escasos | Interior silencioso y preciso |
| Escenarios de modelo (animal o celular) | **Firma de laboratorio:** el ambiente se vuelve más seco (sin reverberación) y aparece un tono neutro tenue | Refuerza el cambio de registro de evidencia |
| «NO SE CONOCE» | Casi silencio: solo el aire de la sala | El vacío de conocimiento también se oye |
| Clínica (13-14) | Ambiente neutro, más plano; sin efectos dramáticos | Sobriedad clínica |

## 3. Motivo
- Un motivo de **tres notas** (intervalo abierto, sin resolver), solo en el EP00 (primera aparición de las CGP, P03) y en el EP15 (última frase del cierre). Al final del EP15 **se resuelve** en el plano final, durante los 6 s de silencio visual.
- ⚑ Si el director mantiene «sin música», el motivo se sustituye por un único tono sostenido con el mismo papel.

## 4. Efectos (diseño sonoro discreto)
- Ligados solo a eventos biológicos visibles: latido, flujo, cambio de escala (un barrido corto con el zoom a través), aparición de una molécula y fosforilación (un clic tonal mínimo).
- **Prohibido:** golpes cinematográficos, risers de tensión, sonidos de «alarma» en la clínica y efectos que sugieran sonidos reales de los procesos celulares.

## 5. Continuidad sonora entre episodios
- La cama sonora **no se corta** entre episodios en el documental continuo: cruza la transición.
- En el formato Shorts, cada episodio empieza con el ambiente ya establecido (sin fundido desde silencio) y termina en el cierre corporativo de 1,8 s.
- **EP15:** 6 s de silencio visual al final con el ambiente que se apaga; los créditos (≈20 s), con el ambiente mínimo.

## 6. Origen y licencias de los sonidos
- Se proponen **síntesis propias** (generadores y ruido filtrado) o bibliotecas **CC0** con registro de fuente y licencia, igual que con las tipografías.
- No se usan bancos de sonido de pago sin autorización.
- No se ha generado ni descargado nada todavía.
