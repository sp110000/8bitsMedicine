"""BySP Studios V11 · núcleo de producción industrial.

manifest  → carga y valida manifiestos declarativos (JSON/YAML + JSON Schema versionado; nunca código)
compiler  → resuelve mundos, activos, mecanismos, backends y capacidades faltantes; produce el plan de trabajos
jobs      → cola persistente SQLite (dependencias, arrendamientos, reanudación, cancelación, reintentos, atascos)
cas       → almacén direccionado por contenido (SHA-256) y caché por etapa
budget    → estimación de cómputo a partir de mediciones reales registradas (nunca cifras inventadas)
worker    → ejecuta trabajos en subprocesos con latido; runner → manejadores registrados (lista cerrada)
"""
