# Latido cardíaco del embrión maestro: fundamento y límites (Fase A.1)

Estado: **mecanismo pedagógico configurable; no es una simulación fisiológica validada**. Registro de evidencia: **1B** para la frecuencia (medida in vivo en humanos). La forma de la contracción es una aproximación pedagógica.

## 1. Frecuencia: 150 lpm

| Dato | Fuente | Tipo |
|---|---|---|
| ≈110 lpm a 6,2 sem de EG → ≈159 lpm a 7,6-8,0 sem de EG | Revisión ecográfica, synapse.koreamed.org/articles/1516091459 (leída en la fase anterior) | Clínica humana in vivo (ecografía); dominio clínico |
| ≈4 lpm/día de aumento; 97,7 lpm a 36-38 días menstruales y 174,7 a 60-62 | «Embryonic heart rates: development in early first trimester and clinical evaluation» (resumen; ⚑ autores no verificados) | Clínica humana in vivo |
| CS16 = 37-42 días posfecundación ≈ EG semana 8 | UNSW CS16; EHD: 39 días | Embrionaria |

**Correspondencia:** 39 días posfecundación ≈ 53 días de EG ≈ 7,6 semanas. Ambas fuentes dan **≈145-160 lpm**, y se eligen 150 lpm (rango 140-160).
- Período: 0,4 s.
- A 24 fps hay 9,6 fotogramas por ciclo; a 30 fps, 12.
- La frecuencia procede de embriones vivos medidos por ecografía, no de especímenes. La correspondencia por edad es una conversión entre sistemas de datación (EG frente a posfecundación) y **no** la medición de un embrión CS16 concreto.

## 2. Significado geométrico exacto de `beat_amp` = 0,12
- La operación `beat` escala cada cavidad en torno a su centro con un factor s(t) = 1 − 0,12·w(t), donde w ∈ [0, 1] es la onda de contracción.
- En la contracción máxima: **cada dimensión lineal se reduce un 12 %** y el volumen de la cavidad un 1 − 0,88³ ≈ **32 %**.
- Es un escalado **isótropo** de la forma: no hay engrosamiento de pared, ni torsión, ni cambio de grosor de las trabéculas.
- **No se ha verificado** una fracción de eyección ni la deformación regional del miocardio embrionario humano en el CS16. El 12 % es una **amplitud pedagógica**, elegida para que la contracción sea legible a 540×960 sin parecer convulsiva. Se declara así.

## 3. Forma de onda y secuencia
- Onda w(t) por ciclo de fase φ ∈ [0, 1):
  - subida suave hasta el máximo en el 10,5 % del ciclo (0,3·sístole, con sístole = 0,35);
  - relajación hasta el 56 %;
  - reposo diastólico el resto del ciclo.
- Desfases entre cavidades:

| Cavidad | Desfase | Equivalente a 150 lpm |
|---|---|---|
| Aurículas | 0 | 0 ms |
| Ventrículo | +0,12 ciclo | ≈48 ms |
| Tracto de salida | +0,20 ciclo | ≈80 ms |

- Representa la **propagación secuencial** de la contracción en el corazón embrionario (de entrada a salida).
- Los desfases concretos **no** proceden de una medición humana publicada que hayamos verificado. Son una aproximación pedagógica, registro **4** para la secuencia temporal fina.

## 4. Diferencias entre aurícula y ventrículo en el modelo
- Comparten la misma amplitud (0,12); solo cambian el desfase y la forma geométrica: la aurícula es más ancha y dorsal, el ventrículo más voluminoso y ventral.
- No se modela la contracción auricular de menor amplitud, ni la relajación isovolumétrica, ni las válvulas o cojines.

## 5. Luz
- Ninguna fuente de luz ni emisión varía con el latido. El material `myocardium` tiene emisión 0.
- Lo que se ve es geometría que cambia de tamaño.

## 6. Visibilidad
- En las vistas exteriores, el corazón queda **bajo la pared de la prominencia cardíaca**, que no se mueve en la v1.1.
- Para verlo hace falta la **ventana anatómica** (`heart_window=True`): la pared se vuelve translúcida y deja ver las cavidades. O bien un corte.
- La ventana es una convención didáctica que debe rotularse en pantalla («ventana anatómica: pared translúcida»).

## 7. Configuración y reutilización
- Parámetros de la operación `beat`: `bpm` (30-240), `amp` (0-0,3), `offset`, `time_scale` (0,05-1) y `systole` (0,15-0,6).
- El mecanismo `latido` sincroniza el flujo de eritrocitos con la misma onda (`beat_wave`).
- Si `time_scale` < 1, el validador exige un rótulo `time_note` («cámara lenta ×N»).
- Sirve para cualquier órgano con contracción rítmica (p. ej. corazón fetal o adulto esquemático), cambiando sus parámetros.

## 8. Limitaciones
- No es hemodinámica: el flujo es pulsátil pero cinemático.
- Sin válvulas, sin tabiques animados, sin contracción del tracto de salida en forma de onda peristáltica real.
- Amplitud y desfases pedagógicos (§2-3).
