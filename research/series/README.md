# BySP Studios · Investigación de series con reparto mixto

Base V11 f30a2e4. Experimento aislado de preproducción. La rama predeterminada aún describe V8.
La línea médica conserva sus manifiestos, controles científicos y aprobación visual.
La ficción tiene un esquema experimental propio. No enviar su salida al compilador V11.

## La llave · prueba de continuidad

Dos escenas verticales de 15 s a 24 fps. Inés es digital. Leo es una plaza de casting
para intérprete real. El campo licensed señala la vía de adquisición prevista.
Ambos están pendientes. Los identificadores son marcadores, sin fotos, voces ni modelos.
El suspense depende de una llave que permanece en la mano de Leo y de la reacción de
Inés al reconocer un espejo. Mantener dirección de miradas, mano de la llave y posición de la puerta.

Desde la raíz con jsonschema instalado, ejecutar

```bash
python -m unittest research.series.test_plan
python research/series/plan.py research/series/piloto.json
python -m timeit -n 3 -r 5 -s 'from research.series.test_plan import batch,plan; data=batch(300)' 'plan(data)'
```

Se verificaron nueve pruebas locales. El piloto suma 720 fotogramas en seis planos.
La planificación de 300 episodios sintéticos con 900 planos tomó 57,3 ms por lote
en la mejor de cinco series de tres ejecuciones en CPU compartida, sin medir contención.
El generador añade índices a acciones para probar volumen. No demuestra originalidad artística.
El control de repetición solo compara reparto, acción y cámara escritos. La huella permite
detectar cambios en las referencias declaradas. No inspecciona el contenido de los archivos.
No se ha medido render, audio, revisión, almacenamiento ni publicación.

## Decisión de producción que debe resolver el piloto

1. Filmar a Leo con sonido directo y una toma limpia del fondo. Registrar lente, altura,
   distancia, luz y marcas de mirada. Usar contraplano digital de Inés y reservar un plano
   conjunto para probar sombras, oclusiones y escala. Evitar reconstruir al actor si basta el rodaje.
2. Para Inés, preparar una cabeza 3D original con ojos, dientes, pelo, piel y rig facial.
   Vincular la misma colección de Blender en todos los planos y separar las acciones por toma.
   Probar parpadeos, cierre labial y expresión con [shape keys](https://docs.blender.org/manual/en/5.3/animation/shape_keys/introduction.html)
   y [bibliotecas enlazadas](https://docs.blender.org/manual/en/latest/files/linked_libraries/library_overrides.html).
   Verificar compatibilidad con la versión instalada antes de fijar el entorno.
3. Comparar el plano conjunto con una alternativa de dos actores filmados bajo la misma luz.
   Revisar frontal, perfil y tres cuartos, diálogo y silencio, a velocidad normal y cuadro a cuadro.
   Rechazar cambios de identidad, mirada sin interlocutor, deslizamientos, labios desfasados
   o recortes visibles de pelo. Medir horas humanas y GPU por segundo aprobado incluyendo descartes.
4. Mantener originales, contratos y datos personales en almacenamiento privado. Antes de renderizar,
   verificar por separado imagen, voz, réplica digital y usos de distribución para cada papel.
   El campo clearance es informativo. No concede permisos ni desbloquea producción.
   Un futuro adaptador debe bloquear cualquier recurso sin evidencia vigente y alcance suficiente.
5. Tras aprobar el piloto, integrar las tareas con la cola SQLite y la caché de V11 usando
   hashes de archivos reales y versiones del motor. Reanudar tras una interrupción y verificar
   que cambiar una actuación no invalida episodios ajenos. Revisar originalidad visual sobre los másteres.
   Escalar por lotes de 3, 10, 30, 100 y 300 solo tras medir coste, fallos y calidad.

## Presupuesto de referencia

Para 300 episodios de 30 s a 24 fps en 60 horas de una GPU se dispondría de 1 s por
fotograma si todo fuese CGI y no hubiera otros costes. Reservando 25 % para reintentos y
otros procesos quedarían 0,75 s por fotograma. Es un escenario aritmético, sin cuota garantizada.
En rodaje mixto contar por separado fotogramas CGI, composición y material filmado.
