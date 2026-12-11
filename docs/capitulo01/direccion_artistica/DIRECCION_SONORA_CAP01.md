# Propuesta de dirección sonora · Capítulo 01
Estado: **propuesta para decisión del director; no se ha generado ningún audio aparte de la muestra de pronunciación V4**.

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
| Embrión (00, 06, 10, 15) | Drone grave y continuo (≈55-80 Hz) con un pulso suave sincronizado con el latido mostrado | «Estamos dentro de un cuerpo vivo» |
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
