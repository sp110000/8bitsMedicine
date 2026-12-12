# BySP Studios · requisito permanente de internacionalización

Todos los documentales y episodios de BySP Studios se producirán en **español e inglés**.

- **Prioridad actual:** completar y validar la versión española.
- La producción inglesa y las traducciones **no han empezado**.
- No hay una arquitectura nueva: el requisito se apoya en la separación de capas y pistas que ya existe.

## Reglas permanentes

1. **Identificador único independiente del idioma**, con el formato asignatura-capítulo-episodio, por ejemplo `EMB-C01-E00`.
   - Se guarda en `id_global` del plan y en `ID` de la apertura.
   - El campo `idioma` («es» o «en») solo selecciona textos y pistas.
2. **Máster biológico sin texto.** La opción del plan `"textos_quemados": false` produce:
   - el máster sin rótulos, barras ni títulos;
   - `capa_textos_<look>.json`, con los rótulos y su posición por fotograma, la barra de escala en píxeles, los subtítulos y los títulos de cada plano, para componerlos por idioma.
3. **Pistas independientes** (`stems/`): narración, efectos y música (la música es `null` en el EP00), subtítulos `.srt` y el máster limpio.
4. **Duración y sincronía:** la duración de cada plano ya se ajusta a su narración (`prepare_voice`), así que la versión inglesa puede tener duraciones propias con las mismas escenas y cámaras.
5. **Textos académicos y cinematográficos por idioma:**
   - apertura: `TEXTOS[idioma]` en `scripts/apertura_cine_render.py`;
   - créditos y copyright: `studio/brand/brand.json`;
   - descripción de YouTube: `brand.youtube_description`.
6. **Lo que no cambia entre idiomas:** modelos anatómicos, materiales, cámaras, looks (`naturalista`, apertura cinematográfica) e identidad corporativa.
7. **Versión inglesa (futura):**
   - terminología médica internacional, por ejemplo «primordial germ cells» y «gonadal ridge»;
   - guion adaptado por un responsable, nunca una traducción literal automática;
   - voz neuronal de calidad cinematográfica; el motor y la voz los elige la dirección.

## Estado del EP00

- Los renders del animatic y de revisión llevan los textos quemados porque son para revisión.
- El render definitivo español usará `textos_quemados: false` y compondrá la capa de textos en español en posproducción.
