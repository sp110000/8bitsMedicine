# Auditoría crítica del embrión maestro CS16 v1.0 (Fase A)

Fecha: 2026-12-11.
- Auditor: Claude Code, ingeniero principal.
- Objeto: entidad `embryo_cs16` v1.0 (hoy `embryo_cs16_v1_0`, que se conserva sin cambios) y hoja de contacto de la Fase A.
- Veredicto del director médico: **no aprobado**.

## 1. Defectos y su causa real

| # | Defecto observado | Causa real (verificada) | Clase |
|---|---|---|---|
| 1 | Cabeza globular, sin regiones | Tres elipsoides (cabeza, mesencéfalo, prosencéfalo) fundidos con k = 2,4: la fusión suave borra los surcos entre prominencias. Faltaban el rombencéfalo, el techo del IV ventrículo, las vesículas telencefálicas, la flexura cervical, la cara y el arco 3 | Modelo |
| 2 | Ojo como esfera negra incrustada | Un solo elipsoide de material casi negro (`nucleolus`) **dentro** de la cabeza (z = 6,7 frente a una superficie a ≈6,8). Sin copa óptica, sin cristalino y sin relieve | Modelo y material |
| 3 | Arcos faríngeos como bultos sueltos | Elipsoides girados en torno a un punto del arco, no bandas de ventral a dorsal. Montículos auriculares como «racimo de cuentas» sin relación con el primer surco | Modelo |
| 4 | Corazón como masa roja expuesta | Las cavidades (material `myocardium`) se unían por fusión suave **a la superficie corporal**. El ventrículo sobresalía de la piel, de modo que la superficie externa ERA miocardio. Decisión geométrica y de material, no de transparencia | Modelo |
| 5 | Vista lateral derecha (V02) plana y oscura | **Iluminación del look, verificada con datos.** En «atlas», la luz clave [−0,55; 0,7; 0,45] y el relleno [0,6; −0,2; 0,5] están **ambos en el hemisferio +z**. La cara −z recibe solo luz ambiente: nivel medio 0,22 (frente a 0,56 a la izquierda) y σ 0,105 (frente a 0,183). Bajo el pivote de cuantización (0,45), cae en 1-2 escalones de la rampa | Iluminación (no geometría) |
| 6 | Moteado «rocoso / camuflaje» | Dos fuentes: (a) `displace` con amplitud 0,10 y frecuencia 0,9/u sobre todo el cuerpo (relieve de ruido a escala de 1 u ≈ 0,24 mm, irreal a esta escala); (b) término `det = fbm3(p·detail·1,7)` del sombreador con `detail` 0,6. La cuantización a 7 niveles convierte ambas cosas en manchas | Modelo y escena |
| 7 | Miembros como esferas adheridas | Cápsula delgada y elipsoide redondo; el superior se implantó en la región dorsal del arco (θ = 30°) y no en la pared ventrolateral del nivel cervicotorácico | Modelo |
| 8 | Cordón confundible con un miembro | Cadena larga y delgada (v1.0 inicial); ya corregido a corto y grueso en la v1.0 entregada | Modelo |
| 9 | Rótulos del corte superpuestos (V06) | El algoritmo de `overlay` solo desplaza en vertical y con 12 iteraciones; no prueba posiciones laterales ni evita tapar las anclas de otros rótulos | Motor (composición 2D) |
| 10 | Fallo latente: escena con 1 instancia | Con `max: 1`, el compilador GLSL recorta los arrays uniformes y `write` fallaba («invalid uniform size»). Nunca se había dado porque todas las escenas tenían varias instancias | Motor (corregido) |
| 11 | Barra de escala «1 mm» con corte del encuadre | La cámara del P01 se centraba en `center` = origen del arco, no en el centro del volumen. El embrión quedaba descentrado | Plan |

## 2. Qué se conserva
- Escala calibrada (`mm_per_unit`; longitud máxima de 10 mm).
- Operación `beat`, módulo de evidencia y material durazno.
- Topografía de los cortes: el orden dorsoventral (tubo neural → notocorda → aorta → mesenterio → intestino) era correcto. Se reajustan las proporciones y se añade la cresta gonadal derecha como ancla.

## 3. Correcciones aplicadas en la v1.1
Ver `CHANGELOG_FASE_A1.md`. Cada defecto anterior tiene una corrección y una imagen de comprobación en la nueva hoja de contacto.
