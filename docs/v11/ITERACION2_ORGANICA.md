# Iteración 2 del motor 3D — respuesta a la revisión del director (2026-12-16)

**Estado:** entrega de prueba. **El estándar visual definitivo NO está aprobado** (`data/estandar/capitulo01_estado.json`,
`estandar_aprobado: false`). EP07 y siguientes siguen bloqueados. Todo lo medido aquí sale de ejecuciones reales en
este contenedor (4 CPU, sin GPU, Mesa llvmpipe); se indica la contención de CPU cuando la hubo.

Entregables (fuera de git, privados): `output/v11/organica/<fecha>/`, `output/v11/molecular/<fecha>/`,
`output/v11/transicion/<fecha>/`. Cada carpeta trae su `medidas.json`.

## 1. Realismo celular — CGP orgánica (`studio/render/cell_glsl.py`, mundo `hindgut_tissue_v2`)

La CGP de la iteración 1 era un sólido liso («esfera de plástico»). Ahora es una **primitiva celular orgánica**: cada
rasgo tiene una justificación bibliográfica y no hay irregularidades decorativas (ningún mapa de relieve aleatorio).

| Rasgo | Implementación | Fundamento |
|---|---|---|
| Soma deformable, no esférico | Unión suave de conos redondeados (cuerpo, frente y lamela) con lobulación ameboide de baja frecuencia que cambia con el tiempo | Forma irregular con seudópodos durante la migración; redonda al asentarse (humano, ME: Fujimoto 1977) |
| Filopodios | 4 prolongaciones de 0,17 → 0,05 µm de radio y 1,2–3,8 µm de longitud, que se extienden y se retraen desfasadas | Prolongaciones ricas en actina (ratón: Gomperts 1994; Anderson 2000) |
| Ampollas | 2 ampollas, de hasta 1,15 µm, en ciclos de ≈ 4 s (expansión rápida, retracción lenta) | CGP de pollo, MEB (1978): por homología, declarado |
| Microvellosidades | ≈ 100 nm de diámetro y 0,12–0,42 µm de longitud, curvas, afinadas y en parches de densidad variable. Nivel de detalle por huella de píxel | CGP de pollo, MEB (1978): por homología, declarado |
| Interior | Volumen participativo: núcleo grande con 2 nucléolos, textura de cromatina y envoltura más densa; citoplasma con grano de glucógeno, gotas lipídicas y mitocondrias de borde suave | Humano, ME: Fujimoto 1977; Fukuda 1975 |
| Translucidez | Integración volumétrica con transmitancia de la luz y autosombra analítica del núcleo. Las células reales son casi transparentes (Δn ≈ 0,01–0,04); el contraste está **realzado y declarado** | Tuchin (óptica de tejidos) |
| Relación con las vecinas | Las células mesenquimatosas se aplanan contra la envolvente de contacto de la CGP sin penetrarla. Las fibrillas llegan a la membrana real (corregido en esta iteración: antes terminaban a ≈ 0,5 µm) y se densifican en los contactos | Contacto estrecho con células somáticas (Fujimoto 1977); fibronectina en los contactos de las prolongaciones (García-Castro 1997) |

## 2. Espacio intercelular (`studio/render/ecm_bake.py`, `tissue_glsl.py`)

Investigación: Lansky 2019 (crio-ET de matriz nativa), MEB de matriz embrionaria y Toole 2001 (gel de hialuronano).
Detalle en `ESTANDAR_VISUAL_BYSP.md` § 1.

- **No son cables:** red fibrilar conectada, horneada como textura 3D periódica (aristas de Voronoi). Preset
  `haces_ralos`: tesela de 24 µm, 320³ vóxeles, 442 fibrillas, radios de 40–90 nm (haces de fibronectina de 80–200 nm de
  diámetro), engrosamiento en los nodos y ondulación. Se hornea una vez (45 s) y se guarda en caché (`~/bysp_cache/ecm`).
- **Jerarquía:** filamentos finos (20–35 nm de radio) solo en la matriz pericelular y bajo la membrana basal, con
  nivel de detalle. Desde esta iteración se afinan hasta cero en el borde de su región, sin caras de corte.
- **Hidratación:** el espacio no es aire. Un medio participativo heterogéneo (gel) con dos octavas de ruido que deriva
  lentamente llena el intersticio bajo la membrana basal. Las imágenes de MEB están deshidratadas: el «vacío negro» es un
  artefacto de preparación y no se reproduce.
- **Epitelio y mesénquima:** el epitelio tiene columnas compactas con uniones y una membrana basal continua; el
  mesénquima, células laxas con prolongaciones, fibras y gel.
- **Óptica del medio:** dispersión hacia delante (g = 0,5), perspectiva atmosférica y color declarado como convención.

## 3. Molecular — perfiles de representación (`studio/worlds/molecular_profiles.py`, `scripts/molecular_perfiles.py`)

Mismo nucleosoma (PDB 1KX5), mismas coordenadas y misma cámara en los cinco perfiles; solo cambia la representación.
Una prueba (`tests/test_v11_organico.py`) comprueba que los volúmenes coinciden.

| Perfil | Qué es | Color |
|---|---|---|
| Convencional | Superficie por cadena, fondo claro de lámina | Convención por histona (H3, H4, H2A, H2B, ADN) |
| Superficie molecular | Superficie suave con la paleta del paisaje molecular | Convención por compartimento |
| Atómico | Esferas de van der Waals por átomo | CPK (C, N, O, S, P): **convención química**, no color real |
| Orgánico cinematográfico | Superficie de baja frecuencia con dispersión subsuperficial | Convención (proteína/ADN) |
| Microscopía simulada | Crio-ME de partículas aisladas: proyección del potencial (∝ Z), CTF a 300 kV, 1,6 µm de desenfoque, 40 e⁻/Å² | Escala de grises física; contraste no calibrado |

**Ninguno de los colores es una propiedad óptica real.** Las moléculas son menores que la longitud de onda visible y no
tienen color; solo el perfil de microscopía modela una formación de imagen física. En pantalla se rotula «colores
convencionales».

**Verificación de estructuras** (`studio/molecular/verify.py` → `data/molecular/verificacion_estructuras.json`): secuencia
SEQRES del PDB frente a UniProt humano, con alineamiento local propio.

| Cadena | Organismo de la estructura | Resueltos | Ortólogo humano | Identidad |
|---|---|---|---|---|
| 4HNA:A α-tubulina | *Ovis aries* | 430/451 | TUBA1B | 100 % |
| 4HNA:B β-tubulina | *Ovis aries* | 431/445 | TUBB2B | 99,8 % |
| 4HNA:K kinesina | *Homo sapiens* | 333/349 | KIF5B | 98,3 % (diferencias del constructo) |
| 1KX5:A H3 | *Xenopus laevis* | 135/135 | H3.1 | 98,5 % |
| 1KX5:B H4 | *Xenopus laevis* | 102/102 | H4 | 100 % |
| 1KX5:C H2A | *Xenopus laevis* | 128/128 | — | 96,7 % |
| 1KX5:D H2B | *Xenopus laevis* | 122/125 | H2B 1-J | 94,4 % |

ADN de 1KX5: secuencia sintética palindrómica derivada de α-satélite humano. Lo reconstruido o simplificado está en el
JSON, por cadena; por ejemplo, las colas C-terminales de la tubulina no resueltas y el retículo de 13 protofilamentos
ajustado por contacto estérico.

## 4. Componentes aprobados (prioridad: Embriología, reutilizables)

| Componente | Estado tras esta iteración |
|---|---|
| Superficies celulares deformables | **Hecho**: `organic_cell` (§ 1) |
| Microambientes | **Hecho**: tejido del intestino posterior v2 con matriz en red, gel y membrana basal |
| Citoesqueleto | Microtúbulo de 13 protofilamentos con kinesina (PDB 4HNA); actina en el paisaje molecular |
| Mitocondrias, RE, vesículas | En el paisaje `cell_landscape` (estático, diagramático) y como medio volumétrico dentro de la CGP. **Pendiente:** mitocondria con crestas tubulolamelares geométricas y dinámica |
| Bicapa lipídica y proteínas transmembrana | La membrana del paisaje molecular (≈ 5 nm) con proteínas integrales como arquetipos. **Pendiente:** bicapa molecular instanciada (fosfolípidos, colesterol) |
| Complejos de adhesión | Densificación de la matriz en los contactos de la CGP. **Pendiente:** integrina–fibronectina molecular |

## 5. Dirección cinematográfica

- Profundidad de campo con enfoque que sigue al objetivo de la cámara (`lens.focus_on: "target"`).
- Luz clave, de relleno y de borde coherentes en el plano.
- Perspectiva atmosférica por el gel.
- Travellings con splines y cámara siempre dentro del mundo 3D.
- Rótulos con **control de oclusión**: el rótulo se omite si su ancla queda tapada. Pase de profundidad y materiales
  a ¼ de resolución, registrado en `qa_oclusion.jsonl`.

## 6. Prueba de continuidad multiescala

`scripts/transicion_specs.py` + `scripts/transicion_entrega.py`. Recorrido completo: tejido → espacio intercelular →
membrana → interior celular → núcleo → cromatina → ADN.

| Tramo | Mundo | Recorrido |
|---|---|---|
| T1 | `hindgut_tissue_v2` | Tejido, gel y matriz hasta la membrana del frente de avance de la CGP |
| T2 | `cell_landscape` | Membrana plasmática → citosol abarrotado → envoltura nuclear |
| M4 | `chromatin_nucleus` | Fibra de 10 nm → nucleosoma → doble hélice |

En pantalla se rotulan siempre el **campo de visión real** (2·d·tan(fov/2), en µm o nm) y una escalera de niveles.
Los tramos se unen con fundidos de 12 fotogramas, declarados. **Limitación declarada:** los tramos son mundos distintos.
En la unión, la entidad es del mismo tipo (membrana, envoltura) pero no la misma instancia geométrica, y el campo salta
≈ 2–3× durante el fundido. Un único mundo continuo con LOD anidado es trabajo pendiente.

## 7. Rendimiento (medido) y qué se hizo

Optimizaciones aplicadas en esta iteración, cada una medida en el mismo fotograma:

| Técnica | Efecto medido |
|---|---|
| Trazado con sobrerrelajación (ω = 1,4) | −11 % de pasos de SDF y −4 % de tiempo |
| Geometría fina (fibras, microvellosidades) excluida de los rayos de sombra | Elimina manchas y bandas; menos evaluaciones por sombra |
| Microvellosidades con nivel de detalle por huella de píxel | Cuestan ≈ 6 % del fotograma |
| Red fibrilar horneada en textura 3D (caché en `~/bysp_cache/ecm`, 45 s una vez) | Sustituye a la búsqueda Voronoi por píxel |
| Volumen de la célula primero: no se traza lo de detrás si la transmitancia es < 2 %, y se sombrea barato si es < 35 % | Implementado (`cell_vol.tmin`/`cheap`); comparación aislada pendiente |
| Tramos de la transición a 720×1280 con escalado Lanczos | 2,25× menos píxeles (declarado en `medidas.json`) |

**Resultado honesto:** a igual resolución (1080×1920), el fotograma v2 cuesta **≈ 2×** el v1. La geometría y el
volumen nuevos (célula volumétrica, red, gel) superan lo que ahorran las optimizaciones. **No se ha cumplido todavía
«menos tiempo por fotograma».** Siguiente palanca, por orden de impacto previsto:
1. Caché de distancia del mesénquima estático en textura 3D (el mayor coste por evaluación).
2. Iluminación del volumen celular a media resolución.
3. GPU gratuita legítima, sin coste ni cuenta de pago: requiere la decisión del director.

## 8. Mediciones (ejecuciones reales, 4 CPU sin GPU)

| Plano | Resolución | Fotogramas | s/fotograma | Contención |
|---|---|---|---|---|
| T3D-A2 escena orgánica v2 | 1080×1920 | 192 | mediana 24,0 · media 25,5 | Sí: compartió CPU con T1 y hubo un reinicio de la máquina (se reanudó por caché de fotogramas) |
| T3D-A v1 (referencia) | 1080×1920 | 192 | mediana 11,4 | Sí (iteración 1) |
| Misma cámara que v1, fotograma 96, mundo v2 | 1080×1920 | 1 | 15,5 (v1 en ese fotograma: 13,2) | Carga 2,3 |
| TR-1 tejido → membrana | 720×1280 | 60 | mediana 18,2 | Sí (con A2) |
| TR-2 membrana → núcleo | 720×1280 | 84 | mediana 4,4 | Parcial |
| Perfiles moleculares | 1080×1920 | 60 cada uno | 0,83–2,4 | Parcial |

Comparación con la misma cámara: `output/v11/organica/<fecha>/antes_despues_misma_camara.png`. En ese encuadre, v2
cuesta +17 % (15,5 frente a 13,2 s) con mucho más contenido.

**Defectos conocidos que quedan:** vetas residuales de sombra en algunas células mesenquimatosas; superficie de la
CGP a menos de 2 µm sin resolver (envuelta por mesénquima; la transición termina en el frente de avance); orgánulos del
paisaje molecular diagramáticos; histona con un fragmento de cola suelto en el perfil «orgánico».
