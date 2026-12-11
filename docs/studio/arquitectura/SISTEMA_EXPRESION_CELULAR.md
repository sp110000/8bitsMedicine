# Sistema de expresión celular y molecular — v0.1 (propuesta, PRIORITARIA)

## 1. Estado actual
- **No existe.** La expresión se representa hoy de forma implícita:
  - en `union_scf_kit`, los receptores KIT están presentes;
  - en `CELL_MATERIALS`, el material indica el tipo de célula.
- La evidencia (`studio/evidence.py` v1.1) ya distingue por componentes los tipos `molecular`, `histologica` y `funcional`. Es la base que este sistema usa.

## 2. Principios no negociables
1. **Cuatro capas distintas, nunca fusionadas:**
   - **gen** (presencia en el genoma o accesibilidad);
   - **ARN** (transcrito detectado);
   - **proteína** (detectada);
   - **actividad** (forma activa: fosforilada, unida, localizada).
   Ver el ARN de KIT no autoriza a dibujar el receptor KIT activo.
2. **Cuatro valores de conocimiento para cada capa:**
   - `detectado`;
   - `no_detectado` (ausencia documentada: método y sensibilidad);
   - `desconocido` (nadie lo midió o no lo encontramos);
   - `inferido` (por homología o especie, siempre señalado).
   **`desconocido` nunca se dibuja como ausencia.**
3. **Sin números inventados.** La densidad se expresa solo de forma cualitativa (`baja`, `media`, `alta`, `heterogenea`), con su fuente. Un número de moléculas por célula solo se admite con fuente, método y unidades. Por defecto, el número de glifos visibles es **convencional** y se rotula como tal.
4. **El método condiciona la lectura:**
   - IHC e IF: señal tisular o celular, **no** moléculas individuales;
   - ISH y scRNA-seq: ARN;
   - citometría: proteína de superficie relativa;
   - western: proteína en la población.
   El registro guarda el método y el validador impide que una fuente IHC respalde «se ven 40 receptores».
5. **Constitutivo e inducido:** cada entrada indica si la expresión es basal o depende de un estado (p. ej. inducida por BMP4). Así se enlaza con el modelo de estados.

## 3. Esquema propuesto (datos, no código)

```yaml
expresion:
  - entidad: cell.pgc.human
    molecula: KIT
    estadio: "CS13-CS16"           # o semanas, con especie
    especie: Homo sapiens
    capas:
      gen:       {valor: detectado}               # trivial, se puede omitir
      arn:       {valor: detectado, metodo: scRNA-seq, ref: "⚑ por verificar"}
      proteina:  {valor: detectado, metodo: IHC, nivel: cualitativo-alto, ref: "⚑"}
      actividad: {valor: desconocido}
    regulacion: constitutiva | inducida(por: KITLG)
    localizacion: membrana_plasmatica
    representacion_visual: {glifos: convencional, numero: 12, rotulo: "número de receptores ilustrativo"}
    evidencia: registro por capa (studio/evidence.component con kind=molecular/histologica)
```

`⚑` marca un dato que hay que llenar con una fuente consultada. **No se ha introducido ninguna fuente en este documento.**

## 4. Integración con el código existente
- `evidence.component(kind="molecular", observed=…, inferred=…)` ya permite declarar cada capa. Falta un **validador de coherencia**:
  - capa `actividad` dibujada → exige `actividad.valor ∈ {detectado, inferido}`;
  - glifos numerosos → exige `representacion_visual.numero` con un rótulo de convención.
- **Representación:**
  - la capa proteína alimenta el número de instancias `receptor` (el mecanismo actual);
  - la capa actividad alimenta el estado (`state`: dimerizado, fosforilado);
  - la capa ARN tiene su propio glifo (hebra en el citoplasma).
- **Rótulos automáticos:** `director.layout_labels` (v2) puede generar «ARN detectado · proteína no medida» a partir del registro.

## 5. Alternativas consideradas
- **Solo color por «nivel de expresión».** Rechazada: fusiona capas y sugiere cantidades.
- **Importar matrices de scRNA-seq y dibujar conteos.** Rechazada por ahora:
  - convierte conteos relativos en moléculas visibles (error de escala);
  - plantea licencias y tamaño de datos.
  Queda para el futuro, como **fuente** de la capa ARN, nunca como número de glifos.

## 6. Riesgos
- **Fuentes escasas para el embrión humano temprano:** muchas entradas serán `desconocido` o `inferido (ratón)`. El sistema debe mostrarlo, no ocultarlo.
- **Trabajo de curación:** cada entrada exige una fuente consultada.

## 7. Costes
- **Estimados, no medidos:**
  - esquema, validador y pruebas: 2-3 días;
  - curación: por entrada, depende de las fuentes.
- **Coste de render:** nulo (usa representaciones existentes).

## 8. Fases y aceptación
1. Esquema, validador y 3 entradas de ejemplo con fuentes **reales verificadas** (solo cuando se autorice la Fase B).
2. Rótulos automáticos.
3. Glifo de ARN.

**Aceptación:**
- Una escena que pretenda mostrar actividad sin respaldo falla la validación.
- Una entrada `desconocido` no puede producir «ausencia» visual.
