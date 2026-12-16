# Auditoría: por qué V11 seguía dependiendo de representaciones biológicas 2D

Fecha: 2026-12-16 · Encargada por el director tras observar que EP07–EP11 se desarrollaban con recursos gráficos
anteriores. Alcance: código y planos del Capítulo 01 (`scripts/ep0*_escenas.py`, `scripts/ep1*_escenas.py`,
`scripts/cap01_*.py`, `projects/bysp/ep*/produccion/`) y núcleo V11 (`studio/render/`, `studio/worlds/`).

## 1. Hallazgo principal

V11 tenía un motor 3D (SDF + PBR, mundos, cámara con llaves). Sin embargo, **el pipeline de producción de
episodios no lo usaba como representación**: lo usaba como generador de fondos estáticos para un compositor 2D
heredado. El mecanismo biológico se dibujaba en 2D encima.

## 2. Evidencias (medidas en el código)

| Evidencia | Dato |
|---|---|
| Compositor de todos los episodios | `scripts/ep02_escenas.py`. `Vista` es una «cámara 2D: mundo → pantalla con centro c y zoom z» y `vista_img` es una transformación afín de una imagen, es decir, **zoom digital** |
| Uso de `Vista`/`vista_img` en EP02–EP13 | 98 llamadas; EP06 tiene 14 y EP10 tiene 11 |
| Dibujo 2D directo (`ImageDraw`, `ellipse`, `polygon`, `line`, `Lapiz`, `polilinea`) | 153 apariciones en EP01–EP13 |
| `emb3d()` | A pesar del nombre, es un **sprite 2D**: un óvalo sombreado (`_esfera`, «ovoide sombreado RGBA») pegado bajo una imagen. Es la «esfera genérica» que el director rechaza |
| Planos 3D de EP06–EP10 | 8 manifiestos: **5 son fotogramas únicos** (`duration` = 1/24 s, una llave de cámara, sin movimiento). Se usaban como fondo con zoom digital y flechas 2D. Solo 3 son animaciones (E8b, EP07-E2, EP07-E3), con cámara de 2 llaves y un corte fijo del bloque |
| Orquestador `scripts/cap01_episodio.py` | Su etapa de «escenas» ejecuta `epNN_escenas.py`. El 3D es una dependencia, no el plano. **Ninguna puerta de calidad** comprobaba si el mecanismo era 3D |
| Mundos disponibles | Embrión, corte de tronco, microentorno con corte, paisaje molecular, kinesina. **No había** cromatina/ADN, orgánulos, membrana a escala molecular, adhesión célula-matriz ni tejido explorable. Lo que faltaba se resolvía dibujándolo en 2D |
| Material «molecular» de las instancias de cine3d (`instCell`, tipos 4–5) | Receptor = 5 elipsoides + cápsula; ligando = 2 elipsoides. Formas genéricas, no estructura real |

## 3. Causas raíz

1. **Herencia de arquitectura.** EP00–EP05 se produjeron con el compositor 2D (aprobado en su momento). Para
   EP06–EP13 reutilicé sus ayudas (`tv`, `dur`, `Vista`, `Lapiz`, `panel`, `emb3d`…) para cumplir la orden de
   terminar el capítulo. La prisa por la cantidad de episodios se impuso al estándar.
2. **Coste de render en CPU.** Sin GPU, un fotograma 3D costaba 10–40 s. Se optó por fotogramas únicos más zoom
   digital, en lugar de animación 3D. No se abordó primero la ingeniería de rendimiento (ahora sí: prepaso «cone
   marching», campos procedurales, LOD por cajas).
3. **Faltaban bibliotecas 3D por escala.** Sin ADN, cromatina, orgánulos, membranas moleculares ni tejido, cada
   mecanismo nuevo se resolvía con un diagrama.
4. **Sin puerta de calidad arquitectónica.** El QA comprobaba formato, sonoridad, subtítulos y contraste, pero no
   que el mecanismo biológico fuera geometría 3D en movimiento.
5. **Orquestación por episodio, no por capacidad.** El orquestador priorizaba entregar EPNN completo, en vez de
   validar primero el estándar visual en un banco de pruebas.

## 4. Correcciones aplicadas

- **Producción cancelada.**
  - Detenidas la generación de voz (iba por EP07) y la cadena de aperturas (EP06–EP15).
  - La caché de voz se conserva, sin uso.
- **Registro de aprobación (`data/estandar/capitulo01_estado.json`).**
  - EP06–EP13 en 2D quedan como `experimental_2d`, no aprobados para publicación; EP14–EP15 no tienen escenas.
  - Estándar aprobado: `false`. Producción bloqueada para EP07 y siguientes.
- **Puerta en el orquestador.**
  - `scripts/cap01_episodio.py` se niega a producir mientras el estándar no esté aprobado o el episodio sea
    `experimental_2d`.
  - Solo admite `--experimental`, y entonces escribe en `output/capitulo01/EXPERIMENTAL_NO_PUBLICAR/`.
- **Material conservado.** Guiones, commits, scripts, voces y planos se conservan como material experimental.
- **Prioridad: capacidades 3D por escala.** Ver `docs/v11/MICROAMBIENTE_3D.md` y `docs/v11/MOTOR_3D_MULTIESCALA.md`:
  - tejido y matriz extracelular (hecho);
  - adhesión y membrana molecular;
  - orgánulos;
  - cromatina y ADN desde estructuras PDB.
- **Regla de diseño para producciones nuevas.**
  - Cada mecanismo biológico es un **estado 3D en el tiempo**: posiciones, orientaciones y deformaciones de
    entidades con geometría.
  - La cámara es una cámara 3D con llaves, dentro del mundo.
  - `layers.py` solo dibuja rótulos, subtítulos y gráficos anclados a puntos 3D.
  - `Vista`/`vista_img`/`emb3d` no se usan en producciones nuevas.
