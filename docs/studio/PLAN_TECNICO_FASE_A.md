# Plan técnico · Fase A (cine3d) — v1.0

Fecha: 2026-12-11. Autorización: dictamen V4.1, Fase A **solamente**.
Rama de desarrollo aislada: `ccr-2fb3f87a-pvsg8a-fase-a`. **No se fusiona** con la rama de producción sin la aprobación del director.

## 1. Principios
- **Incremental:** no se reestructura el motor.
- **Compatible hacia atrás:**
  - los planes existentes producen exactamente los mismos fotogramas;
  - las imágenes doradas de `tests/golden` no cambian;
  - todo lo nuevo se activa solo si el plan lo pide.
- **Reutilizable:** los registros de evidencia, el latido y el material durazno no dependen del capítulo ni de la asignatura.
- **Paramétrico:** entidades y mecanismos se configuran por parámetros validados (lista blanca y rangos). El plan no contiene código.
- **Versionado:** cada módulo declara `VERSION`. El hash de plano ya incluye el código, así que la caché se invalida sola.

## 2. Capacidades: existentes, extensiones y futuros módulos

| Necesidad | Existe | Extensión en Fase A | Futuro (no autorizado) |
|---|---|---|---|
| Material de las CGP | Rampa `pgc` (verde azulado) | Materiales `pgc_peach`, `pgc_peach_nucleus` y `myocardium`, añadidos **al final** de `BASE` (los índices previos no cambian). Parámetros `material`/`material2` en `cell_population`, con lista blanca; por defecto, `pgc` | Migración del resto de escenas al durazno (Fases B-E) |
| Evidencia | Bloque `science.claims` con `refs` (solo existencia de referencias) | Módulo `studio/evidence.py`: registros 1A, 1B, 2, 3, 4, 5, 6; dominios; declaración de mecanismo; validación de plano y distintivo en pantalla | Matriz de evidencia por capítulo generada automáticamente |
| Embrión | `embryo_cs13` (CS13-14, esquemático) | Entidad `embryo_cs16`: diseño nuevo, `mm_per_unit` y anclas propias. `embryo_cs13` no cambia | CS17+, fetos |
| Latido | Corazón estático (elipsoide con emisión 0,05) | Operación SDF `beat` (contracción temporal de un subárbol con fase) y mecanismo `latido` (eritrocitos pulsátiles sincronizados) | Hemodinámica, válvulas |
| Escala | `scale_bar` como texto libre | `scale_bar_mm` + `mm_per_unit`: la barra se dibuja con su longitud real en píxeles | — |
| Cámara lenta | `time_note` como texto libre | `time_scale` en el plano y en el mecanismo. Si es distinto de 1, se exige `time_note` | — |

## 3. Módulos

### A. Material durazno
- Nuevas rampas:
  - `pgc_peach`: cálida, translucidez 0,55, emisión 0,12 (la misma convención de lectura que `pgc`);
  - `pgc_peach_nucleus`;
  - `myocardium`: la rampa de `heart` con emisión **0**.
- `cell_population(material=…, material2=…)` acepta solo materiales de la lista blanca.
- Los materiales `pgc` y `heart` se conservan intactos.

### B. Evidencia (`studio/evidence.py`, sin dependencias del motor)
- **`REGISTERS`**, ordenados de mayor a menor certeza: 1A, 1B, 2, 3, 4, 5, 6.
- **`DOMAINS`**: embrionario/fetal, clínico, anatomopatológico, experimental animal, celular in vitro, estructural.
- **`declare(...)`**: declaración de un mecanismo con `register`, `domain`, `species`, `system`, `refs` y `note`. Faltan datos → error.
  - Los registros 2 y 3 exigen especie y sistema.
  - Los registros 1A a 4 exigen referencias.
- **`check_shot(shot, mech_decl)`**:
  - un plano no puede declarar más certeza que su fuente: rechaza 1A si el mecanismo es 1B;
  - si `time_scale` ≠ 1, exige `time_note`;
  - un plano con mecanismo y `evidence_required` debe declarar evidencia.
- **`badge(shot)`**: texto corto en pantalla, p. ej. «1B · reconstrucción dinámica · humano».
- **Integración en `director.validate`:** se aplica solo si el plano tiene `evidence` o el plan tiene `evidence_required: true`. Los planes antiguos se validan igual que antes.
- **Integración en `overlay`:** el distintivo se dibuja solo si existe `shot["evidence"]`.

### C. `embryo_cs16`
- Diseño propio según `FICHA_EMBRION_MAESTRO_CS16.md`:
  - curvatura en C menos cerrada;
  - placa de la mano y placa del pie;
  - ojo con pigmento retiniano;
  - fosita nasal;
  - montículos auriculares sugeridos;
  - prominencias cardíaca y hepática;
  - cordón umbilical;
  - **sin somitas visibles en superficie**;
  - interior para cortes: tubo neural, notocorda, aorta, intestino posterior, mesenterio dorsal, mesonefros y crestas gonadales.
- Longitud máxima de 10 mm. `mm_per_unit` se mide sobre el propio modelo y se comprueba en una prueba.
- Las cavidades cardíacas usan `beat` si `heartbeat=True` (por defecto, sí).

### D. Latido
- **Operación `beat`:** `{"op":"beat","c":[x,y,z],"bpm":150,"amp":0.12,"offset":0.0,"time_scale":1.0,"children":[…]}`.
  - Se evalúa el hijo en p' = c + (p − c)/s(t) y la distancia se multiplica por s(t), que siempre es ≤ 1: la estimación es conservadora para el trazador de rayos.
  - Forma de onda: sístole rápida (≈35 % del ciclo) y diástole lenta.
  - Rangos validados: bpm 30-240, amp 0-0,3, time_scale 0,05-1.
- **Secuencia:** aurículas (offset 0) → ventrículo (+0,12 ciclo) → tracto de salida (+0,2 ciclo).
- **Mecanismo `latido`:** eritrocitos cuya velocidad sigue la misma onda, con el mismo bpm y la misma fase, a través de la aorta del modelo.
- **Declaración:** registro 1B, dominio clínico (frecuencia medida por ecografía), especie humana.
- La luz no cambia con el latido.

### E. Adaptaciones mínimas
- Plan de prueba `plans/cine3d/fase_a_p01_cs16.json`.
- Script de imágenes fijas y hoja de contacto.
- Pruebas unitarias nuevas en `tests/test_fase_a.py`.

## 4. Pruebas
- Regresión: `pytest -q` completo. Base antes de los cambios: 95 superadas.
- Nuevas pruebas:
  - los índices de los materiales antiguos no cambian;
  - la validación de evidencia rechaza la sobrecerteza;
  - `time_scale` exige `time_note`;
  - `embryo_cs16` compila con ≤ 600 nodos y su longitud máxima es de 10 mm ± 5 %;
  - `beat` compila y cambia la geometría con el tiempo;
  - el mecanismo `latido` está sincronizado con el bpm;
  - un plan antiguo produce el mismo hash de plano para el mismo código.

## 5. Fuera de alcance
- Las Fases B-E del plan original.
- Episodios completos y el capítulo 02.
- Integración de la voz 8BM.
- Cambios en `storage.py` y en los límites del motor.
- Cambios de fps oficiales: las pruebas usan 24 fps sin cambiar la especificación.
