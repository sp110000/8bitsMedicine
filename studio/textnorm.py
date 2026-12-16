"""Normalización de texto médico en español para TTS.

El G2P (eSpeak-NG, sólo como fonemizador) lee mal siglas, unidades y genes.
Aquí se expanden antes de sintetizar. El léxico es ampliable con
projects/lexicon.json  →  {"PGC": "células germinales primordiales"}.
"""
import json, re
from .config import ROOT

BASE_LEXICON = {
    "ADN": "a de ene", "ARN": "a erre ene", "ARNm": "a erre ene mensajero",
    "PGC": "células germinales primordiales", "PGCs": "células germinales primordiales",
    "CGP": "células germinales primordiales", "CGPs": "células germinales primordiales",
    "BMP4": "be eme pe cuatro", "BMP8b": "be eme pe ocho be", "SCF": "ese ce efe",
    "c-KIT": "ce kit", "KIT": "kit", "c-Kit": "ce kit", "SDF-1": "ese de efe uno", "CXCR4": "ce equis ce erre cuatro",
    "BLIMP1": "blimp uno", "Blimp1": "blimp uno", "PRDM1": "pe erre de eme uno",
    "SOX17": "sox diecisiete", "OCT4": "oct cuatro", "Oct4": "oct cuatro", "NANOS3": "nanos tres",
    "DAZL": "dazl", "VASA": "vasa", "TNF": "te ene efe", "IL-6": "interleucina seis",
    "VIH": "ve i hache", "UCI": "u ce i", "OMS": "o eme ese", "SNC": "sistema nervioso central",
    "ECG": "electrocardiograma", "EEG": "electroencefalograma", "IRM": "resonancia magnética",
    "TC": "tomografía computarizada", "i.v.": "intravenoso", "IV": "intravenoso",
    "8bitsMedicine": "ocho bits medicine", "aprox.": "aproximadamente", "Fig.": "figura", "p. ej.": "por ejemplo", "vs.": "versus",
    "Dr.": "doctor", "Dra.": "doctora", "sem.": "semana",
    # V11 · biología celular y molecular
    "kinesina-1": "kinesina uno", "dineína-1": "dineína uno", "ATP": "a te pe", "ADP": "a de pe", "GTP": "ge te pe",
    "GDP": "ge de pe", "TRAK": "trak", "KIF5": "kif cinco", "KIF5B": "kif cinco be",
}
UNITS = {
    "µm": "micras", "μm": "micras", "mm": "milímetros", "cm": "centímetros", "mg": "miligramos",
    "kg": "kilogramos", "ml": "mililitros", "mL": "mililitros", "mmHg": "milímetros de mercurio",
    "lpm": "latidos por minuto", "°C": "grados", "%": "por ciento",
}
ORDINAL = {1: "primera", 2: "segunda", 3: "tercera", 4: "cuarta", 5: "quinta", 6: "sexta",
           7: "séptima", 8: "octava", 9: "novena", 10: "décima"}

def load_lexicon():
    lex = dict(BASE_LEXICON)
    f = ROOT / "projects" / "lexicon.json"
    if f.exists():
        lex.update(json.loads(f.read_text(encoding="utf-8")))
    return lex

def normalize(text: str, lexicon=None) -> str:
    lex = lexicon or load_lexicon()
    t = text.replace("\n", " ")
    # 6.ª semana → sexta semana
    t = re.sub(r"\b(\d{1,2})\s?\.?[ªa]\b", lambda m: ORDINAL.get(int(m.group(1)), m.group(0)), t)
    for k in sorted(lex, key=len, reverse=True):
        t = re.sub(r"(?<![\w-])" + re.escape(k) + r"(?![\w-])", lex[k], t)
    for u in sorted(UNITS, key=len, reverse=True):
        t = re.sub(r"(\d)\s?" + re.escape(u) + r"(?!\w)", r"\1 " + UNITS[u], t)
    t = re.sub(r"(\d),(\d)", r"\1 coma \2", t)          # decimales españoles
    t = re.sub(r"(\d)\s?[–-]\s?(\d)", r"\1 a \2", t)     # rangos 4-6 → 4 a 6
    return re.sub(r"\s+", " ", t).strip()

def split_sentences(text: str):
    parts = re.split(r"(?<=[.!?;:])\s+", text.strip())
    return [p for p in parts if p.strip()]
