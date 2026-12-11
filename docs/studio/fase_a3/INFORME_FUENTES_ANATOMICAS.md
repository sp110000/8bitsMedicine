# Informe de fuentes anatómicas, celulares y moleculares — licencias (Fase A.3)

**Fecha de consulta:** 2026-12-11.

**Método:** consulté las páginas oficiales con una herramienta de lectura web que **resume el contenido con un modelo**. Las citas son literales según esa herramienta. **Antes de publicar, hay que volver a confirmarlas en un navegador.**

**No se descargó ni se incorporó ningún recurso.**

**Niveles de uso:** C = consulta · D = descarga · M = modificación · P = publicación audiovisual (incluida la monetizada).

| Recurso | C | D | M | P | Licencia o términos vistos | Estado |
|---|---|---|---|---|---|---|
| **NIH 3D · «Carnegie Human Embryo Stage 16» (3DPX-016953)** — https://3d.nih.gov/entries/3DPX-016953 | Sí | Sí (malla) | Sí | Sí, con atribución | **CC BY 4.0** | **Candidato principal** (ver §2) |
| Virtual Human Embryo / EHD — https://www.ehd.org/virtual-human-embryo/ | Sí | No verificado | No | **No sin permiso** | «ALL RIGHTS RESERVED. UNAUTHORIZED USE PROHIBITED.» (la página de términos devolvió 404) | Solo como referencia de consulta |
| HDBR — https://www.hdbr.org/ | Sí | Tejido y datos con registro y aprobación ética | No verificado | No verificado | No se pudieron leer los términos | No verificado |
| 3D Atlas of Human Embryology — https://www.3dembryoatlas.com/ | Sí | Sí (PDF 3D, pilas de imágenes, etiquetas) | No verificado | No verificado | «made freely available to the scientific community…»; sin licencia explícita | Hay que preguntar a los autores |
| MorphoSource — https://www.morphosource.org/terms | — | — | — | — | La página no cargó (bloqueo de robots) | No verificado |
| MorphoMuseuM (cerebro y ventrículos de la colección de Kioto, estadios 13-23) | Sí | Sí («3D surface file») | No verificado | No verificado | Solo un aviso de copyright (CNRS ISEM / Palaeovertebrata) | No verificado |
| BodyParts3D (DBCLS) | Sí | Sí | Sí | Sí, con atribución | «CC BY» (versión exacta no verificada) | Útil para la anatomía **adulta**, no embrionaria |
| Allen Institute — https://alleninstitute.org/terms-of-use/ | Sí | Sí | No comercial | **Comercial: permiso por escrito** | «You may not redistribute the Content… for commercial purposes without our written permission.» | Pedir permiso si los vídeos se monetizan |
| RCSB PDB — https://www.rcsb.org/pages/usage-policy | Sí | Sí | Sí | Sí | **CC0 1.0** para los datos (Molecule of the Month: CC BY 4.0) | Apto |
| EMDB (EMBL-EBI) | Sí | Sí | Probable | Probable | Términos de EMBL-EBI: «places no additional restrictions…»; la licencia exacta no está verificada | Verificar antes de usar |
| AlphaFold DB — https://alphafold.ebi.ac.uk/ | Sí | Sí | Sí | Sí | **CC BY 4.0** (excepto los datos de cinasas, «Kinome», que no permiten uso comercial) | Apto, con citación |
| Cell Image Library — https://www.cellimagelibrary.org/pages/license | Sí | Sí | Según la imagen | Según la imagen | 5 licencias distintas, una por imagen | Solo las imágenes PD o CC BY |

## 1. Lecturas importantes
- **«Descargable» no significa «publicable».** El VHE es la referencia histológica más directa del estadio 16, pero tiene todos los derechos reservados: sirve para que la dirección médica consulte, no como material de partida.
- **PDB, AlphaFold DB y BodyParts3D cubren los niveles molecular y adulto** con licencias abiertas. Para el **embrión**, el único recurso abierto verificado es la entrada de NIH 3D.

## 2. Candidato CS16: NIH 3D 3DPX-016953
- **Lo que dice la ficha (según la consulta):** segmentación de un embrión del estadio Carnegie 16 de la colección Carnegie (National Museum of Health and Medicine), reparada para impresión 3D, con licencia CC BY 4.0.
- **Verificado en la ficha (consulta posterior, HTTP 200):**
  - Descripción literal: «This 3D model was generated based on segmentation of the stage 16 embryo from the Carnegie Collection of Embryology, Archives of the Human Developmental Anatomy Center, National Museum of Health and Medicine, Silver Spring, MD».
  - Licencia: logotipo «CC-BY» enlazado a creativecommons.org/licenses/by/4.0.
  - Autoría: «Created by kbrowne».
  - Versión 3.02; creado el 18-03-2022; publicado el 13-11-2026.
  - Reparación: «Repaired for 3D printing by NIH 3D».
  - Las secciones «Source Data Details» y «Attribution Instructions» aparecen **vacías**.
  - No figuran el número de espécimen, el formato, el tamaño ni la escala.
- **No verificado todavía:**
  1. Formatos de descarga (en una búsqueda aparecían glb, stl, wrl y x3d; no confirmado en la ficha).
  2. Número del espécimen y longitud.
  3. Si la segmentación es solo la superficie externa o incluye órganos.
  4. Resolución, artefactos de la reparación para impresión y orientación.
  5. El texto exacto de atribución que pide la ficha.
- **Implicación:** una malla real del estadio 16 con licencia abierta cambiaría la estrategia, porque reemplazaría la escultura por la importación con el canal de la Fase A.2.
  - El canal ya existe (`volumes.mesh_to_sdf`, con procedencia y licencia obligatorias; `CC-BY-4.0` ya está en `LICENSES`).
- **Próximo paso propuesto (no ejecutado, requiere tu autorización):**
  1. Descargar la malla.
  2. Registrar la licencia y su SHA-256.
  3. Inspeccionarla y medirla frente a la longitud de 8-11 mm del estadio 16.
  4. Presentártela para su validación médica **antes** de cualquier uso.
  No integrar nada en producción.

## 3. Riesgos
- La herramienta de lectura resume las páginas; las citas pueden tener pequeñas diferencias con el original.
- Las licencias pueden cambiar con el tiempo; hay que registrar la fecha de consulta junto al activo.
- Una malla preparada para impresión 3D puede haber sido suavizada o cerrada artificialmente. Debe validarse frente a la histología del VHE (en consulta).
