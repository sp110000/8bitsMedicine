"""Sistema transversal de registros de evidencia (Fase A, 2026-12). Reutilizable en toda la biblioteca.

Cada plano animado y cada mecanismo declaran de dónde viene lo que se muestra: registro, dominio de la
observación, especie, sistema experimental y referencias. Regla central: **una animación no puede
transmitir más certeza que su fuente**. El módulo no depende del motor de render.

Registros, de mayor a menor certeza:
  1A  observación humana documentada (forma o posición observadas en especímenes, imágenes o tejido)
  1B  reconstrucción dinámica basada en observaciones humanas (movimiento o secuencia interpolados)
  2   modelo animal
  3   modelo celular humano (in vitro: células madre, organoides, líneas)
  4   inferencia (extrapolación razonada entre especies o sistemas)
  5   hipótesis (propuesta sin demostración)
  6   desconocido (se muestra como vacío, no se inventa)
"""
from __future__ import annotations

VERSION = "1.0"

REGISTERS = {
    "1A": "observación humana documentada",
    "1B": "reconstrucción dinámica basada en observaciones humanas",
    "2": "modelo animal",
    "3": "modelo celular humano",
    "4": "inferencia",
    "5": "hipótesis",
    "6": "desconocido",
}
ORDER = list(REGISTERS)  # índice menor = más certeza

SHORT = {"1A": "observación humana", "1B": "reconstrucción dinámica", "2": "modelo animal",
         "3": "modelo celular humano", "4": "inferencia", "5": "hipótesis", "6": "no se conoce"}

DOMAINS = {
    "embrionario": "embrión o feto (especímenes, imágenes, colecciones)",
    "clinico": "observación clínica in vivo (ecografía, exploración, imagen)",
    "anatomopatologico": "tejido patológico (biopsia, pieza quirúrgica, inmunohistoquímica)",
    "experimental": "experimento en organismo modelo",
    "in_vitro": "cultivo celular, organoide o sistema acelular",
    "estructural": "estructura molecular (cristalografía, crio-EM)",
}


class EvidenceError(ValueError):
    pass


def _norm_reg(r):
    r = str(r).upper().strip()
    if r not in REGISTERS:
        raise EvidenceError(f"registro de evidencia '{r}' desconocido (válidos: {ORDER})")
    return r


def declare(register, domain, species=None, system=None, refs=(), note=""):
    """Declaración de evidencia de un mecanismo o de un plano. Devuelve un dict validado."""
    r = _norm_reg(register)
    if domain not in DOMAINS:
        raise EvidenceError(f"dominio '{domain}' desconocido (válidos: {sorted(DOMAINS)})")
    refs = list(refs or [])
    if r in ("2", "3") and (not species or not system):
        raise EvidenceError(f"el registro {r} exige especie y sistema experimental")
    if r in ("1A", "1B") and species not in (None, "humano"):
        raise EvidenceError(f"el registro {r} es humano por definición (especie declarada: {species})")
    if ORDER.index(r) <= ORDER.index("4") and not refs:
        raise EvidenceError(f"el registro {r} exige al menos una referencia")
    return {"register": r, "domain": domain, "species": species or ("humano" if r in ("1A", "1B") else None),
            "system": system, "refs": refs, "note": note}


def more_certain(a, b):
    """True si el registro a declara MÁS certeza que b."""
    return ORDER.index(_norm_reg(a)) < ORDER.index(_norm_reg(b))


def check_shot(shot, mech_decl=None, required=False):
    """Valida el bloque `evidence` de un plano frente a la declaración de su mecanismo.
    Devuelve la lista de errores (vacía si es válido). Nunca modifica el plano."""
    errs = []
    ev = shot.get("evidence")
    ts = float((shot.get("mechanism") or {}).get("params", {}).get("time_scale", shot.get("time_scale", 1.0)))
    if abs(ts - 1.0) > 1e-6 and not shot.get("time_note"):
        errs.append(f"time_scale={ts}: falta `time_note` (p. ej. «cámara lenta ×{1 / ts:.0f}» o «tiempo comprimido»)")
    if ev is None:
        if required and mech_decl is not None:
            errs.append("el plano muestra un mecanismo y no declara `evidence`")
        return errs
    try:
        d = declare(ev.get("register"), ev.get("domain"), ev.get("species"), ev.get("system"), ev.get("refs"), ev.get("note", ""))
    except EvidenceError as e:
        return errs + [str(e)]
    if mech_decl is not None and more_certain(d["register"], mech_decl["register"]):
        errs.append(f"sobrecerteza: el plano declara {d['register']} pero su mecanismo solo alcanza {mech_decl['register']} "
                    f"({REGISTERS[mech_decl['register']]})")
    return errs


def badge(ev):
    """Texto breve para pantalla: «1B · reconstrucción dinámica · humano»."""
    if not ev:
        return ""
    r = _norm_reg(ev["register"]); sp = ev.get("species") or ("humano" if r in ("1A", "1B") else "")
    return " · ".join(x for x in (r, SHORT[r], sp) if x)
