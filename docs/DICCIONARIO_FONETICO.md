# Diccionario fonético médico 8BM — Propuesta documental (v0)
Estado: **PROPUESTA**. No está implementado en el motor ni en Studio.
Ámbito: todas las asignaturas de 8bitsMedicine Studios y cualquier motor de voz.

## 1. Principio: cuatro capas de texto, nunca mezcladas
| Capa | Qué contiene | Quién la ve o la oye | Ejemplo |
|---|---|---|---|
| **1. Texto científico original** | El guion aprobado, con la nomenclatura oficial | El director (aprobación) y el archivo | «SOX17 induce a PRDM1 (BLIMP1)» |
| **2. Texto para síntesis** | La capa 1 transformada solo con reglas del diccionario | Únicamente el motor de voz | «sox diecisiete induce a pe erre de eme uno» |
| **3. Subtítulos** | Derivados de la capa 1 (nunca de la 2), con su segmentación y tipografía | El estudiante | «*SOX17* induce a *PRDM1*» |
| **4. Rótulos en pantalla** | Nomenclatura oficial, con abreviaturas permitidas | El estudiante | «SOX17 · PRDM1 · TFAP2C» |

**Regla de oro:** solo se edita la capa 1. Las capas 2, 3 y 4 se generan a partir de ella. Si una pronunciación falla, se corrige el **diccionario**, nunca el guion ni el subtítulo.

## 2. Estructura de cada entrada
```json
{
  "id": "gen.SOX17",
  "termino": "SOX17",
  "tipo": "gen|proteina|sigla|termino_anatomico|unidad|cifra|epónimo",
  "especie_y_convencion": "humano: gen SOX17 (cursiva), proteína SOX17 (redonda); ratón: Sox17",
  "subtitulo": "SOX17",
  "formato_subtitulo": "cursiva si es gen; redonda si es proteína",
  "sintesis": "sox diecisiete",
  "alternativas_autorizadas": ["sox diez y siete"],
  "pronunciacion_no_autorizada": ["s-o-x diecisiete"],
  "silabeo_tonico": "SOX · die·ci·SIE·te",
  "ipa_orientativa": "/soks ˌdjesiˈsjete/",
  "motores_verificados": {"qwen3-base@38fc7fc5": "ok 2026-12-11", "chatterbox-latam@c66c4517": "pendiente"},
  "fuente_nomenclatura": "HGNC (pendiente de consulta)",
  "asignaturas": ["embriologia", "genetica", "biologia_molecular"],
  "aprobado_por": null,
  "version": 1
}
```

## 3. Convenciones de nomenclatura (a validar con fuentes oficiales)
- **Genes humanos:** símbolo HGNC en mayúsculas y en *cursiva* (en subtítulos y rótulos). Ratón: solo inicial mayúscula (*Sox17*).
- **Proteínas humanas:** el mismo símbolo, en redonda. Si el guion no distingue gen de proteína, el autor debe marcarlo en la capa 1 (`{gen:SOX17}` / `{prot:SOX17}`).
- **Sinónimos:** la primera mención lleva símbolo oficial más alias («PRDM1, también llamado BLIMP1»); a partir de ahí, solo el símbolo oficial.
- **Siglas que se leen como palabra** (pocas): BLIMP → «blimp», KIT → «kit». **Siglas deletreadas:** BMP → «be eme pe», ADN → «a de ene».
- **Cifras:** se escriben en número en los subtítulos y en palabras para la síntesis («16 %» → «dieciséis por ciento»). Las unidades del Sistema Internacional siempre van desarrolladas en la síntesis.
- **Fuente pendiente:** la consulta formal de HGNC y MGI se hará al implementar. Hoy las convenciones se basan en la práctica estándar y **no** se citan como verificadas.

## 4. Términos que requieren entrada (detectados en el casting)
| Término | Problema observado | Propuesta de síntesis | Estado |
|---|---|---|---|
| BMP | Con Qwen y el texto literal, el ASR oyó «BAMP» | «be eme pe» | Corregido con el texto adaptado |
| KITLG | Ilegible con el texto literal | «kit ele ge» | Corregido |
| CXCL12 / CXCR4 | Chatterbox entra en bucle con la sigla literal | «ce equis ce ele doce» / «ce equis ce erre cuatro» | Mejor, pero Chatterbox siguió repitiendo: **riesgo** |
| TFAP2C | El ASR oyó «TFAP-12» | «te efe a pe dos ce» | En revisión |
| mesenterio | Transcrito «mesentero» en todos los motores | Ver informe de la prueba específica | En evaluación |
| sacrococcígea | «sacrocoxigia» o «sacrocoxilla» | «sacro·coc·CÍ·gea»; alternativa «sacrocoxígea» | Pendiente de escucha |

## 5. Flujo propuesto de mantenimiento
1. El guion aprobado (capa 1) pasa por un **detector** que marca siglas, símbolos génicos, cifras y términos sin entrada en el diccionario.
2. Cada término nuevo se prueba con la voz oficial: una muestra aislada y otra en frase.
3. **La aprobación es por escucha humana** (el director o un revisor médico). El ASR solo sirve como alarma, no como árbitro.
4. La entrada aprobada se versiona en `voz/diccionario/<asignatura>.json` más un núcleo común `comun.json`.
5. Cualquier cambio de motor o de versión invalida `motores_verificados` y obliga a repetir la prueba de escucha.
