# EP06 · Embriología — propuesta de producción completa (episodio piloto del estándar cinematográfico 3D)

Estado: **propuesta, sin iniciar**. La producción masiva y EP07+ siguen bloqueadas. Nada de lo descrito se ejecuta hasta
la aprobación del director. Presupuesto adicional: **0** (contenedor actual + cuota gratuita de Kaggle).
Sustituye y amplía `PROPUESTA_EP06_3D.md` (que se conserva).

## 1. Principios
- Narración canónica V4.1.1 (`plans/ep06/ep06_narracion.json`, E1–E8, ≈ 2:40) **intacta**: los planos se ajustan a ella.
- Mecanismo biológico = geometría 3D animada con cámara 3D. 2D solo para rótulos, subtítulos y gráficos.
- Los colores convencionales (CGP) se declaran en pantalla; las hipótesis (migración en humanos inferida de modelos
  animales) se rotulan como hipótesis. Fuentes por afirmación en la ficha científica del plano.
- Perfil de render: **producción 0,75** por defecto; **máxima 1,0** en los planos que la escala adaptativa marque
  (detalle fino < 0,90) y en los pósteres/miniaturas.

## 2. Desglose de planos
| Plano | Narración | Mundo 3D | Trabajo pendiente | Perfil previsto | Duración aprox. |
|---|---|---|---|---|---|
| E1 | Embrión de 3 a 6 semanas en 3D | `cine3d_compose` (banco EP06-A, CS16) | paleta v3, órbita, estados CS10→CS16 | 0,75 | 12 s |
| E2 | Saco vitelino, CGP cerca del alantoides | `cine3d_compose` + instancias celulares | geometría de alantoides y pared del saco | 0,75 | 20 s |
| E3 | Plegamiento craneocaudal y lateral | morfing SDF entre estados del embrión | **ingeniería nueva** (CS10–CS13), mayor riesgo | 0,75 | 22 s |
| E4 | Corte transversal ~T10 | `trunk_cross_section` (EP06-B) | paleta v3, rótulos v5 | adaptativa (1,0 si falla detalle) | 28 s |
| E5 | Distribución a 4,5 y 5,5 semanas | `trunk_cross_section` (S_corte_45/55) | transición entre estados | 0,75 | 22 s |
| E6 | Ruta completa como línea de luz | `trunk_cross_section` + ruta | trazo 3D animado | 0,75 | 22 s |
| E7 | Línea media resaltada | igual que E6 | encuadre fijo | 0,75 | 8 s |
| E8 | Acercamiento a una CGP del epitelio | `hindgut_tissue_v2` (A3) + transición multiescala | enlace E7→E8 | 0,75 (A3 validado: detalle 0,93) | 26 s |
Total ≈ 160 s → ≈ 3 840 fotogramas a 24 fps, vertical 1080×1920.

## 3. Presupuesto de GPU (medidas reales v5; A3 es el plano más caro conocido → cota superior)
- 3 840 fotogramas × 0,452 s (2 T4, 0,75) ≈ 29 min; con 1,0 en todo: ≈ 46 min. Con 80 % de eficiencia y una
  iteración de revisión por plano (×2): **≈ 1,2–2 h de cuota**, menos del 7 % de la semana gratuita.
- Previsualizaciones a 0,5 (no publicables) para aprobar cámara y tiempos: ≈ 0,25 s/f.
- Compilación de sombreadores: ≈ 135 s por mundo y sesión (caché en disco reutilizada dentro de la sesión).
- Cola persistente `gpu_cola.py` reanuda tras cortes de sesión (12 h máx.).

## 4. Fases y puntos de aprobación del director
1. **Estándar visual** (bloqueante): aprobar A3 v3 + rótulos v5 + límite de desenfoque como look del capítulo.
2. **Animática 3D** a 0,5 de los 8 planos con voz en caché (cámaras y tiempos). → aprobación.
3. **Ingeniería E2–E3** (alantoides, plegamiento). Si se retrasa, el resto no espera.
4. **Render final** perfil producción/máxima en Kaggle con QA automática (SSIM/tSSIM, oclusión de rótulos, glifos).
5. **Revisión científica** plano a plano (fuentes, rótulos, hipótesis) → **aprobación final** → entrega privada.

## 5. Control de calidad
- Temporal: tSSIM y parpadeo por plano; continuidad entre segmentos (ya bit a bit idéntica entre GPU).
- Rótulos: oclusión por profundidad (registro `qa_oclusion`), glifos disponibles, contraste.
- Científico: ficha por plano (estadio Carnegie, estructuras, fuentes), revisada por el director.

## 6. Riesgos
- E3 (plegamiento): riesgo de plazo y de fidelidad; se propone un prototipo aislado antes de comprometer fecha.
- Cuota: no confirmado si T4×2 consume doble; aun en ese caso, EP06 cabe en una semana.
- Cola de espera de GPU de Kaggle en horas punta: se planifica con margen.

## 7. Entregables previstos (privados, no en el repositorio)
MP4 final vertical Full HD (ES), versión sin rótulos (máster), capas de rótulos por idioma, ficha científica, informe de QA y medidas.
