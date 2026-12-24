# Gramática visual molecular — v0.1 (preliminar)

## 1. Estado actual (código)
- `sdf.KINDS`: `receptor` (4), `ligand` (5), `phosphate` (6); estado en `uI2`.
- Mecanismo `union_scf_kit`:
  - el ligando se aproxima;
  - el receptor se dimeriza;
  - aparecen fosfatos como esferas en la cola citoplasmática.
- Ya cumple el principio «el fosfato se ve añadido», pero solo en este caso.

## 2. Principio
**Cada evento molecular es un cambio geométrico legible sin color ni flechas.** El color y la flecha refuerzan; no sustituyen.

## 3. Vocabulario: evento → codificación visual

| Evento | Codificación geométrica | Rótulo / convención |
|---|---|---|
| Unión ligando-receptor | El ligando encaja en el bolsillo del dominio extracelular (contacto de forma; sin solapamiento) | — |
| Dimerización | Dos receptores se acercan hasta el contacto de sus dominios; el par rota como unidad | — |
| Cambio conformacional | Interpolación entre dos poses del modelo de dominios | «conformación esquemática» |
| Fosforilación | Aparece una esfera P (glifo fijo, tamaño constante) **unida a un residuo concreto**, con un destello breve de aparición | residuo (p. ej. «Y» ⚑) solo si hay fuente |
| Desfosforilación | La esfera P se separa y se aleja | — |
| Reclutamiento de adaptador | Una proteína citosólica se desplaza y se acopla a la P | — |
| Activación de cinasa | Cambio de pose más un «lóbulo abierto» en el glifo | — |
| Translocación nuclear | Trayectoria hacia el poro y paso por él (el poro es visible) | — |
| Unión a ADN | Encaje sobre la hebra; la hebra se curva ligeramente | — |
| Transcripción | Aparece una hebra de ARN creciente desde el sitio | — |
| Traducción | Ribosoma sobre el ARN y cadena creciente | — |
| Secreción | Vesícula → fusión con la membrana → liberación | — |
| Endocitosis / internalización | La membrana se invagina con el receptor y forma una vesícula | — |
| Degradación | La vesícula se fusiona con el lisosoma; el contenido se fragmenta | — |
| Inhibición | Una molécula ocupa el sitio y bloquea el encaje (oclusión visible) | — |
| Proteólisis | La cadena se separa en fragmentos | — |
| Gradiente | Densidad espacial de instancias (no niebla de color) | «densidad ilustrativa» |
| Quimiotaxis | Polarización celular orientada al gradiente | — |

**Evidencia de cada evento:** cada fila es un **componente** (`evidence.component`). Por ejemplo, la «unión» puede ser 1A estructural (estructura cristalográfica), mientras su cinética es `convencion`.

## 4. Tres niveles de representación molecular
1. **Glifo** (actual): forma simbólica mínima, siempre rotulada como esquema.
2. **Estructural por dominios:**
   - cada dominio es una primitiva SDF (cápsula, elipsoide) con proporciones derivadas de una fuente;
   - se compila con el compilador SDF actual;
   - es apta para la animación de estados.
3. **Estructura documentada** (PDB, AlphaFold DB, UniProt):
   - superficie molecular horneada a volumen **con el canal de la Fase A.2** (`volumes.save` + `{"prim":"volume"}`);
   - metadatos obligatorios en `meta`:
     - ID (PDB o AF);
     - especie;
     - isoforma;
     - método (rayos X, crio-EM, RMN o predicción);
     - resolución o pLDDT;
     - cadenas;
     - licencia (los datos de PDB y AlphaFold DB se distribuyen con licencias abiertas; **verificar el texto exacto antes de usar**).
   - **Experimental y predicho se rotulan de forma distinta.**
   - **Una estructura estática no muestra dinámica:** cualquier movimiento entre dos estructuras se rotula «interpolación ilustrativa».
   - Coste de horneado medido: unos 95-140 s por volumen de 128³ en CPU (malla → SDF); 8,4 MB de memoria de GPU.

## 5. Dependencias
- Un lector de PDB/mmCIF para el nivel 3: Biopython (libre) o un analizador propio. No instalado. Además, la superficie molecular: el canal `volumes` sirve.

## 6. Fases y aceptación
- **Fase 1:** formalizar la tabla como funciones de representación reutilizables a partir de `union_scf_kit`, con imágenes doradas.
- **Fase 2:** modelo por dominios de KIT.
- **Fase 3:** una estructura PDB horneada como prueba técnica, sin uso narrativo.

**Aceptación:** sin el color, un espectador identifica el evento en una lámina de prueba. Este criterio lo valida la dirección, no los tests.
