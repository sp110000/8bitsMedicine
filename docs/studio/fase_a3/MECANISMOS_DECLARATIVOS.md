# Tres ejemplos declarativos de mecanismos biológicos — documentos de diseño (Fase A.3)

**Alcance:** no están implementados, no se renderizan y **no contienen referencias bibliográficas**.
- Cada componente lleva `refs: ["⚑"]`, una referencia pendiente de una fuente consultada y verificada.
- Los registros de evidencia son **provisionales**. Indican el tipo de fuente que haría falta, no lo que se ha comprobado.
- **Sin cantidades ni cinéticas:** toda cifra visible es `convencion`.

**Lenguaje común.** Los tres casos usan el mismo vocabulario: `identidad`, `representaciones`, `estados`, `expresion` por capas, `eventos` de la gramática molecular y `evidencia.component`. El objetivo es comprobar que asignaturas distintas caben en él.

## Caso A — BMP/SMAD (Embriología, especificación de CGP)

```yaml
mecanismo: bmp_smad
contexto: {tejido: "epiblasto proximal / extraembrionario", especie_representada: humano, estadio: "⚑"}
actores:
  - {id: lig, identidad: protein.BMP4, representacion: dominios, forma: dimero}
  - {id: r1, identidad: protein.BMPR1 (ALK3/ALK2 ⚑), representacion: dominios, localizacion: membrana}
  - {id: r2, identidad: protein.BMPR2, representacion: dominios, localizacion: membrana}
  - {id: s15, identidad: protein.SMAD1/5, representacion: glifo, localizacion: citoplasma}
  - {id: s4, identidad: protein.SMAD4, representacion: glifo, localizacion: citoplasma}
  - {id: gen, identidad: gene.diana (p. ej. PRDM1 ⚑ verificar como diana directa), representacion: locus_glifo}
eventos:   # orden pedagógico; tiempos = convención
  - union:            {ligando: lig, receptores: [r1, r2]}
  - ensamblaje:       {complejo: [lig, r1, r2]}                    # heterotetrámero ⚑
  - fosforilacion:    {quinasa: r2, sustrato: r1}                  # dominio GS de tipo I ⚑
  - fosforilacion:    {quinasa: r1, sustrato: s15, sitio: "C-terminal SXS ⚑"}   # el glifo P se ve unido
  - complejo:         {miembros: [s15, s15, s4]}                   # estequiometría ⚑ (o convención)
  - translocacion:    {actor: complejo, de: citoplasma, a: nucleo, via: poro_nuclear}
  - union_adn:        {actor: complejo, a: gen}
  - transcripcion:    {gen: gen, salida: arn}                      # regulación, no cantidad
evidencia (componentes):
  - {name: "cascada BMP→SMAD1/5 (bioquímica)", kind: molecular, register: "2-3", species: "ratón / líneas celulares ⚑", refs: ["⚑"]}
  - {name: "BMP necesaria para especificar CGP", kind: funcional, register: "2", species: ratón, system: "embrión knockout ⚑", refs: ["⚑"]}
  - {name: "especificación de CGP humanas dependiente de BMP", kind: funcional, register: "3", species: humano, system: "células madre pluripotentes humanas in vitro ⚑", refs: ["⚑"]}
  - {name: "lo mismo en el embrión humano", kind: funcional, register: "5 (inferido)", inferred: "extrapolado de los modelos anteriores", refs: ["⚑"]}
  - {name: "número de moléculas, tiempos", kind: convencion, register: "4"}
rotulo_obligatorio: "Mecanismo establecido en modelos animales y celulares; en el embrión humano, inferido"
```

## Caso B — CXCL12/CXCR4 y migración de CGP

```yaml
mecanismo: cxcl12_cxcr4_migracion
contexto: {trayecto: "intestino posterior → mesenterio dorsal → cresta gonadal", especie_representada: humano}
actores:
  - {id: q, identidad: protein.CXCL12, representacion: glifo, distribucion: gradiente}
  - {id: r, identidad: protein.CXCR4, representacion: dominios (GPCR 7TM), localizacion: membrana_CGP}
  - {id: g, identidad: complex.proteina_G_heterotrimerica, representacion: glifo}
  - {id: c, identidad: cell.pgc.human, representacion: detallada (pgc_c1)}
estados_celulares: {morfologia: [reposo, polarizada, migrando], localizacion: ancla_trayecto}
eventos:
  - gradiente:      {molecula: q, fuente: "tejido diana ⚑", forma: "densidad de instancias (ilustrativa)"}
  - union:          {ligando: q, receptor: r}
  - cambio_conformacional: {actor: r}
  - activacion:     {actor: g, por: r}                     # disociación Gα/Gβγ, en glifo
  - polarizacion:   {celula: c, hacia: gradiente}           # protrusión frontal (cambio geométrico)
  - migracion:      {celula: c, trayecto: [ancla1, ancla2, ancla3], velocidad: convencion}
evidencia (componentes):
  - {name: "trayecto anatómico de las CGP", kind: morfologica, register: "1A/1B ⚑", species: humano, observed: "histología seriada ⚑", refs: ["⚑"]}
  - {name: "CXCR4 necesario para la colonización gonadal", kind: funcional, register: "2", species: "ratón / pez cebra ⚑", refs: ["⚑"]}
  - {name: "expresión de CXCR4 en CGP humanas", kind: molecular, register: "⚑ (por capas: ARN / proteína)", refs: ["⚑"]}
  - {name: "gradiente de CXCL12", kind: molecular, register: "2 ⚑", note: "en el humano no se ha medido un gradiente ⚑"}
  - {name: "forma del gradiente, velocidad", kind: convencion, register: "4"}
prohibido: "rotular la quimiotaxis por CXCL12 como observación humana directa"
```

## Caso C — Activación de un linfocito T y CD25 (extensibilidad; Inmunología **no iniciada**)

```yaml
mecanismo: activacion_T_cd25
actores:
  - {id: t, identidad: cell.T_CD4.human, representacion: forma_celular_parametrica}
  - {id: cd25, identidad: protein.IL2RA (CD25), representacion: dominios, localizacion: membrana}
  - {id: cd122, identidad: protein.IL2RB (CD122)}
  - {id: gc, identidad: protein.IL2RG (CD132)}
  - {id: il2, identidad: protein.IL2, representacion: glifo}
estados: {activacion: [basal, activada]}
expresion:    # CUATRO CAPAS SEPARADAS, cada una con su método
  - molecula: IL2RA
    basal:    {arn: "bajo o desconocido ⚑", proteina: "baja/no detectada ⚑ (método: citometría)", actividad: n/a}
    activada: {arn: "aumenta ⚑ (método: RNA-seq/qPCR)", proteina: "aumenta en superficie ⚑ (citometría: intensidad relativa, NO moléculas)",
               densidad_receptores: "cualitativa: alta ⚑", actividad: "forma el receptor de alta afinidad junto con CD122 y CD132 ⚑"}
    regulacion: inducida (por: "señal TCR + coestimulación ⚑; refuerzo por IL-2 ⚑")
eventos:
  - transicion_estado: {celula: t, de: basal, a: activada}
  - transcripcion:     {gen: IL2RA}
  - traduccion_y_trafico: {proteina: cd25, a: membrana}   # vesícula → membrana
  - ensamblaje:        {complejo: [cd25, cd122, gc]}
  - union:             {ligando: il2, receptor: complejo}
representacion_visual: {numero_cd25: convencion, rotulo: "número de receptores ilustrativo"}
evidencia: {kind: molecular/funcional, register: "2-3 ⚑ (células humanas ex vivo/in vitro); en tejido humano in vivo ⚑"}
```

## Evaluación: ¿basta un lenguaje común?
- **Sí, para los tres casos.** Todos se expresan con 7 tipos de evento:
  - unión;
  - ensamblaje y complejo;
  - fosforilación;
  - translocación;
  - transcripción;
  - tráfico;
  - polarización y migración.

  Además usan estados enumerados y expresión por capas. Los casos A y C comparten la translocación y la transcripción; el B comparte con la futura quimiotaxis de neutrófilos el gradiente y la polarización.
- **Lo que falta en el código (para el futuro):**
  - el validador de expresión (C);
  - la representación por dominios de un GPCR (B);
  - el poro nuclear (A).
- **La evidencia por componentes se usa en los tres:** ningún caso tiene un único registro, y cada inferencia hacia el humano queda explícita.
