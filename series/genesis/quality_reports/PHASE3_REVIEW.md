# Fase 3 — Revisión de las pruebas cinematográficas (autoevaluación para el director)

QA automático: **5/5 técnico OK** (1080×1920, 24 fps, 8,0 s, H.264 yuv420p, decodificación completa, sin negros ni
saltos). Originalidad: **10/10 pares ORIGINAL**; umbrales calibrados con 15 pares positivos (100 % detectados) y
10 negativos (0 % falsos positivos) — `originality_calibration.json`. **Esto no es una aprobación**: la aprobación
es creativa y humana.

| Prueba | Qué funciona | Qué NO alcanza aún el estándar «hiperrealista» |
|---|---|---|
| A Órbita | Terminador, Rayleigh en el limbo, nubes con sombra, glint oceánico, P01 reproducible (SHA-256 guardado) | Continentes de fbm genérico; nubes sin volumen; sin estrellas visibles con esta exposición |
| B Valle | Erosión aparente, meandros, reflejo de agua, perspectiva aérea, sombras de sol | Laderas sobreexpuestas y grises; vegetación como textura, no árboles; se nota la baja resolución interna |
| C Asentamiento | Luz motivada (fuego ~1 800 K + crepúsculo), contraluz y sombras largas, recolectores llegando | Humanos SDF estilizados (siluetas aceptables, no fotorrealistas); llama procedural simple; bandas tenues en el horizonte |
| D Mecanismo | Cinemática exacta (24→40, ω₂=−ω₁N₁/N₂, acarreo), latón/acero GGX, DOF físico, grúa causa→efecto | Sin numerales en las ruedas; dientes trapezoidales (no evolvente exacta); sin motion blur |
| E Laboratorio | Cinemática inversa real, placas SBS de 96 pocillos, ciclo estante→lector con LED de lectura | Aspecto «render de producto» plano; pocos objetos; algunos píxeles con fallos de marcha (mitigados) |

**Veredicto propio**: las 5 pruebas demuestran diversidad visual real y ciencia correcta en pantalla, con calidad de
*previsualización cinematográfica avanzada*, **no** de CGI hiperrealista final. Las causas principales son medibles:
CPU sin GPU (resolución interna 432–540 px de ancho) y ausencia de pipeline de personajes y vegetación instanciada.

## Decisiones que necesito del director
1. ¿Se aprueba esta gramática visual como base (aunque no la calidad final)?
2. ¿Autoriza usar Kaggle/Colab GPU (gratuito, dentro de sus condiciones) para renders nativos 1080×1920 con ss=2?
3. ¿Autoriza incorporar Blender (GPL, local) + recursos CC0 para humanos en primer plano (P06) y multitudes (P05)?
4. ¿Se aprueban los 30 guiones y el nombre del planeta (Thalassa)?
