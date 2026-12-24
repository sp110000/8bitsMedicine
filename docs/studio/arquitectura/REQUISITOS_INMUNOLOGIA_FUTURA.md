# Requisitos de Inmunología futura y reutilización en Embriología — v0.1

**Ninguna producción de Inmunología ni de las fases B-E se inicia aquí.** Esta matriz traduce casos de diseño a capacidades del motor, con el fin de no construir nada que luego haya que tirar.

## 1. Matriz de requisitos (casos de diseño)

Leyenda de las columnas de capacidad:
- **E** = modelo de estados;
- **X** = expresión;
- **G** = gramática molecular;
- **M** = multiescala;
- **T** = transparencia multicapa;
- **I** = instancias > 160.

| Caso | E | X | G | M | T | I | Representaciones nuevas | Existe hoy |
|---|---|---|---|---|---|---|---|---|
| PAMP/DAMP → PRR (TLR) | ● | ● | unión, dimerización | célula → molécula | | | receptor TLR por dominios | receptor genérico |
| Señal TLR → MyD88 → NF-κB | ● | ● | reclutamiento, translocación | molécula → núcleo | ● | | poro nuclear, ADN | no |
| Inflamasoma (ensamblaje) | ● | | oligomerización, proteólisis | | | ● | complejo en anillo | no |
| Citocinas y receptores (IL, IFN) | ● | ● | secreción, unión | tejido ↔ célula | | ● | vesícula | no |
| JAK-STAT | ● | ● | fosforilación, dimerización, translocación | molécula → núcleo | ● | | — (reutiliza) | parcial (fosfato) |
| MAPK (cascada) | ● | | fosforilación en serie | | | | — | parcial |
| Presentación de antígeno (MHC-TCR) | ● | ● | unión | célula-célula | | | sinapsis inmunitaria | no |
| Activación de linfocito T | ● | ● | agrupamiento de receptores | | | ● | — | no |
| Neutrófilo: rodamiento, adhesión, diapédesis | ● | ● | — | vaso ↔ tejido | ● | ● | endotelio (existe), forma celular paramétrica | parcial (endotelio, mecanismo de migración) |
| Quimiotaxis (CXCL8) | ● | ● | gradiente | | | ● | — | parcial |
| Fagocitosis | ● | | internalización | | ● | | membrana deformable | no |
| Mastocito: desgranulación | ● | ● | secreción | | ● | ● | gránulos | no |
| Complemento | ● | | proteólisis, ensamblaje | | | ● | complejo de poro | no |
| Anticuerpo: unión y opsonización | ● | ● | unión | | | ● | anticuerpo por dominios | no |
| Apoptosis frente a necrosis | ● | | — | | | | fragmentación | sí (`apo`) |

## 2. Reutilización en Embriología (Capítulo 1 y siguientes)

| Proceso embriológico | Capacidades compartidas con Inmunología |
|---|---|
| BMP4 → BMPR → SMAD1/5 | igual que JAK-STAT: unión, fosforilación, translocación nuclear |
| SOX17, TFAP2C, PRDM1 (especificación de CGP) | expresión por capas (**X**) y unión a ADN (**G**) |
| KITLG/KIT (supervivencia, migración) | unión, dimerización, fosforilación (ya parcial) |
| CXCL12/CXCR4 (migración de CGP) | gradiente y quimiotaxis (igual que CXCL8 en neutrófilos) |
| Integrinas y adhesión | adhesión del neutrófilo |
| Migración, proliferación, apoptosis | E (`mot`, `div` y `apo` ya existen) |
| Desmetilación del ADN y borrado de la impronta | glifos genómicos de metilación; nivel «esquemático» obligatorio |
| Marcadores (OCT4, NANOG, AP) | expresión por capas; IHC ≠ moléculas |

**Conclusión de diseño:** las prioridades de la hoja de ruta (estados, expresión, gramática y translocación nuclear) sirven a la vez a Embriología e Inmunología. La transparencia multicapa y más de 160 instancias son requisitos fuertes de Inmunología.

## 3. Criterio de aceptación
Antes de la primera producción de Inmunología, cada fila de la matriz tiene:
- su representación disponible;
- una lámina de prueba aprobada por la dirección.
