# EP01 · E4 «¿Cómo se reconocen?» — nota de producción (prueba de escena)

**Estado:** prueba de escena pendiente de aprobación del director. No es versión definitiva.

## Estructura
- **E4a (11 s, sin voz):** campo histológico H&E → acercamiento → disolución al esquema 2D de la CGP → rótulos de partes
  (pseudópodo, núcleo, nucléolo, aparato de Golgi, membrana plasmática, mitocondria, retículo endoplásmico).
- **E4b (narración §4, voz A):** núcleo: OCT4, NANOG, SOX17 y TFAP2C entran por el poro nuclear y se unen al ADN; la
  ARN polimerasa II transcribe y el ARNm sale al citoplasma · membrana: KITLG se une a KIT, dímero, autofosforilación (P)
  · superficie: fosfatasa alcalina (TNAP, anclada por GPI) hidroliza un sustrato fosforilado y libera Pi · plano general
  con los seis marcadores a la vez («es la combinación la que define su identidad»).
- Rótulos sólo con cámara en reposo (pausa 0,45 s, paso 0,40 s, fundido 0,30 s).
- Silencios de montaje en la locución (sin cambiar voz, texto ni velocidad): +1,6 s tras «humano;», +2,0 s tras
  «membrana;», +1,4 s tras «alcalina.», insertados en pausas naturales de la voz.

## Imagen histológica
- El campo es **original y procedimental** (`studio/cine3d/histologia.py`); la micrografía aportada (Nephron, CC BY-SA,
  Wikimedia Commons) se usó **sólo como referencia de estilo** y no se incorpora a la imagen, por lo que no arrastra
  obligaciones de licencia.
- La referencia es una **micrografía óptica H&E** (no electrónica) de **neoplasia intratubular / seminoma en testículo
  adulto**, no de una CGP embrionaria. Sirve como análogo morfológico (células grandes de citoplasma claro, núcleo
  redondo, nucléolo prominente). Rótulo en pantalla: «corte histológico · H&E / recreación».

## Esquema molecular (didáctico, no atómico)
- OCT4 con dos subdominios (POU), NANOG (homeodominio), SOX17 (caja HMG), TFAP2C como dímero; los sitios de unión en el
  ADN son esquemáticos (no se afirma una secuencia ni un orden de unión).
- KIT: 5 dominios de tipo Ig, hélice transmembrana y cinasa partida; KITLG dimérico; fosforilación intracelular.
- TNAP: dímero anclado por GPI a la hoja externa; reacción genérica de hidrólisis de monoéster fosfato.

## Fuentes (las del guion V4.1.1 de EP01)
Irie 2015 (PMC4310934), Tang 2015 (PMC4459712), Roelen 2022 (PMC9574628), Larsen cap. 1 (pseudópodos en CGP
migratorias; c-kit/steel). Pendiente de revisión médica del director.
