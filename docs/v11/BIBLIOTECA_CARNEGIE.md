# Biblioteca de estadios de Carnegie 9–17 (V6.2)

Activo: `studio/cine3d/masters/embryo_carnegie.py`, entidad `embryo_carnegie` (`{"stage": 9..17}`).
Specs de biblioteca: `projects/bysp/biblioteca/carnegie/CS09…CS17.shot.json`.
Progresión del E1: `projects/bysp/ep06/piloto_v62/E1_progresion/` + `scripts/progresion_estadios.py`.

## Tabla de estadios (edades medias posfecundación ± 1 día; longitud máxima)
| Estadio | Días | Semana | Longitud (mm) | Somitas | Hitos externos modelados |
|---|---|---|---|---|---|
| 9 | 20 | 2.9 | 1.5–2.5 | 1–3 | primeras somitas; surco neural profundo; pliegues neurales abiertos; disco sobre el saco vitelino |
| 10 | 22 | 3.1 | 2–3.5 | 4–12 | los pliegues neurales empiezan a fusionarse (región cervical); neuroporos abiertos; prominencia cardíaca; primer arco |
| 11 | 24 | 3.4 | 2.5–4.5 | 13–20 | cierre del neuroporo rostral; arcos 1–2; vesícula óptica; fosita ótica; curvatura incipiente |
| 12 | 26 | 3.7 | 3–5 | 21–29 | cierre del neuroporo caudal; arcos 1–3; esbozo del miembro superior; curvatura en C |
| 13 | 28 | 4.0 | 4–6 | 30–34 | arcos 1–4; esbozo del miembro inferior; vesícula ótica cerrada; placoda del cristalino |
| 14 | 32 | 4.6 | 5–7 | — | fosita del cristalino y copa óptica; miembro superior alargado; prominencia hepática |
| 15 | 33 | 4.7 | 7–9 | — | vesícula del cristalino cerrada; placa de la mano; fositas nasales |
| 16 | 37 | 5.3 | 8–11 | — | placa del pie; montículos auriculares; pigmento retiniano visible |
| 17 | 41 | 5.9 | 11–14 | — | rayos digitales en la mano; cabeza mayor; tronco más recto |

Fuentes: O'Rahilly & Müller 2010, Cells Tissues Organs 192:73; O'Rahilly & Müller 1987, Carnegie Publ. 637; Hill MA, Embryology UNSW (Carnegie Stages 9–17); Langman 15.ª ed. caps. 5–6.
Las semanas 3–6 del guion de E1 corresponden a los estadios 9–17: el 9 cae al final de la semana 3 (20 días) y el 17
a mediados de la semana 6 (41 días).

## Cómo cambia la morfología (no es escalado ni deformación de un modelo)
- **Estadio 9:** disco embrionario con surco neural y pliegues abiertos en toda su longitud, sobre el saco vitelino.
- **Estadio 10:** cuerpo tubular. El tubo neural está cerrado en la región media y los neuroporos siguen abiertos.
  Aparecen el primer arco y la prominencia cardíaca.
- **Estadio 11:** se cierra el neuroporo rostral. Hay dos arcos, vesícula óptica y fosita ótica.
- **Estadio 12:** se cierra el neuroporo caudal. Hay tres arcos y el esbozo del miembro superior.
- **Estadio 13:** cuatro arcos, esbozo del miembro inferior y vesícula ótica cerrada.
- **Estadio 14:** fosita del cristalino y prominencia hepática.
- **Estadio 15:** placa de la mano y fositas nasales.
- **Estadio 16:** placa del pie, montículos auriculares y pigmento retiniano. Desde el 16, el segundo arco cubre el
  tercero y el cuarto (seno cervical).
- **Estadio 17:** rayos digitales.
- Las somitas se añaden en número según la tabla. Desde el estadio 15 dejan de modelarse como relieve superficial.
- La curvatura (0° → 290° → 245°) y el tamaño cefálico se interpolan de tablas por estadio.

## Simplificaciones declaradas
- La escala está normalizada por estadio para el encuadre; la longitud real se rotula en pantalla.
- No se muestran el amnios ni el corion. El saco vitelino y el pedículo son esquemáticos.
- Superficie lisa con translucidez aproximada (material `embryo_skin`, dispersión subsuperficial).
- No hay órganos internos. La vascularización (islotes sanguíneos y vasos vitelinos) está pendiente.
- La transición entre estadios es un fundido entre modelos discretos (técnica documental de serie de especímenes),
  no una morfogénesis continua simulada.

## Pendiente de validación del director médico
Proporciones cefálicas, posición de los arcos y del ojo, y orientación de los esbozos de los miembros.

## Prueba E1: progresión de los estadios 9 a 17 (Kaggle, kernel privado v7, 2× T4, perfil 0,75)
- 9 planos de 48 fotogramas, unidos con fundidos de 0,5 s; duración total 14 s.
- Velocidad: 0,119–0,175 s/fotograma por estadio. Preparación de escena: 1,2–1,7 s por estadio (sin compilación
  repetida gracias a la caché de sombreadores).
- Escala adaptativa (detalle fino a 0,75): estadio 9 → 0,959; 13 → 0,967; 17 → 0,969. Todos pasan con 0,75.

### Evaluación crítica (`output/v11/ep06_piloto_v62/hoja_progresion.png`)
- **Bien:** la secuencia se lee como desarrollo real: disco con pliegues neurales y somitas → cuerpo tubular →
  curvatura en C → arcos, ojo y miembros. Cada estadio es una morfología distinta.
- **Mal:**
  - En el estadio 11 la región cefálica no se distingue del tronco (parece un cilindro).
  - Los esbozos de los miembros apenas se leen desde este ángulo.
  - La superficie es todavía demasiado lisa, como de plástico (le falta la translucidez con vasos y somitas por
    debajo, como en un espécimen fijado).
  - El rótulo superior se corta por la derecha.
- Falta, respecto a la directriz V6.2:
  - vascularización por estadio (islotes sanguíneos en el saco vitelino desde el estadio 9; vasos vitelinos);
  - continuidad externo-interna (cortes sobre estos mismos modelos);
  - morfogénesis continua en lugar de fundidos.
