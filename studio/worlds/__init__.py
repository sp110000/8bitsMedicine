"""Registro de MUNDOS biológicos persistentes y reutilizables.

Un mundo es un objeto con la interfaz:
    scene() → árbol de nodos SDF (datos)          state(t) → estado del mecanismo en t (s)
    apply(renderer, state)                        anchors(state) → {nombre: punto 3D} para cámara y rótulos
    CLASSIFICATION (dict)                         FEATURE (tamaño característico) · METERS_PER_UNIT
Los planos (studio/render/shot.py) sólo referencian mundos por nombre y parámetros declarativos: nunca código.
"""
from __future__ import annotations

import numpy as np

_REGISTRY = {}


def register(name, factory, scale, description, classification, feature, meters_per_unit, params=None, anchors=None,
             assets=None, profiles=("cinematic",), sources=None):
    """anchors: nombres de anclas estáticos (None = dependen de los parámetros); assets: fichas moleculares requeridas;
    profiles: perfiles de render que este mundo sabe alimentar; sources: patrones (relativos a studio/) del código y
    los datos que determinan su geometría (entran en el hash de contenido de sus planos)."""
    _REGISTRY[name] = {"factory": factory, "scale": scale, "description": description, "classification": classification,
                       "feature": feature, "meters_per_unit": meters_per_unit, "params": params or {},
                       "anchors": list(anchors) if anchors is not None else None, "assets": list(assets or []),
                       "profiles": list(profiles), "sources": list(sources) if sources else None}


def get(name):
    if name not in _REGISTRY:
        raise KeyError(f"capacidad faltante — mundo '{name}' no existe (disponibles: {sorted(_REGISTRY)})")
    return _REGISTRY[name]


def catalog():
    return {k: {kk: vv for kk, vv in v.items() if kk != "factory"} for k, v in _REGISTRY.items()}


def build(name, params=None):
    w = get(name)
    obj = w["factory"](**(params or {}))
    obj.FEATURE = getattr(obj, "FEATURE", w["feature"]); obj.METERS_PER_UNIT = getattr(obj, "METERS_PER_UNIT", w["meters_per_unit"])
    return obj


from .static import StaticWorld  # noqa: E402


def _kinesin(**p):
    from ..molecular.kinesin import KinesinWorld
    return KinesinWorld(**p)


def _static(**p):
    return StaticWorld(**p)


class MotilityAssayWorld:
    """Ensayo de motilidad in vitro (cubreobjetos + microtúbulos inmovilizados + kinesina-GFP). Sólo lo consume el
    perfil MICROSCOPY (studio/render/microscopy.py): no tiene geometría SDF ni anclas 3D."""
    FEATURE = 100.0; METERS_PER_UNIT = 1e-9

    def __init__(self, **p):
        self.p = p

    def scene(self):
        raise NotImplementedError("este mundo sólo se representa con el perfil microscopy")

    def state(self, t):
        return {"t": t, "events": []}

    def anchors(self, st):
        return {}


def _register_defaults():
    from ..molecular.kinesin import CLASSIFICATION as KC
    register("kinesin_transport", _kinesin, "molecular",
             "Kinesina-1 transportando una mitocondria sobre un microtúbulo (PDB 4HNA; ciclo mano sobre mano)",
             KC, feature=4.0, meters_per_unit=1e-9, params={"step_s": "segundos por paso (visual)", "start_site": "dímero inicial"},
             anchors=["cabeza_unida", "cabeza_libre", "conector_cuello", "tallo", "trak_miro", "atp", "microtubulo",
                      "membrana_mitocondrial", "tubulina_alfa", "tubulina_beta", "extremo_mas", "extremo_menos"],
             assets=["tubulin_ab_4hna", "kinesin_head_4hna", "atp_pubchem_5957"], profiles=("cinematic", "microscopy"),
             sources=["molecular/*.py", "render/microscopy.py", "../data/molecular/*.json"])
    register("kinesin_motility_assay", lambda **p: MotilityAssayWorld(**p), "molecular (in vitro)",
             "Ensayo de motilidad de molécula única: kinesina-GFP sobre microtúbulos fluorescentes (TIRF)",
             {"motores": "modelo estocástico de pasos (8,2 nm, esperas exponenciales), aterrizaje, recorrido y fotoblanqueo",
              "óptica": "PSF de Airy, ruido de Poisson y de lectura"}, feature=100.0, meters_per_unit=1e-9, anchors=[],
             profiles=("microscopy",), sources=["render/microscopy.py"])
    from .trunk_section import CLASSIFICATION as TSC, TrunkSectionWorld
    register("trunk_cross_section", lambda **p: TrunkSectionWorld(**p), "embrionaria (tejidos)",
             "Bloque 3D de tronco embrionario humano con corte transversal (≈ T10, CS16): EP06",
             TSC, feature=30.0, meters_per_unit=1e-6, params={"thickness": "µm", "pgc": "mostrar CGP ilustrativas"},
             anchors=["tubo_neural", "notocorda", "aorta_dorsal", "fibras_autonomas", "mesenterio_dorsal", "intestino",
                      "mesonefros", "mesonefros_der", "conducto_mesonefrico", "cresta_gonadal", "cresta_gonadal_der", "epitelio_celomico", "celoma",
                      "ganglio_espinal", "pared_corporal", "linea_media", "cgp_cresta", "centro"],
             sources=["worlds/trunk_section.py"])
    from .pgc_micro import CLASSIFICATION as PMC, PGCMicroWorld
    register("pgc_microenvironment", lambda **p: PGCMicroWorld(**p), "celular (tejido)",
             "CGP en el mesénquima subepitelial de la cresta gonadal: membrana, núcleo, epitelio celómico, membrana basal (EP06)",
             PMC, feature=3.0, meters_per_unit=1e-6, params={"speed": "µm/s de pantalla", "seed": "", "z_cut": "µm"},
             anchors=["cgp", "nucleo", "nucleolo", "membrana_plasmatica", "protrusion", "membrana_basal", "epitelio_celomico",
                      "celula_mesenquimatosa", "matriz_extracelular", "centro"],
             sources=["worlds/pgc_micro.py"])
    from .chromatin_world import CLASSIFICATION as CHC, ChromatinWorld
    register("chromatin_nucleus", lambda **p: ChromatinWorld(**p), "molecular (cromatina)",
             "Fibra de cromatina con nucleosomas de PDB 1KX5 y ADN B continuo; fluctuación y respiración del nucleosoma",
             CHC, feature=1.5, meters_per_unit=1e-9, params={"seed": "", "n": "nucleosomas", "breathe": "índice del que respira"},
             anchors=["nucleosoma", "adn_respiracion", "octamero", "fibra", "adn_conector", "centro"], assets=["nucleosome_1kx5"],
             sources=["worlds/chromatin_world.py", "molecular/chromatin.py", "render/dna_glsl.py", "../data/molecular/nucleosome_1kx5.json"])
    from .molecular_profiles import CLASSIFICATION as MPC, MolecularProfileWorld
    register("perfiles_moleculares", lambda **p: MolecularProfileWorld(**p), "molecular (perfiles de representación)",
             "La misma estructura experimental (nucleosoma 1KX5) en perfiles convencional, superficie, atómico y orgánico",
             MPC, feature=1.0, meters_per_unit=1e-9, params={"perfil": "convencional|superficie|atomico|organico",
                                                             "spin_deg_s": "giro de presentación", "tilt_deg": "", "phase_deg": ""},
             anchors=["centro", "adn", "octamero"],
             assets=["nucleosome_1kx5", "nucleosome_1kx5_atomico", "nucleosome_1kx5_organico"],
             sources=["worlds/molecular_profiles.py", "molecular/chromatin.py", "../data/molecular/nucleosome_1kx5.json",
                      "../data/molecular/nucleosome_1kx5_atomico.json", "../data/molecular/nucleosome_1kx5_organico.json"])
    from .organelle_world import CLASSIFICATION as OGC, OrganelleWorld
    register("organulos", lambda **p: OrganelleWorld(**p), "celular (orgánulos)",
             "Orgánulos 3D procedurales: mitocondria (crestas lamelares), aparato de Golgi con vesículas y RE rugoso con ribosomas",
             OGC, feature=0.05, meters_per_unit=1e-6, params={"mitos": "[{a, b, r, cristae, seed, bend, section}]",
                                                             "golgi": "[{c, n, r, cisternae, pitch, curv_r, seed}]",
                                                             "er": "[{c, n, r, sheets, pitch, seed}]"},
             anchors=None, sources=["worlds/organelle_world.py", "render/organelle_glsl.py", "render/endomembrana_glsl.py"])
    from .bilayer_world import CLASSIFICATION as BLC, BilayerWorld
    register("bicapa_lipidica", lambda **p: BilayerWorld(**p), "molecular (membrana)",
             "Bicapa lipídica 3D: fosfolípidos individuales con dos colas (una con codo cis), colesterol, glucolípidos "
             "externos y proteínas transmembrana de 7 hélices", BLC, feature=1.0, meters_per_unit=1e-9,
             params={"half": "semilados del parche (nm)", "area_nm2": "área por lípido", "chol": "fracción de colesterol",
                     "glyco": "fracción de glucolípidos (hemicapa externa)", "proteins": "[[x, z, radio nm], …]", "seed": ""},
             anchors=["centro", "hemicapa_externa", "hemicapa_interna", "nucleo_hidrofobico", "proteina"],
             sources=["worlds/bilayer_world.py", "render/bilayer_glsl.py"])
    from .tissue_micro import CLASSIFICATION as TMC, TissueMicroWorld
    register("hindgut_tissue", lambda **p: TissueMicroWorld(**p), "tisular 3D (microambiente)",
             "Microambiente 3D del intestino posterior: epitelio, membrana basal, mesénquima, matriz y CGP migratoria "
             "deformable; cámara dentro del tejido (directiva 9)",
             TMC, feature=3.0, meters_per_unit=1e-6, params={"speed": "µm/s de pantalla (acelerado)", "seed": "",
                                                              "clear_path": "puntos del camino de cámara (sin células)"},
             anchors=["cgp", "nucleo", "protrusion", "membrana_basal", "epitelio", "mesenquima", "matriz_extracelular", "centro"],
             sources=["worlds/tissue_micro.py", "render/tissue_glsl.py"])
    from .tissue_organic import CLASSIFICATION as TOC, TissueOrganicWorld
    register("hindgut_tissue_v2", lambda **p: TissueOrganicWorld(**p), "tisular 3D orgánico (v2)",
             "Microambiente del intestino posterior con célula orgánica v2 (microestructura, interior volumétrico) y "
             "matriz en red horneada; conserva v1 para comparativas",
             TOC, feature=3.0, meters_per_unit=1e-6, params={"speed": "µm/s de pantalla (acelerado)", "seed": "",
                                                              "clear_path": "puntos del camino de cámara (sin células)"},
             anchors=["cgp", "nucleo", "protrusion", "membrana_basal", "epitelio", "mesenquima", "matriz_extracelular", "centro"],
             sources=["worlds/tissue_organic.py", "worlds/tissue_micro.py", "render/tissue_glsl.py", "render/cell_glsl.py",
                      "render/ecm_bake.py"])
    from .cell_landscape import CLASSIFICATION as CLC, CellLandscapeWorld
    register("cell_landscape", lambda **p: CellLandscapeWorld(**p), "mesoescala (molecular-celular)",
             "Paisaje molecular de una región de célula eucariota: membrana, actina, clatrina, mitocondria, RE rugoso, "
             "microtúbulos, envoltura nuclear y citosol abarrotado (colores convencionales)",
             CLC, feature=6.0, meters_per_unit=1e-9, params={"seed": "", "slab": "grosor de la lámina (nm)", "density": "factor 0–1"},
             anchors=["membrana_plasmatica", "actina", "clatrina", "mitocondria", "crestas", "microtubulo", "reticulo_endoplasmatico",
                      "ribosoma_re", "envoltura_nuclear", "poro_nuclear", "cromatina", "vesicula", "citosol", "centro"],
             assets=["tubulin_ab_4hna"],
             sources=["worlds/cell_landscape.py", "molecular/surface.py", "molecular/assets.py", "../data/molecular/*.json"])
    register("cine3d_compose", _static, "cualquiera",
             "Escenario compuesto con entidades de la biblioteca cine3d (embrión CS16, saco vitelino, tejidos…)",
             {"structures": "según la ficha de cada entidad (library.catalog())"}, feature=1.0, meters_per_unit=None,
             params={"entities": "lista de entidades cine3d", "mechanism": "mecanismo cine3d opcional"},
             sources=["worlds/static.py", "cine3d/library.py", "cine3d/masters/*.py", "cine3d/mechanisms.py",
                      "render/malla_sdf.py", "../data/mallas/registro.json", "../data/volumes/*.json"])

    from .cap01_pilotos import registrar as _reg_pilotos
    _reg_pilotos(lambda n, f, sc, d, c, fe, m: register(n, f, sc, d, c, fe, m, sources=["worlds/cap01_pilotos.py"]))


_register_defaults()
