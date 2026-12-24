# Migración de identidad: 8bitsMedicine → BySP Studios (V11)

| Capa | Nombre nuevo | Alias que siguen funcionando |
|---|---|---|
| Institucional | **BySP Studios** | «8bitsMedicine», «8bitsMedicine Studio» (en documentos históricos) |
| Digital (repositorio, carpeta de Drive, cuentas) | **BySPStudios** | `8bitsMedicine` |
| Técnica (servidor MCP, paquetes, etiquetas) | **bysp-studios** | `8bm` |

Código: `studio/config.py` (`STUDIO_NAME`, `DIGITAL_ID`, `TECH_ID`, `LEGACY_NAMES`, `env()`).

## Qué cambió (commit «V11 identidad», ffb524c)
- **Variables de entorno**: `BYSP_*` con prioridad; `BITS_*` se sigue aceptando (`config.env`).
- **Drive**: carpeta raíz `MyDrive/BySPStudios`. Si no existe y sí existe la histórica `MyDrive/8bitsMedicine`,
  se sigue usando la histórica. No se mueve ni se renombra nada en Drive de forma automática: eso lo decide el titular.
- **MCP**: servidor `bysp-studios` 11.0.0-dev; recursos `bysp://…` y alias `8bm://…`.
- **Cuaderno**: `BySPStudios_Colab.ipynb` (renombrado con `git mv`, historial conservado). `8bitsMedicine_Studio_Colab.ipynb`
  queda como cuaderno puente que remite al nuevo.
- Web/PWA, docstrings, cabeceras de exportación y CTA por defecto con la nueva identidad.

## Qué NO cambió (a propósito)
- Paquete Python `studio` (el nombre técnico del módulo no forma parte de la identidad pública).
- Motores LEGACY / cine / cine3d: solo textos; diff verificado sin cambios funcionales.
- IDs de episodios `8bm:…`, la voz «8BM Voice V1», rutas históricas en Drive y episodios aprobados.
- Historial de git (no se reescribe).

## Repositorio en GitHub
Renombrar `sp110000/8bitsmedicine` → `BySPStudios` es el último paso de V11, después de todos los pushes.
GitHub redirige las URL antiguas (web, clone, API) al nombre nuevo. Resultado del intento y, si fue denegado,
la acción mínima del titular: ver `docs/v11/ESTADO.md`.

## Verificación
`tests/test_brand.py` y `tests/test_integration.py` (25/25 tras la migración).
