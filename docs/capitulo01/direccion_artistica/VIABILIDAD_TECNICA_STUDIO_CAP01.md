# Informe de viabilidad técnica · Capítulo 01 frente a las capacidades actuales de Studio
Estado: **diagnóstico; no se ha modificado el motor, no se ha implementado ningún modelo y no se ha renderizado nada**.

**Método.** He leído el código de `studio/cine3d/` (`library.py`, `mechanisms.py`, `looks.py`, `director.py`, `sdf.py`, `renderer.py`) y la documentación V8, V8.1 y V8.1.2 de este repositorio. Las cifras de rendimiento proceden de esos documentos (medidas en sesiones anteriores, 4 CPU sin GPU); **no se han vuelto a medir hoy**.

## 1. Lo que el motor hace hoy (verificado en el código)
| Capacidad | Detalle | Fuente |
|---|---|---|
| Trazador SDF en GLSL generado desde datos | Lista blanca de primitivas, translucidez en dos pasadas, sombras suaves, oclusión ambiental, cortes anatómicos animados | `sdf.py`, `renderer.py`; V8.1 §2 |
| Resolución y salida | Interna 540×960 → 1080×1920 (×2, vecino más próximo) o 2160×3840 (`master4k`); 24 fps; H.264 CRF 16; máster PNG reanudable | `director.py`; V8.1 §7 |
| Looks | `atlas` (por defecto), `biolum`, `dramatico` | `looks.py` |
| Entidades | `embryo_cs13`, `amnion`, `yolk_sac`, `allantois`, `tissue_block`, `cell_population` (pgc, mesen, epi, rbc), `vessel`, `ecm_fibers`, `lipid_bilayer`, `receptor_population` (KIT), `ligand_population` (SCF), `particles`, `mitochondrion`, `neonate` (silueta), `asset` (importación con licencia) | `library.py` |
| Mecanismos | `tejido` (epitelio, mesénquima, CGP que migran por una polilínea, eritrocitos con flujo), `union_scf_kit` (unión, dimerización, autofosforilación, señal), `ninguno` | `mechanisms.py` |
| CGP | Citoplasma translúcido, pseudópodo animado (`mot`), núcleo excéntrico y nucléolo. El shader admite `div` (división) y `apo` (encogimiento irregular) por instancia, **sin mecanismo que los controle** | `sdf.py` |
| Cámara | órbita, dolly, travelling, grúa, seguimiento de una célula, fija, ruta; cámara en mano determinista; FOV/roll por claves | `director.py`; DIRECCION_3D |
| Transiciones | corte, disolución tramada, fundido, zoom a través | DIRECCION_3D |
| Rótulos | ≤ 8 por plano, anclados en 3D, con ventana de tiempo; `caption`, `scale_bar`, `time_note`; fuente propia del motor | `director.py` |
| Límites de un plan | ≤ 40 planos, ≤ 30 s por plano, **≤ 180 s por plan**, ≤ 12 escenas, narración ≤ 600 caracteres por plano | `director.py` (LIMITS) |
| Instancias | ≤ 160 (células o moléculas) | V8.1 §2 |
| Ciencia | Bloque `science` con `requires` → `missing_capabilities` (nunca sustituye por geometría genérica) | DIRECCION_3D |
| Marca | 8BM animada y cierre de 1,8 s, compuestos sobre el vídeo montado | MARCA.md |
| Voz integrada | Kokoro (`kokoro:em_alex`). **8BM Voice V1 no está integrada** (pendiente de autorización; no se integra en esta fase) | V8.1.2 |

**Rendimiento documentado:** 5,3-5,9 s por fotograma en perfil cinematográfico (ss = 2) con 4 CPU. Un episodio de unos 3 min (≈4300 fotogramas) supondría, por extrapolación sin medición, **≈6-7 h de CPU**. El capítulo completo (≈43 min), unas 90-100 h. Con GPU se esperaría mucho menos, pero **no está medido**.

## 2. Encaje de la obra con el motor
| Bloque | Episodios | Cobertura | Comentario |
|---|---|---|---|
| Prólogo y cierre | 00, 15 | **Baja** | Falta el embrión CS15-16, el latido, los escenarios de evidencia y la incertidumbre por región |
| Identidad y cronología | 01, 02 | Baja-media | La línea temporal y las cartelas son capa gráfica (no 3D) |
| Origen y especificación | 03, 04, 05 | **Muy baja** | No hay disco ni estría, variantes de especie, placa de cultivo ni interior nuclear |
| Viaje anatómico | 06-09 | **Media-alta** | Embrión CS13 con corte, mesenterio, aorta y crestas; CGP con pseudópodos; partículas; SCF-KIT. Faltan el plegamiento, la membrana basal, la integrina, CXCR4, el gradiente programado y la apoptosis animada |
| Colonización | 10 | Baja-media | Faltan las células de soporte, Sertoli y el embrión CS15-16 |
| Epigenética | 11, 12 | **Nula** | Interior nuclear, ADN, metilos, cromosomas e impronta: nada existe |
| Clínica | 13, 14 | Baja | Silueta del recién nacido; faltan el teratoma esquemático, las localizaciones, los paneles y GCNIS |

## 3. Requisitos de desarrollo (no se implementan ahora; propuesta para autorización)
Ordenados por impacto en la obra, con el tipo de cambio entre corchetes:
1. **Rampa de material durazno para las CGP.** [cambio de datos de `looks.py` = cambio de motor]. Imprescindible para la identidad aprobada.
2. **Embrión CS15-16** (entidad o parámetro de estadio de `embryo_cs13`) [biblioteca].
3. **Sistema de registros de evidencia** [director y composición]:
   - **«Ghost»:** opacidad y contorno discontinuo por entidad o grupo de instancias. Hoy la translucidez es por material.
   - **Volumen difuso por región:** `fog` existe solo por escena.
   - **Virado por plano:** el código lee `s.get("look")` en `_shot_frame`, pero el validador no lo documenta ni lo comprueba ⚑. Hay que verificarlo antes de usarlo.
   - **Iconos de evidencia y marco de laboratorio:** capa de composición, como la marca.
4. **Disco embrionario bilaminar/trilaminar con estría** y variantes de especie (cilindro de ratón, disco de cerdo, disco de macaco con amnios) [biblioteca].
5. **Placa de cultivo y agregado de hPGCLC** [biblioteca].
6. **Interior nuclear:** envoltura, cromatina, doble hélice con CpG y metilos, glifos de factores [biblioteca + mecanismo «desmetilación»].
7. **Mecanismos nuevos:**
   - latido;
   - plegamiento del disco;
   - división (`div`);
   - apoptosis (`apo`, solo en el escenario del ratón);
   - desvanecimiento por instancia;
   - gradiente de partículas con fuente;
   - BMP→SMAD→núcleo;
   - CXCL12-CXCR4;
   - envoltura por células de soporte.

   [mecanismos]
8. **Cromosomas homólogos con sellos de impronta** [biblioteca].
9. **Escala clínica:** figura corporal translúcida, teratoma esquemático, localizaciones, GCNIS [biblioteca + capa gráfica].
10. **Tipografías de marca en los rótulos 3D** (hoy `studio.engine.render.font`) [composición] ⚑ por verificar.
11. **Capa gráfica 2D** para las líneas de tiempo, las gráficas de medianas y los paneles inmunohistoquímicos (fuera del trazador) [montaje].
12. **Integración de 8BM Voice V1** en `render_plan` (sustituir Kokoro) [voz]. Pendiente de la autorización del director; no se toca ahora.

## 4. Riesgos técnicos
| Riesgo | Efecto | Mitigación propuesta |
|---|---|---|
| Límite de 180 s por plan | Un episodio de unos 3:00 roza el límite (EP02, 03, 10 y 13 ≈ 3:00 estimados; con transiciones, podría superarlo) | Dividir cada episodio en 2 planes y montarlos, o ampliar el límite (cambio de motor) |
| Coste de CPU (≈90-100 h el capítulo) | Plazos | Previsualizaciones en look `biolum`/borrador (1×); render final con GPU (Colab) tras medir |
| Parpadeo residual en travelling rápido | Calidad | Evitar travellings rápidos sobre texturas finas (ya documentado en V8.1) |
| Anatomía esquemática del CS13 sin revisión científica | Rigor | Revisión del director antes de fijarla como E-M |
| Morfología CS15-16 por asignar con precisión | Rigor | Verificar con la tabla de Carnegie (O'Rahilly) antes de modelar |
| Iconos y marcos como capa de montaje | Consistencia | Un único módulo de composición, como el de la marca |

## 5. Recomendación de fases (para autorizar después de aprobar la dirección artística)
1. **Fase A, identidad mínima:**
   - rampa durazno;
   - sistema de registros (ghost, volumen difuso, iconos);
   - embrión CS15-16;
   - latido.

   Permite producir el EP00 y el EP15, y validar la identidad visual con un plano de prueba.
2. **Fase B, el viaje (EP06-10):** plegamiento, membrana basal, gradiente, CXCR4, integrina, apoptosis en el ratón, células de soporte.
3. **Fase C, el origen (EP02-05):** disco, variantes de especie, placa de cultivo, BMP→SMAD, glifos de los factores.
4. **Fase D, la memoria (EP11-12):** interior nuclear, ADN y metilos, cromosomas e impronta.
5. **Fase E, la clínica (EP13-14):** escala clínica y capa gráfica.

Cada fase se valida con hojas de contacto antes de pasar a la siguiente. Nada de esto se ha iniciado.
