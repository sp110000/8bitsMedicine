# Roadmaps y recomendación de la siguiente intervención técnica — Fase A.3

## 1. Ruta de producción inmediata (camino crítico hacia el piloto)

| Paso | Qué | Capacidad necesaria | Existe | Bloquea | Responsable |
|---|---|---|---|---|---|
| 1 | Validación del embrión maestro | Malla NIH 3D CS16 evaluada **o** una iteración de escultura humana; congelar la versión | Canal A.2 sí; la decisión no | 3-7 | Dirección médica (decide), ingeniería (prepara) |
| 2 | Validación de C-1 | Transparencia K=3 (PoC) para membrana y núcleo | No | 3 | Ingeniería, dirección |
| 3 | Prueba animada de 8-12 s | `director.render_plan` + latido + C-1 | Sí | 4 | Ingeniería (cuando se autorice) |
| 4 | Evaluación cinematográfica | Atlas v2 | Sí | 6 | Dirección artística |
| 5 | Integración de la voz oficial | Pipeline TTS existente (fuera de esta rama), con la voz que se decida | Parcial | 6 | Dirección (decisión de voz), ingeniería |
| 6 | Animatic del EP00 | Plan por plano + voz + rótulos v2 + evidencia por componentes | Sí (piezas) | 7 | Ingeniería |
| 7 | Producción piloto | Render completo en CPU: unos 10-20 min por 10 s (e). Colab con GPU **solo** si el tiempo total lo exige | Sí | — | — |

**Nada en esta ruta requiere** la biblioteca molecular, el modelo de estados general, la expresión ni Inmunología.

## 2. Ruta tecnológica a largo plazo (sin bloquear episodios)

| Orden | Capacidad | Se activa cuando… |
|---|---|---|
| 1 | Transparencia K capas | Ahora (también es del camino crítico) |
| 2 | Enlaces de escala con rótulo | EP00 (embrión → célula) |
| 3 | Adaptador estado → `uI*` y registro de identidades | Primer episodio con BMP/SMAD |
| 4 | Gramática: translocación nuclear, poro, unión a ADN | Ídem |
| 5 | Validador de expresión por capas | Primer plano que muestre un marcador o receptor |
| 6 | Biblioteca anatómica (vía A + canal `volumes`) | Cada vez que un activo con licencia abierta se valida |
| 7 | Biblioteca celular (forma paramétrica única) | Segundo tipo celular con protagonismo |
| 8 | Más de 160 instancias | Escenas tisulares densas o Inmunología |
| 9 | Estructuras PDB/AF | Primer plano molecular «documentado» |
| 10 | Motor híbrido general | Solo si varias entidades necesitan mallas (no antes) |
| 11 | Inmunología | Tras publicar el piloto de Embriología |

**Regla:** cada capacidad nace dentro de un episodio que la necesita, con su prueba y su lámina. Nada se construye «por si acaso».

## 3. Recomendación de ingeniería (la siguiente intervención)

**Recomiendo dos acciones en paralelo, ambas pequeñas:**

1. **Evaluar la malla «Carnegie Human Embryo Stage 16» de NIH 3D (CC BY 4.0).** Requiere tu autorización expresa para descargarla.
   - Pasos:
     - descargarla;
     - registrar la licencia, la fecha y el SHA-256;
     - medir la longitud y la orientación;
     - hornearla con el canal A.2;
     - presentar una lámina A (v1.1) / N (NIH 3D) en luz neutra y Atlas v2.
   - Sin integrarla en producción. Coste estimado: 1 día.
   - **Motivo:** es la única vía verificada que puede resolver la anatomía del estadio 16 sin escultura. Si funciona, desbloquea el paso 1 del camino crítico.
2. **Prueba de concepto de transparencia K=3 sobre la C-1** (TRANSPARENCIA_POC.md). 3-5 días.
   - **Motivo:** está en el camino crítico (C-1) y además es la limitación técnica más general del motor.

**No recomiendo** por ahora:
- más escultura procedural;
- migrar el motor;
- construir el modelo de estados antes del primer episodio que lo necesite.
