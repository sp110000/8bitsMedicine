# Biblia visual · Capítulo 01 · Células germinales primordiales · v1.1
8bitsMedicine Studios · Embriología médica. Estado (v1.1, 2026-12-11):
- **Aprobados conceptualmente por el director:** el principio «Un atlas que respira» (para todo el estudio), la estética Cinematic Atlas, el fondo azul noche, el durazno exclusivo de las CGP en este capítulo, la paleta, el inventario y la continuidad narrativa.
- **Pendientes de validación visual:** los modelos anatómicos, el storyboard y el diseño sonoro.
- La v1.0 se conserva.

Cambios de la v1.1: §1 (C-1 como linaje), §4 (luz frente a biología), §10 (registros 1A/1B y dominio clínico), §15 (latido). No se ha renderizado nada, no se ha implementado ningún modelo y no se ha modificado el motor.

Documentos hermanos:
- `INVENTARIO_MODELOS_MAESTROS_CAP01.md`
- `STORYBOARD_EP00.md`
- `VIABILIDAD_TECNICA_STUDIO_CAP01.md`
- `DIRECCION_SONORA_CAP01.md`
- `MATRIZ_CONTINUIDAD_VISUAL_CAP01_V4_1.md`

Guion de referencia: V4.1.

---

## 1. Identidad visual del documental

**Idea rectora: «un atlas que respira».** El espectador recorre un embrión real, no un diagrama. La anatomía es siempre el escenario y la narración se apoya en lo que el cuerpo hace.

Tres decisiones definen la obra:
1. **Un solo embrión, una sola célula (un linaje).** C-1 representa **narrativamente un linaje germinal**. No implica que se haya observado de forma longitudinal una misma célula humana durante todo su desarrollo: las observaciones humanas proceden de embriones distintos en estadios distintos (registro 1B cuando se encadenan). Todo el capítulo se cuenta con un embrión maestro (E-M) y una célula germinal protagonista (C-1) que el espectador aprende a reconocer. Cambian el estadio y la escala; nunca cambian su identidad visual.
2. **La certeza tiene forma.** El grado de evidencia se ve en la geometría, el material y el escenario, no solo en un rótulo (§10).
3. **Píxel cinematográfico.** Se conserva la estética de la casa:
   - rejilla interna de 540×960 escalada ×2 con vecino más próximo;
   - luz volumétrica cuantizada;
   - perspectiva aérea hacia el azul marino («Cinematic Atlas»).

   El píxel es una textura de oficio, no un recurso retro: se lee como un microscopio de luz pintado.

**Dirección de arte base:** el look `atlas` de cine3d. En V8.1 se comprobó técnicamente su estabilidad y la elección del director quedó pendiente; el 2026-12-11 la aprobó conceptualmente como «Cinematic Atlas» para este capítulo. `biolum` se reserva para la escala molecular y los episodios 11-12, siempre que la gradación por plano quede verificada (ver viabilidad). `dramatico` no se usa en este capítulo: su contraste duro sugiere amenaza, no rigor.

## 2. Lenguaje cinematográfico

| Principio | Regla |
|---|---|
| La anatomía actúa | Cada plano contiene al menos un movimiento biológico con significado (plegamiento, latido, flujo, pseudópodos, división, desvanecimiento). Se prohíbe el «objeto estático con órbita» como plano principal |
| La cámara tiene un motivo | Cada movimiento responde a una pregunta del guion: dolly para entrar de escala, grúa para revelar una relación topográfica, seguimiento para el viaje y órbita lenta solo para establecer volumen |
| Cambios de escala continuos | anatomía ↔ tejido ↔ célula ↔ molécula se recorren con `zoom_a_traves` o dolly, nunca con corte seco. Si el motor no lo permite, se usa una disolución tramada con el mismo centro de encuadre |
| Eje del viaje en vertical | En 9:16 la ruta craneocaudal o dorsoventral se orienta en vertical; el corte transversal se presenta con dorsal arriba (`camera.up: dorsal_de:…`) |
| Ritmo | Planos de 6-20 s. Un plano de establecimiento largo por episodio (≥ 15 s). Sin montaje picado |
| Punto de vista | Cámara «testigo» a la altura de la célula C-1 durante la migración (EP06-10), y cámara «atlas» (exterior, dorsal o transversal) para la topografía |
| Tiempo comprimido | Todo mecanismo acelerado lleva el aviso `time_note` («tiempo comprimido ×N») |
| Silencio visual | Los cierres de episodio sostienen 1-2 s de imagen viva sin rótulos |

## 3. Dirección de fotografía

- **Óptica.** FOV de 28-35° en planos generales (poca deformación anatómica) y de 40-50° en los planos de seguimiento celular (inmersión). Sin ojo de pez.
- **Profundidad.** Separación por perspectiva aérea y por la viñeta escalonada del look atlas. El desenfoque óptico no existe en el motor y no se simula.
- **Composición en 9:16.**
  - Sujeto en el tercio central.
  - Zona superior reservada a la marca 8BM: la caja de 437×103 px en 1080×1920 durante 0-4 s y después el símbolo.
  - Franja inferior de unos 18 % reservada a subtítulos y barra de escala.
  - Rótulos solo en el tercio medio.
- **Cámara en mano.** `handheld` ≤ 0,15 solo en los planos de seguimiento celular; 0 en los planos anatómicos de referencia.
- **Encuadres de referencia** (se repiten de forma reconocible en todo el capítulo):
  1. **«Atlas lateral»:** embrión de perfil, cabeza arriba a la izquierda.
  2. **«Ventana dorsal»:** vista dorsal con la pared corporal abierta en transparencia.
  3. **«Corte del tronco»:** sección transversal a la altura de la cresta gonadal, dorsal arriba.
  4. **«Campo celular»:** mesénquima a la altura de la célula.
  5. **«Interior nuclear»:** cromatina.

## 4. Iluminación

| Escala | Luz clave | Relleno y contraluz | Intención |
|---|---|---|---|
| Embrión | Clave fría cenital (`lighting.key: mundo`) | Relleno muy bajo; contraluz cálido sobre las CGP | Volumen anatómico; las CGP «brillan» por emisión del material, sin halos falsos |
| Corte transversal | `lighting.key: camara` (legibilidad, como se corrigió en V8.1) | Contraluz suave | Lectura topográfica sin sombras confusas |
| Tejido y célula | Clave lateral suave | Emisión moderada en C-1 | Textura de membranas y pseudópodos |
| Molecular y nuclear | Clave baja; look `biolum` si se valida | Emisión de señales y metilos | Interior íntimo y oscuro; las moléculas como luces |
| Clínica (EP13-14) | Clave neutra, más plana | Sin contraluz | Distancia, sobriedad; nada de dramatismo |
| Modelos (animal o celular) | **Luz de laboratorio**: clave blanca, plana y frontal | Sin emisión | Se percibe que es otro escenario (§10) |

### Luz cinematográfica frente a fenómeno biológico (v1.1)
- La **emisión** del material de las CGP es una **convención de lectura** (resaltado didáctico), no bioluminiscencia. Se declara así en la leyenda de evidencia del capítulo, y su intensidad es constante: no «late».
- Ningún órgano usa luz pulsante para representar su función. El corazón **se contrae**: el cambio de volumen de las cavidades es visible en la silueta y en la sombra, y la luz no cambia.
- La iluminación de escena (clave, relleno, contraluz) no se anima en sincronía con procesos biológicos.

## 5. Materiales biológicos

Todos los materiales son rampas cuantizadas de la paleta del motor: no hay texturas fotográficas. La translucidez se usa con moderación porque tiene coste de dos pasadas.

| Material | Aspecto propuesto | Uso |
|---|---|---|
| Piel embrionaria (ectodermo superficial) | Translúcida, gris azulado rosado, grano fino anclado al mundo | Exterior del embrión maestro |
| Mesénquima | Malla estrellada tenue, violácea | Relleno de la pared corporal y del mesenterio |
| Epitelios (celómico, intestinal) | Láminas de células cúbicas o cilíndricas con núcleos visibles en primer plano | Intestino posterior, cresta gonadal |
| Endotelio y sangre | Vaso translúcido con eritrocitos nucleados fluyendo | Aorta dorsal y vasos vitelinos |
| Amnios | Membrana fina y translúcida, azul | Envoltura del prólogo |
| Saco vitelino | Esfera membranosa, ámbar apagado, con islotes sanguíneos | EP02, 05-06 |
| **C-1 / CGP** | Célula grande y redondeada, citoplasma claro, núcleo grande y esférico, nucléolo marcado, pseudópodos cuando migra. Material **durazno**, exclusivo de las CGP en este capítulo (aprobado conceptualmente) | Todo el capítulo |
| Matriz extracelular | Fibras finas, gris violáceo | EP07 |
| Cromatina y ADN | Fibras de marfil; los grupos metilo como esferas magenta | EP11-12 |

⚑ **Divergencia con el motor actual:** el material `pgc` de cine3d es una rampa verde azulada (#06262a → #a8f4d6), no durazno. Pasar a durazno exige añadir o editar una rampa en `looks.py`, lo que es un cambio de motor y no se hará ahora (viabilidad §3).

## 6. Paleta cromática

| Rol | Color | Nota |
|---|---|---|
| Fondo | Azul noche (rampa `bg`, #04071a → #16244f) | Identidad de la casa |
| Soma (anatomía general) | Gris azulado y rosa apagado | Nunca compite con las CGP |
| **CGP** | **Durazno** | Único elemento cálido y saturado de la escena |
| Señales extracelulares (BMP, CXCL12) | Cian | Siempre con el registro de evidencia correspondiente |
| Supervivencia (KITLG/KIT) | Verde | — |
| Metilación | Magenta tenue | — |
| Impronta paterna / materna | Blanco azulado / magenta | Resuelve el conflicto con el cian (⚑ de la V2) |
| Patología (EP13-14) | Ámbar | — |
| Incertidumbre | Gris neutro desaturado | Zonas difusas, contornos discontinuos |
| Modelos animales | Leve virado verde grisáceo de toda la escena | Indica «otro organismo» |
| Modelos celulares | Blanco de laboratorio con superficie de cultivo | Indica «in vitro» |

Regla: **el durazno es exclusivo de las células germinales**. Ningún otro elemento lo usa.

## 7. Escalas anatómicas

| Escala | Tamaño real aproximado | Entidades | Barra de escala |
|---|---|---|---|
| Embrión | 1-10 mm | Embrión maestro, amnios, saco vitelino, alantoides | 1 mm |
| Tejido | 100-500 µm | Corte del tronco, mesenterio, cresta | 100 µm |
| Célula | 10-20 µm (la CGP mide unos 12-20 µm, ⚑ cifra por verificar antes de rotularla) | C-1, mesénquima, epitelio | 10 µm |
| Molecular | 5-50 nm | Receptores, ligandos, bicapa | 10 nm |
| Nuclear | Cromatina 10-30 nm; doble hélice 2 nm | ADN, metilos | 10 nm o 1 nm |
| Clínica | Organismo | Recién nacido o adulto (silueta) | Sin barra |

- **Regla:** cada cambio de escala muestra la barra de escala del plano de llegada durante al menos 2 s.
- **Proporción.** La anatomía es esquemática y no está a escala exacta (limitación declarada del motor). Las relaciones topográficas sí deben ser correctas:
  - aorta en la línea media y dorsal al intestino;
  - mesonefros lateral;
  - cresta en la cara medial del mesonefros, bajo el epitelio celómico;
  - mesenterio entre el intestino y la pared dorsal.

## 8. Convenciones de representación molecular

1. **Forma por función, no por estructura atómica.** Las proteínas son glifos estables:
   - receptor: dominios extracelulares + segmento transmembrana + cinasa (como el KIT del motor);
   - ligando: esfera o dímero;
   - factor de transcripción: cápsula sobre la doble hélice.
2. **Un glifo por molécula en todo el capítulo:** SOX17, TFAP2C y BLIMP1 tienen silueta propia y constante.
3. **Rótulo con el símbolo oficial** la primera vez; después basta el glifo. Genes humanos en cursiva y mayúsculas; los del ratón con solo la inicial en mayúscula.
4. **Sin cascadas de flechas.** La señal se muestra como movimiento: fosforilación (destello y cambio de color), translocación al núcleo (viaje visible) y activación génica (región de cromatina que se abre).
5. **Concentración = densidad de partículas.** Un gradiente se dibuja como partículas más densas cerca de la fuente, nunca como un degradado de color plano.
6. **Interacciones con su registro de evidencia** (§10). Ningún mecanismo molecular se dibuja dentro del embrión humano si solo está demostrado en modelos.

## 9. Convenciones de incertidumbre científica

| Situación | Representación | Rótulo |
|---|---|---|
| Discrepancia entre fuentes | Dos versiones de la misma estructura, lado a lado y con el mismo peso visual | «LOS LIBROS DISCREPAN» |
| Pregunta abierta | Volumen difuso sin geometría definida (niebla tramada gris), en el lugar exacto donde falta el conocimiento | «NO SE CONOCE» |
| Hipótesis múltiples | Varias trayectorias o fuentes semitransparentes, con contorno discontinuo y ninguna privilegiada | «HIPÓTESIS» |
| Cifra aproximada | Signo «≈» y rango, nunca un valor puntual si la fuente da un rango | — |
| n pequeño | Icono de muestra («n = 1 embrión», «2 réplicas por estadio») en la esquina del plano | — |

## 10. Correspondencia entre imagen y evidencia (regla de producción)

**Principio:** cambiar el rótulo no basta. El **escenario**, la **geometría** y el **material** deben decirle al espectador qué sistema está viendo.

| Registro | Escenario | Geometría | Material y luz | Movimiento | Rótulo e icono |
|---|---|---|---|---|---|
| **1A. Observación humana documentada** | Embrión humano (o corte) en el estado observado | Completa, nítida, opaca | Luz «atlas» | Solo el observado (latido medido por ecografía, posiciones de las CGP en un estadio) | Icono «humano» + «1A» |
| **1B. Reconstrucción dinámica basada en observaciones humanas** | Embrión humano | Completa | Luz «atlas» | Movimiento interpolado entre observaciones estáticas (migración que encadena estadios, contracción cardíaca esquemática con frecuencia medida) | Icono «humano» + «1B · reconstrucción» |
| **2. Evidencia experimental animal** | **El organismo del experimento**: cilindro de huevo del ratón (E6-E9), pez cebra o disco del cerdo. Nunca el embrión humano | Anatomía propia de esa especie | Virado verde grisáceo; luz de laboratorio | El demostrado en el experimento (p. ej. la CGP queda dispersa sin CXCL12) | Icono de la especie, persistente mientras dure el plano |
| **3. Modelos celulares humanos** | **Placa de cultivo o agregado**: superficie plana, agregado esferoidal y Matrigel | Células sobre sustrato; sin anatomía embrionaria alrededor | Blanco de laboratorio | El observado in vitro | Icono «placa de cultivo»; «hPGCLC» |
| **4. Inferencia** (se traslada al humano lo visto en modelos) | Embrión humano | El mecanismo aparece **solo como capa fantasma**: 35-45 % de opacidad, sin detalle fino, contorno discontinuo | Desaturado, sin emisión | Lento, esquemático, sin trayectorias precisas | «INFERIDO DE MODELOS» |
| **5. Hipótesis** | Donde se plantea | Alternativas simultáneas y semitransparentes | Gris neutro | Ninguna avanza más que otra | «HIPÓTESIS» |
| **6. Mecanismo desconocido** | Donde ocurre | **Ninguna geometría**: volumen difuso | Gris tramado | Ruido lento | «NO SE CONOCE» |

### Dominio de la observación (v1.1)
Cada declaración de evidencia indica también su **dominio**:
- **embrionario/fetal:** tejido o imágenes del embrión;
- **clínico:** pacientes, epidemiología, ecografía;
- **anatomopatológico:** piezas, histología, inmunohistoquímica.

Ejemplos: la frecuencia cardíaca embrionaria por ecografía es 1A, dominio clínico. La línea media de los tumores extragonadales es 1A, dominio clínico-epidemiológico. El panel SOX17/SOX2 es 1A, dominio anatomopatológico. La morfología de las CGP en la cresta es 1A, dominio embrionario.

### Sistema transversal
El sistema de registros se implementa como un módulo común del estudio (`studio/evidence.py`), válido para todas las asignaturas. Cada mecanismo declara su fuente, especie, sistema experimental y grado. El validador rechaza un plano que muestre un mecanismo con más certeza que la que su fuente permite.

### Revisión de los mecanismos sensibles

**BMP (EP03-04)**
- Riesgo: dibujar BMP saliendo de los tejidos extraembrionarios de un embrión humano sugiere un hecho humano.
- **Decisión:**
  - la inducción por BMP se muestra en el cilindro del huevo de ratón (registro 2) y en el disco del cerdo cultivado (registro 2);
  - en el agregado de hPGCLC (registro 3), la competencia se muestra como una «ventana» temporal sobre la placa;
  - en el disco humano solo aparece la capa fantasma (registro 4) con «INFERIDO DE MODELOS»;
  - la región de origen humana sigue difusa (registro 6).

**CXCL12/CXCR4 (EP08)**
- **Decisión:**
  - el gradiente de partículas cian y la dispersión tras la aplicación uniforme se muestran en un **explante de intestino de ratón** (registro 2);
  - la expresión de CXCR4 se muestra en hPGCLC sobre placa (registro 3);
  - en el embrión humano, la ruta se dibuja **sin gradiente**: solo las posiciones observadas de las CGP (registro 1) y, como máximo, un gradiente fantasma (registro 4).

**KITLG/KIT (EP08-09)**
- La presencia de KITLG en el epitelio del intestino posterior y a lo largo de la ruta humana es observación directa (registro 1): se representa como **tinción** del tejido, es decir, un color en el epitelio y no partículas en movimiento.
- Su función quimiotáctica en humanos se propone (registro 4 o 5). La unión SCF-KIT animada del motor (`union_scf_kit`) solo se usa con el **icono de modelo** (ratón) y nunca dentro de la anatomía humana.

**Apoptosis (EP09)**
- La apoptosis mediada por Bax en CGP ectópicas está demostrada en el ratón (registro 2).
- **Decisión:**
  - la fragmentación celular animada solo aparece en el escenario del ratón;
  - en el embrión humano, el destino de las CGP extraviadas se muestra como una célula que **se desvanece hacia lo difuso** (registro 6, «destino no observado directamente»), sin fragmentación.

**Origen de los tumores extragonadales (EP13-14)**
- **Decisión:**
  - no se dibuja ninguna trayectoria continua desde una CGP extraviada hasta un tumor;
  - la línea media del cuerpo se ilumina (dato epidemiológico, registro 1);
  - las hipótesis (CGP extraviadas, restos de la estría primitiva, células madre embrionarias desplazadas, poblaciones residentes) aparecen como **fuentes alternativas semitransparentes** (registro 5);
  - la discrepancia entre Langman y Larsen se muestra con dos libros abiertos esquemáticos (registro «LOS LIBROS DISCREPAN»), sin reproducir sus figuras;
  - la objeción «no se han demostrado CGP en el cerebro fetal humano» se representa con el encéfalo **vacío de CGP**, con el rótulo correspondiente.

## 11. Tipografía y rótulos

| Elemento | Tipografía | Tamaño (sobre 1080×1920) | Regla |
|---|---|---|---|
| Título de episodio (solo Shorts; en el documental, rótulo de capítulo en EP00) | Cormorant Garamond SemiBold (marca) | 64-72 px | 3 s; fundido |
| Rótulos de estructura | Instrument Sans SemiBold (marca) | 30-34 px | Máximo 4 a la vez (el motor admite 8); ancla 3D proyectada con la cámara; línea guía de 1 px |
| Semana posfecundación | Instrument Sans | 28 px | Esquina inferior izquierda, sobre los subtítulos, cada vez que cambia el estadio: «5,5 semanas · ≈ 9 mm» |
| Registro de evidencia | Icono de 48 px + texto de 24 px | — | Esquina inferior derecha, fijo durante el plano |
| HIPÓTESIS, NO SE CONOCE, INFERIDO DE MODELOS, LOS LIBROS DISCREPAN | Instrument Sans en versalitas | 26 px | Gris neutro sobre placa translúcida |
| Subtítulos | Del motor (grabados) o de la capa del montaje | 46 px | Derivados del texto científico (capa 1), no del texto para síntesis |
| Barra de escala | Del motor (`scale_bar`) | — | Abajo |

- ⚑ El motor 3D dibuja hoy sus rótulos con su propia fuente. Que use las tipografías de la marca para los rótulos 3D queda por verificar (viabilidad §3).
- Los rótulos de genes y proteínas siguen las convenciones de nomenclatura del diccionario fonético (capa 4).

## 12. Diseño de transiciones

| Tipo | Uso | Implementación en el motor |
|---|---|---|
| Continuidad de movimiento | Entre planos de la misma escala | `corte` con el plano anterior en movimiento |
| Zoom a través | Cambio de escala | `zoom_a_traves` (existe) |
| Disolución tramada | Cambio de estadio con el mismo encuadre (p. ej. CS10 → CS13) | `disolucion` (existe) |
| Cambio de registro de evidencia | Humano → modelo → humano | Disolución con un **«marco de laboratorio»** que entra desde los bordes (superficie de cultivo o silueta de la especie). ⚑ El marco no existe en el motor |
| Retroceso temporal | Transiciones 02→03, 10→11 y 12→13 | Disolución + rótulo de semana que retrocede de forma visible |
| Final de episodio | Todas | 1-2 s de imagen viva sin rótulos; la siguiente arranca con el mismo encuadre (matriz de continuidad) |

## 13. Identidad sonora propuesta

Resumen; el detalle está en `DIRECCION_SONORA_CAP01.md`:
- 8BM Voice V1 (voz A) única;
- una cama ambiental grave y continua, sin melodía;
- un motivo de tres notas reservado al prólogo y al cierre;
- capas sonoras ligadas a la escala;
- silencio deliberado en los momentos de «NO SE CONOCE».

⚑ El Prompt Maestro original pedía «sin música». La propuesta es ambiente no melódico y queda a decisión del director.

## 14. Continuidad entre los 16 episodios

- **Identidad estable:** E-M, C-1, la paleta, los encuadres de referencia, los glifos moleculares y los iconos de evidencia no cambian.
- **Raccord:** el último estado visual de cada episodio coincide con el primero del siguiente (`MATRIZ_CONTINUIDAD_VISUAL_CAP01_V4_1.md`).
- **Arco cromático del capítulo:**
  - 00-05: frío, con el durazno naciendo;
  - 06-10: el viaje, con más luz cálida sobre la ruta;
  - 11-12: interior oscuro bioluminiscente;
  - 13-14: neutro y distante;
  - 15: regreso a la luz del prólogo.
- **Circularidad:** el primer plano del EP00 y el último del EP15 comparten cámara, luz y encuadre. Solo cambia el sentido: el espectador ya sabe qué son esas luces durazno.
- **Doble formato:** en Shorts, cada episodio lleva título y marca 8BM animada. En el documental continuo, el título aparece solo en EP00 y las transiciones se funden sin cartelas.

## 15. Latido y circulación (v1.1)
- El corazón del embrión maestro (CS16) se representa como un órgano que **se contrae**, no como una fuente luminosa.
- Las cavidades (aurícula común o aurículas, ventrículo y tracto de salida, de forma esquemática) cambian de volumen de forma **secuencial**: primero las aurículas, después el ventrículo y, por último, el tracto de salida.
- La frecuencia de referencia es **≈150 lpm** (intervalo de ≈140-160 lpm) para ≈38-40 días posfecundación (≈7,5 semanas de edad gestacional), según la ecografía transvaginal. Fuentes y ⚑ en la ficha del embrión maestro.
- **Tiempo real por defecto.** Si se usa cámara lenta, el rótulo «cámara lenta ×N» es obligatorio.
- El flujo sanguíneo se sincroniza con el ciclo cuando el plano lo muestra.
- **Registro 1B:** la frecuencia es un dato humano medido; la cinemática de la contracción es una reconstrucción esquemática.
