| Piloto | Plano | s | Mecanismo / concepto | Recurso audiovisual | Escala |
|---|---|---|---|---|---|
| P07 | 01 | 2.5 | Contexto: la CGP dentro del mesénquima del intestino posterior | CGI 3D · plano general de contexto (apertura de la cámara de EP07 E3, sin rótulos: continuidad) | tisular |
| P07 | 02 | 3.0 | Transporte pasivo (plegamiento) → salida → migración activa (4–5 semanas) | Infografía: cronología animada | embrionaria (tiempo) |
| P07 | 03 | 2.0 | Protrusión: el frente se extiende | CGI 3D · macro lateral a ras de la matriz | celular (macro) |
| P07 | 04 | 2.5 | Nueva adhesión de integrinas bajo el frente | CGI 3D · contrapicado desde debajo de las fibrillas | celular (desde la matriz) |
| P07 | 05 | 2.5 | Ciclo protrusión–adhesión–contracción–desprendimiento | Infografía: diagrama de ciclo (esquema cualitativo) | conceptual |
| P07 | 06 | 2.0 | La adhesión ancla la célula a una fibrilla | CGI 3D · primerísimo plano con foco corto | subcelular (primerísimo plano) |
| P07 | 07 | 2.5 | Contracción y desprendimiento posterior (fibra de retracción) | CGI 3D · tres cuartos posterior | celular |
| P07 | 08 | 2.0 | Avance sobre la red de fibrillas | CGI 3D · cenital | celular (cenital) |
| P07 | 09 | 2.5 | El cuerpo avanza a saltos: sólo durante la contracción | Infografía: trayectoria (modelo ilustrativo) | conceptual (tiempo) |
| P07 | 10 | 2.0 | Cierre: la célula sigue su camino | CGI 3D · travelling de alejamiento | tisular (alejamiento) |
| P08 | 01 | 2.5 | Campo de quimiocina alrededor de la CGP | CGI 3D · gran plano picado | tisular (campo) |
| P08 | 02 | 2.5 | Gradiente: la concentración crece hacia la fuente | Infografía: curva de concentración (esquema cualitativo) | conceptual |
| P08 | 03 | 2.0 | Tejidos dorsales y mesonefros secretan CXCL12 (ratón) | CGI 3D · primer plano del tejido fuente | tisular (fuente) |
| P08 | 04 | 2.5 | CXCL12 se une a CXCR4 en el lado que mira a la fuente | CGI 3D · a ras de la membrana | molecular-celular |
| P08 | 05 | 3.0 | CXCL12 → CXCR4 → genes de migración y de supervivencia (células humanas en cultivo) | Infografía: diagrama de señalización | molecular (diagrama) |
| P08 | 06 | 1.8 | Receptores ocupados frente a libres | CGI 3D · macro molecular | molecular (macro) |
| P08 | 07 | 3.0 | Gradiente orienta; CXCL12 uniforme: salen del intestino pero quedan dispersas (ratón) | Pantalla dividida: comparación esquemática | tisular (comparación) |
| P08 | 08 | 2.5 | Polarización: protrusión hacia la fuente | CGI 3D · lateral que acompaña | celular |
| P08 | 09 | 2.2 | Avance dirigido hacia la fuente | CGI 3D · contraplano | celular |
| P13 | 01 | 3.0 | Localizaciones en la línea media: niños y adultos | Mapa anatómico de orientación (esquemático) | anatómica (cuerpo) |
| P13 | 02 | 2.0 | CGP fuera de la ruta en el mesénquima caudal | CGI 3D · plano general | tisular |
| P13 | 03 | 2.5 | Muerte programada: retracción y fragmentación | CGI 3D · macro | celular (macro) |
| P13 | 04 | 2.0 | Hipótesis de la célula germinal: una CGP sobrevive | CGI 3D · primer plano | celular |
| P13 | 05 | 2.5 | Teratoma sacrococcígeo: aprox. 1 de cada 35 000 nacimientos; el tumor más frecuente del recién nacido | Motion graphics: cifra | clínica (epidemiología) |
| P13 | 06 | 2.5 | Crecimiento de una masa encapsulada | CGI 3D · lateral, tiempo comprimido | tisular (tiempo comprimido) |
| P13 | 07 | 3.0 | Sección progresiva de la masa | Visualización anatómica: corte dinámico | tisular (corte) |
| P13 | 08 | 2.5 | Tejidos de varias capas germinales: quistes, cartílago, tejido neural, pigmento | Microscopía simulada (aspecto H-E) sobre el corte del plano 07 | histológica |
| P13 | 09 | 3.0 | Teoría germinal (predominante, hipótesis) frente a alternativas | Infografía: árbol de hipótesis | conceptual |

## Comparación con la versión anterior (P07/P08/P13 de 22–24 s)

| | Versión anterior | Versión documental |
|---|---|---|
| Planos por piloto | 1 (un único plano continuo) | 9–10 (1,8–3,0 s) |
| Recursos | Solo CGI 3D | CGI 3D, infografías animadas, pantalla dividida, mapa anatómico, motion graphics de cifra, microscopía simulada |
| Escalas por piloto | 1–2 | 4–6 (tisular, celular, subcelular, molecular, conceptual) |
| Rótulos | 4 anclados | 1 por plano como máximo, más el texto propio de las infografías |

Correcciones:
- **P07:** adhesiones más grandes; fibrillas cruzadas, de grosor irregular y con relieve.
- **P08:** dos rejillas desfasadas por escalón, sin patrón regular visible.
- **P13:** tejidos mayores y uso de `nest`, de modo que el material visible en el corte es el del tejido más interno.

## GPU

Kaggle 2× T4, cuota gratuita, medido en ejecución real:
- **Primer render** de los 19 planos 3D: 334 s de render (≈ 5,6 min), más la preparación del cuaderno.
- **Repetición** de 5 planos tras la revisión en movimiento: 83 s.
- **Infografías:** CPU del contenedor, ≈ 10 s en total.
