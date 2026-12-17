"""Perfiles de render de la ruta industrial (directriz v5 del director).

- "produccion" (provisional): resolución interna 0,75 → reescalado Lanczos-3 a la salida Full HD.
  Medido en Kaggle v4 (A3, 240 fotogramas): SSIM 0,971 y tSSIM 0,942 frente a 1,0.
- "maxima": resolución interna 1,0 (Full HD nativo). Obligatorio para planos con estructura fina que la escala
  adaptativa (scripts/escala_adaptativa.py) marque como sensibles.
Un `internal_scale` declarado en el spec manda sobre el perfil (decisión explícita por plano).
"""
PERFILES = {"produccion": {"internal_scale": 0.75}, "maxima": {"internal_scale": 1.0}}
PERFIL_POR_DEFECTO = "produccion"


def aplicar(spec, perfil=None):
    perfil = perfil or PERFIL_POR_DEFECTO
    if perfil not in PERFILES:
        raise ValueError(f"perfil desconocido: {perfil} (opciones: {', '.join(PERFILES)})")
    out = dict(spec)
    if "internal_scale" not in spec:
        out.update(PERFILES[perfil])
    return out
