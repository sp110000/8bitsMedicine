"""Biblioteca de eventos biológicos reutilizables (nivel MKR).

Cada evento declara: parámetros, condiciones iniciales, estados intermedios,
resultado visual y el plano cinematográfico que sugiere. El compilador los
traduce a primitivas BioScene (animate / events / fields / spotlights).
Ningún evento define magnitudes biológicas: su duración la marca la narración.
"""
from __future__ import annotations

# Transformaciones con nombre que cada componente sabe ejecutar: (parámetro, desde, hasta)
COMPONENT_PROGRAMS = {
    "meiotic_cell": {"condensation": ("stage", 0, 1), "replication": ("stage", 1, 2), "synapsis": ("stage", 2, 3),
                     "metaphase_I": ("stage", 3, 4), "homolog_segregation": ("stage", 4, 6), "metaphase_II": ("stage", 6, 7),
                     "sister_segregation": ("stage", 7, 9)},
    "fertilization": {"approach": ("stage", 0, 1), "fusion": ("stage", 1, 2), "pronuclei": ("stage", 2, 3.3),
                      "syngamy": ("stage", 3.3, 4)},
    "homolog_pair": {"replication": ("rep", 0, 1)},
    "embryo_sagittal": {"folding": ("fold", 0, 1), "growth": ("allantois", 0, 1)},
    "gonadal_ridge": {"growth": ("growth", 0, 1), "cords": ("cords", 0, 1)},
    "gonad_fate": {"differentiation": ("split", 0, 1), "maturation": ("detail", 0, 1)},
}

EVENTS = {
    # tipo: (descripción, parámetros, condición inicial, resultado, plano sugerido)
    "reveal":        ("Revelación progresiva de una estructura", ["subject"], "estructura oculta", "estructura visible", "establishing"),
    "highlight":     ("Atención visual sobre una estructura", ["subject"], "—", "iluminación selectiva", "medium"),
    "transform":     ("Transformación de una estructura (programa del componente)", ["subject", "program"], "estado A", "estado B", "hold"),
    "replication":   ("Replicación del ADN: dos cromátidas hermanas por cromosoma", ["subject"], "1 cromátida", "2 cromátidas", "medium"),
    "condensation":  ("Condensación de la cromatina en cromosomas", ["subject"], "cromatina laxa", "cromosomas", "medium"),
    "synapsis":      ("Apareamiento de homólogos", ["subject"], "homólogos separados", "pares (bivalentes)", "medium"),
    "segregation":   ("Segregación cromosómica (homólogos o hermanas)", ["subject", "program"], "pares en el ecuador", "polos opuestos", "medium"),
    "division":      ("División celular de un grupo de células", ["group"], "n células", "2n células", "medium"),
    "fusion":        ("Fusión de gametos / membranas", ["subject", "program"], "dos células", "una célula", "closeup"),
    "migration":     ("Migración celular por una trayectoria anatómica", ["group", "path"], "origen", "destino", "follow"),
    "chemotaxis":    ("Desplazamiento orientado por gradiente", ["group", "targets"], "dispersas", "en la diana", "follow"),
    "differentiation": ("Cambio de identidad celular", ["group", "to"], "tipo A", "tipo B", "medium"),
    "apoptosis":     ("Muerte celular programada", ["group"], "viva", "eliminada", "closeup"),
    "binding":       ("Unión ligando-receptor", ["group"], "receptor libre", "receptor ocupado", "closeup"),
    "signaling":     ("Difusión de una señal desde una fuente", ["source", "to"], "sin señal", "gradiente", "medium"),
    "folding":       ("Plegamiento de una lámina/embrión", ["subject"], "plano", "plegado", "establishing"),
    "growth":        ("Crecimiento / remodelación", ["subject", "program"], "pequeño", "grande", "hold"),
    "attach":        ("Células ligadas a un tejido que se deforma", ["group", "anchor"], "—", "siguen al tejido", None),
}

ALIASES = {"replication": "replication", "condensation": "condensation", "synapsis": "synapsis", "folding": "folding"}


def program_for(component_type, ev):
    """Resuelve (parámetro, desde, hasta) para un evento sobre un componente."""
    progs = COMPONENT_PROGRAMS.get(component_type, {})
    name = ev.get("program") or ALIASES.get(ev["type"]) or ev["type"]
    if name not in progs:
        raise KeyError(f"el componente '{component_type}' no sabe ejecutar '{name}' (programas: {sorted(progs)})")
    p, a, b = progs[name]
    return p, ev.get("from", a), ev.get("to", b)
