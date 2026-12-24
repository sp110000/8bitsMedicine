# Muestra de pronunciación · Capítulo 01 · V4
- **Voz:** 8BM Voice V1 (Qwen3-TTS Base en modo clonación, con la referencia oficial). Semillas 100 a 113. CPU, fp32.
- **Contenido:** 14 términos pendientes, cada uno dentro de una frase corta. El texto científico (capa 1) y el texto para síntesis (capa 2) están en `terminos.json`.
- **Audio:** MP3 de 62 s, normalizado a −16 LUFS. Está en Drive (id `1huJ9jilRyBKQJPf6CwPpU_qLSu0jCQM8`), con SHA-256 `565b2346…e1f2`, verificado tras volver a descargarlo. No se guarda en Git.
- **Estado:** pendiente de la escucha del director. El ASR no es árbitro.
- **Incidencia:** el primer intento falló por el modo sin conexión de huggingface_hub (una comprobación de transformers). Se repitió sin ese modo, con el mismo motor, la misma revisión y los mismos pesos en caché.
